from datetime import UTC, datetime

import pytest

import intelligence.optimization as optimization
from intelligence.engine import CampusIntelligence
from intelligence.movement import calculate_movement, room_distances
from intelligence.schedule import compute_metrics
from shared.models import (
    CampusDataset, CampusGenerationConfig, OptimizationStrategy, Scenario, SolverStatus, World,
)

STRATEGY = OptimizationStrategy.MINIMIZE_DISRUPTION
WALKING = OptimizationStrategy.MINIMIZE_WALKING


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
        # One resource change, with at most one point for sharing a previously booked room day.
        assert result.objective_value in (2, 3)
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
    # One unaffected reservation changes and two start slots change.
    assert result.objective_value == (15 + 2 * 5) * 2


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
    with pytest.raises(ValueError, match="Unsupported optimization strategy"):
        optimization.optimize(campus, problem, "invalid", 3)


def extra_room(sample, capacity=80):
    data = sample("campus")
    data["rooms"].append({
        **data["rooms"][0], "id": "room-a-105", "room_code": "A-105", "door_node_id": "node-a-105",
        "rect": {"x": 10, "y": 12, "width": 10, "depth": 8},
    })
    data["navigation_graph"]["nodes"].append({
        **data["navigation_graph"]["nodes"][2], "id": "node-a-105", "x": 7, "y": 12,
    })
    data["navigation_graph"]["edges"].extend([
        {"source": "node-a-104", "target": "node-a-105", "distance_m": 2},
        {"source": "node-a-101", "target": "node-a-105", "distance_m": 50},
    ])
    data["rooms"][-1]["capacity"] = capacity
    return constrained_campus(lambda _: data)


def test_walking_strategy_moves_unaffected_lecture_to_reduce_weighted_distance(solver, sample):
    campus, current = extra_room(sample)
    # The closure does not affect either baseline assignment.
    problem = problem_for(campus, current, "Close room A-101 on Monday during period 1.")
    before = current.model_dump_json(), problem.model_dump_json()
    result = optimization.optimize(campus, problem, WALKING, 5)
    recovered = result.optimized_world
    assert result.recovery_status == "complete" and result.solver_status == "feasible"
    assert result.verification.passed and result.verification.hard_violations == 0
    assert not problem.affected_session_ids
    assert recovered.assignments[0] == current.assignments[0]
    assert recovered.assignments[1].room_id == "room-a-105"
    assert calculate_movement(campus, current).weekly.student_distance_m == 252
    movement = calculate_movement(campus, recovered)
    assert movement.weekly.student_distance_m == result.objective_value == 126
    assert len(movement.transitions) == 1 and movement.transitions[0].origin_end_time == "11:00"
    assert recovered.resource_effects == problem.resource_effects
    assert before == (current.model_dump_json(), problem.model_dump_json())


@pytest.mark.parametrize(("statement", "status", "count"), [
    ("Close room A-104 on Monday.", "partial", 1),
    ("Close all academic buildings for the entire academic week.", "unavailable", 0),
])
def test_walking_does_not_drop_sessions_for_a_better_distance(solver, sample, statement, status, count):
    campus, current = constrained_campus(sample)
    problem = problem_for(campus, current, statement)
    result = optimization.optimize(campus, problem, WALKING, 5)
    assert result.recovery_status == status and result.objective_value is None
    if count:
        assert result.optimized_world.metrics.scheduled_sessions == count
        assert result.verification.hard_violations == 0
    else:
        assert result.solver_status == "infeasible"
        assert result.optimized_world is None


def test_unreachable_walking_route_preserves_feasible_recovery(solver, sample):
    campus, current = constrained_campus(sample)
    campus = campus.model_copy(update={
        "navigation_graph": campus.navigation_graph.model_copy(update={"edges": ()}),
    })
    problem = problem_for(campus, current, "Close room A-101 on Monday during period 1.")
    solution = optimization.optimize(campus, problem, WALKING, 5)
    assert solution.recovery_status == "complete"
    assert solution.objective_value is None
    assert solution.verification.passed
    assert calculate_movement(campus, solution.optimized_world).weekly.distance_status == "incomplete_routes"


def test_walking_keeps_same_room_transition_at_zero(solver, sample):
    data = sample("campus")
    data["sessions"][1]["required_room_type"] = "lab"
    data["baseline_assignments"][1]["room_id"] = "room-a-104"
    campus, current = constrained_campus(lambda _: data)
    problem = problem_for(campus, current, "Close room A-101 on Monday during period 1.")
    result = optimization.optimize(campus, problem, WALKING, 5)
    assert result.objective_value == 0
    assert result.optimized_world.assignments == current.assignments
    assert result.verification.passed


def test_precomputed_cross_building_distance_matches_reported_route(generated_campus):
    campus, current = generated_campus
    transition = calculate_movement(campus, current).transitions[0]
    assignments = tuple(
        assignment.model_copy(update={"room_id": "room-b-101"})
        if assignment.session_id == transition.destination_session_id else assignment
        for assignment in current.assignments
    )
    world = current.model_copy(update={"assignments": assignments})
    changed = next(item for item in calculate_movement(campus, world).transitions if item.id == transition.id)
    distances = room_distances(campus)
    assert changed.inter_building and changed.distance_m > 0
    assert distances[changed.origin_room_id]["room-b-101"] == pytest.approx(changed.distance_m)


BALANCE = OptimizationStrategy.BALANCE_UTILIZATION


def test_resource_metrics_lab_reduction_and_closure(sample):
    campus, current = constrained_campus(sample)
    usage = current.metrics.resources
    assert usage.occupied_room_periods == 3 and usage.available_room_periods == 12
    assert usage.student_periods == 189 and usage.occupied_seat_periods == 210
    assert usage.unused_seat_periods == 21 and usage.seat_utilization_percent == 90
    problem = problem_for(campus, current,
                          "Reduce room A-104 capacity to 63 on Monday during period 2; "
                          "close room A-101 on Monday during period 1.")
    reduced = problem.metrics.resources
    assert reduced.rooms["room-a-104"].occupied_seat_periods == 128
    assert reduced.seat_utilization_percent == pytest.approx(18900 / 208)
    assert reduced.unused_seat_periods == 19
    assert problem.metrics.room_utilization_percent == pytest.approx(300 / 11)


@pytest.mark.parametrize("capacity,room,waste", [(63, "room-a-105", 4), (62, "room-a-101", 21),
                                                  (80, "room-a-101", 21)])
def test_balance_fit_capacity_and_stability(solver, sample, capacity, room, waste):
    campus, current = extra_room(sample, capacity)
    problem = problem_for(campus, current, "Close room A-101 on Monday during period 1.")
    before = current.model_dump_json(), problem.model_dump_json()
    result = optimization.optimize(campus, problem, BALANCE, 5)
    world = result.optimized_world
    assert result.recovery_status == "complete" and result.solver_status == "feasible"
    assert world.assignments[1].room_id == room
    assert world.metrics.resources.unused_seat_periods == result.objective_value == waste
    assert world.metrics.resources.seat_utilization_percent == pytest.approx(18900 / (189 + waste))
    assert world.resource_effects == problem.resource_effects
    assert CampusIntelligence().verify(campus, world).passed
    assert before == (current.model_dump_json(), problem.model_dump_json())


def test_balance_temporary_restriction(solver, sample):
    campus, current = extra_room(sample, 64)
    problem = problem_for(campus, current, "Reduce room A-105 capacity to 62 on Monday during period 5.")
    result = optimization.optimize(campus, problem, BALANCE, 5)
    assert result.optimized_world.assignments == current.assignments
    assert result.verification.passed


def test_balance_infeasible_and_empty(solver, sample):
    campus, current = constrained_campus(sample)
    empty = problem_for(campus, current, "Make faculty-cse-001 unavailable on Monday.")
    assert empty.metrics.resources.seat_utilization_percent is None
    assert empty.metrics.room_utilization_percent == 0
    problem = problem_for(campus, current, "Close all academic buildings for the entire academic week.")
    assert problem.metrics.room_utilization_percent is None
    assert problem.metrics.resources.seat_utilization_percent is None
    assert problem.metrics.resources.unused_seat_periods == 0
    result = optimization.optimize(campus, problem, BALANCE, 5)
    assert result.solver_status == "infeasible" and result.recovery_status == "unavailable"
    assert result.optimized_world is None


def test_balance_partial(solver, sample):
    campus, current = constrained_campus(sample)
    problem = problem_for(campus, current, "Close room A-104 on Monday.")
    result = optimization.optimize(campus, problem, BALANCE, 5)
    assert result.recovery_status == "partial" and result.verification.passed
    assert result.optimized_world.unresolved_session_ids == problem.affected_session_ids
    assert result.optimized_world.metrics.resources.student_periods == 63

def test_expired_search_with_positive_budget_verifies_surviving_reservations(monkeypatch, sample):
    campus, current = constrained_campus(sample)
    problem = problem_for(campus, current, "Close room A-104 on Monday during period 2.")
    clock = iter((0, 5, 5))
    monkeypatch.setattr(optimization, "monotonic", lambda: next(clock))
    monkeypatch.setattr(optimization, "_solve", lambda *a, **kw: optimization.SearchResult(SolverStatus.UNKNOWN))
    result = optimization.optimize(campus, problem, STRATEGY, 1)
    assert result.solver_status == "heuristic"
    assert result.original_solver_status == "unknown"
    assert result.recovery_status == "partial"
    assert result.verification.passed
    assert result.optimized_world.assignments == problem.assignments
