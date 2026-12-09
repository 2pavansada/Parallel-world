from datetime import UTC, datetime

import pytest

import intelligence.optimization as optimization
from intelligence.engine import CampusIntelligence
from intelligence.schedule import compute_metrics
from shared.models import (
    CampusDataset, CampusGenerationConfig, OptimizationStrategy, Scenario, SolverStatus, World,
)

STRATEGY = OptimizationStrategy.MINIMIZE_DISRUPTION


@pytest.fixture(scope="module")
def generated_campus():
    return CampusIntelligence().generate(CampusGenerationConfig())


@pytest.fixture
def solver():
    return pytest.importorskip("ortools.sat.python.cp_model")


def problem_for(campus, current, statement):
    engine = CampusIntelligence()
    parsed = engine.parse(campus, statement)
    assert parsed.status == "parsed", parsed.clarification
    return engine.simulate(campus, current, Scenario(
        id="test-scenario", campus_id=campus.campus.id, name=statement, events=parsed.events,
        status="confirmed", created_at=datetime.now(UTC),
    ))


@pytest.mark.parametrize(("statement", "affected"), [
    ("Close room A-101 on Monday during periods 1 to 3.", 1),
    ("Close floor 2 of building B on Tuesday and Wednesday.", 7),
    ("Make faculty-cse-001 unavailable on Monday.", 3),
    ("Reduce the capacity of room A-101 to 30 students on Monday.", 3),
    ("Close all academic buildings for the entire academic week.", 240),
])
def test_real_seed_2026_scenarios(solver, generated_campus, statement, affected):
    campus, current = generated_campus
    assert len(campus.buildings) == 4 and len(campus.floors) == 16 and len(campus.rooms) == 80
    assert sum(cohort.student_count for cohort in campus.cohorts) == 1000
    assert len(campus.faculty) == 60 and len(campus.sessions) == 240
    problem = problem_for(campus, current, statement)
    snapshots = (current.model_dump_json(), problem.model_dump_json(), campus.model_dump_json())
    assert problem.metrics.scheduled_sessions == 240 - affected
    result = optimization.optimize(campus, problem, STRATEGY, 10)
    assert snapshots == (current.model_dump_json(), problem.model_dump_json(), campus.model_dump_json())
    if affected == 240:
        assert result.solver_status == "infeasible"
        assert result.recovery_status == "unavailable"
        assert result.optimized_world is None and result.verification is None
        return

    assert result.solver_status == "optimal"
    assert result.recovery_status == "complete"
    world = result.optimized_world
    assert world.parent_world_id == problem.id
    assert world.affected_session_ids == problem.affected_session_ids
    assert world.resource_effects == problem.resource_effects
    assert world.unresolved_session_ids == ()
    assert world.metrics.estimated_walking_distance_m is None
    assert CampusIntelligence().verify(campus, world) == result.verification
    assert result.verification.passed and not result.verification.hard_violations
    originals = {a.session_id: a for a in campus.baseline_assignments}
    assert all(a == originals[a.session_id] for a in world.assignments
               if a.session_id not in problem.affected_session_ids)
    if affected == 1:
        recovered = next(a for a in world.assignments if a.session_id in world.affected_session_ids)
        original = originals[recovered.session_id]
        assert result.objective_value == 1
        assert recovered != original
        assert not (recovered.room_id == "room-a-101" and recovered.slot_id in {"monday-1", "monday-2", "monday-3"})


def constrained_campus(sample):
    data = sample("campus")
    unqualified = {**data["faculty"][0], "id": "faculty-cse-002", "qualifications": []}
    data["faculty"].append(unqualified)
    campus = CampusDataset.model_validate(data)
    current = World(
        id="fixture-current", campus_id=campus.campus.id, scenario_id=None, parent_world_id=None,
        world_type="current", dataset_kind=campus.campus.dataset_kind, events=(), resource_effects=(),
        affected_session_ids=(), unresolved_session_ids=(), assignments=campus.baseline_assignments,
        conflicts=(), metrics=compute_metrics(campus, campus.baseline_assignments, ()),
        created_at=datetime.now(UTC),
    )
    assert CampusIntelligence().verify(campus, current).passed
    return campus, current


def test_unrestricted_search_moves_unaffected_lecture(solver, sample):
    campus, current = constrained_campus(sample)
    problem = problem_for(
        campus, current, "Close room A-104 on Monday during periods 2 and 4.",
    )
    result = optimization.optimize(campus, problem, STRATEGY, 5)
    assert result.solver_status == "optimal" and result.recovery_status == "complete"
    lab, lecture = result.optimized_world.assignments
    assert problem.affected_session_ids == (lab.session_id,)
    assert lab.slot_id == "monday-5"
    assert lecture.slot_id not in {"monday-5", "monday-6"}
    assert lab.faculty_id == lecture.faculty_id == "faculty-cse-001"
    assert result.objective_value == (3 * 2 + 1) + 2


def test_optimal_partial_when_lab_has_no_compatible_pair(solver, sample):
    campus, current = constrained_campus(sample)
    problem = problem_for(
        campus, current, "Close room A-104 on Monday during periods 2, 4 and 6; "
        "reduce room A-104 capacity to 40 on Monday during period 2.",
    )
    result = optimization.optimize(campus, problem, STRATEGY, 5)
    assert result.solver_status == "optimal" and result.recovery_status == "partial"
    assert result.verification.passed
    assert result.optimized_world.unresolved_session_ids == problem.affected_session_ids
    assert result.optimized_world.metrics.scheduled_sessions == 1
    overlapping = next(e for e in result.optimized_world.resource_effects if e.slot_id == "monday-2")
    assert overlapping.unavailable and overlapping.capacity_limit is None and len(overlapping.event_ids) == 2


def test_unqualified_substitute_cannot_recover_absence(solver, sample):
    campus, current = constrained_campus(sample)
    problem = problem_for(campus, current, "Make faculty-cse-001 unavailable on Monday.")
    result = optimization.optimize(campus, problem, STRATEGY, 3)
    assert result.solver_status == "infeasible" and result.recovery_status == "unavailable"
    assert result.optimized_world is None


def test_expired_budget_returns_unknown(solver, sample):
    campus, current = constrained_campus(sample)
    problem = problem_for(campus, current, "Close room A-104 on Monday during period 2.")
    result = optimization.optimize(campus, problem, STRATEGY, 0)
    assert result.solver_status == "unknown"
    assert result.recovery_status == "unavailable"
    assert result.optimized_world is None


def test_unknown_search_can_return_verified_heuristic_incumbent(monkeypatch, sample):
    campus, current = constrained_campus(sample)
    problem = problem_for(campus, current, "Close room A-104 on Monday during period 2.")
    monkeypatch.setattr(optimization, "_solve", lambda *a, **kw: optimization.SearchResult(SolverStatus.UNKNOWN))
    result = optimization.optimize(campus, problem, STRATEGY, 3)
    assert result.solver_status == "heuristic" and result.original_solver_status == "unknown"
    assert result.recovery_status == "partial" and result.verification.passed


def test_restricted_infeasibility_cannot_be_reported_as_global(monkeypatch, sample):
    campus, current = constrained_campus(sample)
    problem = problem_for(campus, current, "Close room A-104 on Monday during period 2.")
    monkeypatch.setattr(optimization, "_solve", lambda *a, **kw: optimization.SearchResult(SolverStatus.INFEASIBLE))
    result = optimization.optimize(campus, problem, STRATEGY, 0)
    assert result.solver_status == "unknown" and result.recovery_status == "unavailable"


def test_invalid_candidate_is_rejected_and_booking_conflict_reported(monkeypatch, sample):
    campus, current = constrained_campus(sample)
    problem = problem_for(campus, current, "Close room A-104 on Monday during period 2.")
    lab, lecture = current.assignments
    invalid = (lab, lecture.model_copy(update={"slot_id": "monday-1", "room_id": lab.room_id}))
    checked = optimization.verify_assignments(campus, problem, invalid)
    assert not checked.passed
    assert {"room_double_booking", "faculty_double_booking", "cohort_double_booking", "resource_unavailable"} <= {
        finding.type for finding in checked.violations
    }
    monkeypatch.setattr(optimization, "_solve", lambda *a, **kw: optimization.SearchResult(SolverStatus.OPTIMAL, invalid))
    with pytest.raises(ValueError, match="independent verification rejected"):
        optimization.optimize(campus, problem, STRATEGY, 3)


def test_unsupported_strategy_rejected_before_search(sample):
    campus, current = constrained_campus(sample)
    problem = problem_for(campus, current, "Close room A-104 on Monday during period 2.")
    with pytest.raises(ValueError, match="Only minimize_disruption"):
        optimization.optimize(campus, problem, OptimizationStrategy.MINIMIZE_WALKING, 3)
