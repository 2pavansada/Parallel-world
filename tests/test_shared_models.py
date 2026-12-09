from copy import deepcopy

import pytest
from pydantic import TypeAdapter, ValidationError

from shared.api_models import (
    ConfirmScenarioRequest, GenerateCampusRequest, JobStatusResponse, ParseScenarioResponse,
    SimulateScenarioRequest, StartOptimizationRequest, TimetableResponse, WorldComparison,
)
from shared.models import (
    Assignment, CampusDataset, CampusGenerationConfig, DisruptionEvent, NavigationGraph,
    OptimizationCandidate, OptimizationSolution, ResourceEffect, Scenario, TimeSlot,
    VerificationResult, World,
)


def test_demo_profile_and_small_fixture_are_distinct(sample):
    config = CampusGenerationConfig()
    assert (
        config.buildings, config.floor_count, config.room_count, config.student_count,
        config.cohort_count, config.faculty_count, config.weekly_slot_count,
        config.session_count, config.occupied_cohort_periods, config.seed,
    ) == (4, 16, 80, 1000, 16, 60, 30, 240, 272, 2026)
    assert config.lecture_capacity == 80
    assert sum(config.cohort_sizes) * config.department_count == config.student_count
    assert config.lab_duration_periods == 2
    assert GenerateCampusRequest().seed == config.seed
    data = sample("campus")
    data["campus"].update(dataset_kind="generated", checksum="ab" * 32)
    with pytest.raises(ValidationError, match="demo profile"):
        CampusDataset.model_validate(data)


def test_world_lineage_and_affected_ids_survive_recovery(sample):
    campus = CampusDataset.model_validate(sample("campus"))
    scenario = Scenario.model_validate(sample("scenario"))
    problem = World.model_validate(sample("world"))
    solution = OptimizationSolution.model_validate(sample("solution"))
    current_data = sample("world")
    current_data.update(
        id=problem.parent_world_id, world_type="current", parent_world_id=None, scenario_id=None,
        events=[], resource_effects=[], affected_session_ids=[], unresolved_session_ids=[],
        assignments=sample("campus")["baseline_assignments"], conflicts=[],
    )
    current_data["metrics"].update(
        scheduled_sessions=2, unscheduled_sessions=0, affected_sessions=0,
        conflict_count=0, room_utilization_percent=25,
    )
    current = World.model_validate(current_data)
    original = current.model_dump_json()
    scenario.validate_against_campus(campus)
    problem.validate_parent(current)
    solution.optimized_world.validate_parent(problem)
    for world in (current, problem, solution.optimized_world):
        world.validate_against_campus(campus)
    assert solution.optimized_world.affected_session_ids == problem.affected_session_ids
    assert solution.optimized_world.unresolved_session_ids == ()
    assert current.model_dump_json() == original
    with pytest.raises(ValidationError, match="frozen"):
        current.campus_id = "other-campus"
    changed = sample("solution")["optimized_world"]
    changed.update(affected_session_ids=[], conflicts=[])
    changed["metrics"]["affected_sessions"] = 0
    with pytest.raises(ValueError, match="changed disruption state"):
        World.model_validate(changed).validate_parent(problem)


@pytest.mark.parametrize(
    ("collection", "field", "bad_value", "error"),
    [
        ("rooms", "capacity", 0, "greater than 0"),
        ("rooms", "door_node_id", "missing-node", "valid floor and door"),
        ("rooms", "rect", {"x": 27, "y": 0, "width": 10, "depth": 8}, "within its building"),
        ("rooms", "floor_number", 2, "valid floor and door"),
        ("cohorts", "home_building_id", "missing-building", "unknown department or building"),
        ("faculty", "qualifications", ["MISSING"], "unknown department or subject"),
        ("faculty", "available_slot_ids", ["friday-8"], "unknown slot"),
        ("sessions", "campus_id", "other-campus", "unknown campus or cohort"),
        ("sessions", "subject_name", "Wrong subject", "matching subject"),
        ("baseline_assignments", "slot_id", "thursday-1", "unknown resource or start slot"),
    ],
)
def test_invalid_dataset_shapes_and_references(sample, collection, field, bad_value, error):
    data = sample("campus")
    data[collection][0][field] = bad_value
    with pytest.raises(ValidationError, match=error):
        CampusDataset.model_validate(data)


def test_duplicate_and_missing_dataset_rows(sample):
    data = sample("campus")
    data["sessions"].append(deepcopy(data["sessions"][0]))
    with pytest.raises(ValidationError, match="Duplicate session ID"):
        CampusDataset.model_validate(data)
    data = sample("campus")
    data["baseline_assignments"].pop()
    with pytest.raises(ValidationError, match="each session exactly once"):
        CampusDataset.model_validate(data)


def test_campus_scopes_can_reuse_local_identifiers(sample):
    first = CampusDataset.model_validate(sample("campus"))
    data = sample("campus")
    data["campus"]["id"] = "other-campus"
    for session in data["sessions"]:
        session["campus_id"] = "other-campus"
    second = CampusDataset.model_validate(data)
    assert first.rooms[0].id == second.rooms[0].id
    with pytest.raises(ValueError, match="different campus"):
        Scenario.model_validate(sample("scenario")).validate_against_campus(second)


def test_navigation_edges_are_undirected_and_have_valid_endpoints(sample):
    graph = sample("campus")["navigation_graph"]
    edge = graph["edges"][0]
    graph["edges"].append({"source": edge["target"], "target": edge["source"], "distance_m": 2})
    with pytest.raises(ValidationError, match="Duplicate undirected edge"):
        NavigationGraph.model_validate(graph)
    graph["edges"][-1]["target"] = "unknown"
    with pytest.raises(ValidationError, match="two distinct existing nodes"):
        NavigationGraph.model_validate(graph)


@pytest.mark.parametrize("slot_id,start,end", [
    ("friday-1", "09:00", "10:00"),
    ("monday-1", "09:00+05:30", "10:00+05:30"),
    ("monday-1", "10:00", "09:00"),
])
def test_invalid_slot_encoding(slot_id, start, end):
    with pytest.raises(ValidationError):
        TimeSlot(id=slot_id, day="monday", period=1, start_time=start, end_time=end)


def test_start_slot_shape_does_not_claim_feasibility(sample):
    data = sample("campus")
    assignment = data["baseline_assignments"][0]
    assignment["slot_id"] = "monday-2"  # Lab would span a break.
    assignment["room_id"] = "room-a-101"  # Lecture room cannot host this lab.
    data["faculty"][0]["available_slot_ids"] = ["monday-1"]
    campus = CampusDataset.model_validate(data)
    assert campus.baseline_assignments[0].slot_id == "monday-2"
    candidate = OptimizationCandidate.model_validate({
        "strategy": "minimize_disruption", "solver_status": "feasible", "runtime_seconds": 0,
        "assignments": [assignment, assignment],
    })
    assert len(candidate.assignments) == 2  # Independent verifier can diagnose the duplicate.


@pytest.mark.parametrize("changes", [
    {"status": "unscheduled"},
    {"room_id": None},
    {"slot_id": None},
    {"status": "unknown"},
    {"unexpected": 1},
])
def test_assignment_union_rejects_invalid_resources(sample, changes):
    assignment = sample("campus")["baseline_assignments"][0]
    with pytest.raises(ValidationError):
        TypeAdapter(Assignment).validate_python({**assignment, **changes})


@pytest.mark.parametrize("changes", [
    {"type": "floor_closure"},
    {"type": "capacity_reduction"},
    {"floor_number": 2},
    {"days": []},
    {"days": ["monday", "monday"]},
    {"periods": [7]},
    {"periods": [True]},
])
def test_disruption_variants_require_typed_payloads(sample, changes):
    event = sample("scenario")["events"][0]
    with pytest.raises(ValidationError):
        TypeAdapter(DisruptionEvent).validate_python({**event, **changes})


def test_event_reference_and_effect_validation(sample):
    data = sample("scenario")
    campus = CampusDataset.model_validate(sample("campus"))
    data["events"][0].update(type="floor_closure", target_id="building-a", floor_number=2)
    with pytest.raises(ValueError, match="unknown building floor"):
        Scenario.model_validate(data).validate_against_campus(campus)
    data["events"][0].update(type="capacity_reduction", target_id="room-a-104",
                             floor_number=None, new_capacity=65)
    with pytest.raises(ValueError, match="lower the baseline"):
        Scenario.model_validate(data).validate_against_campus(campus)
    effect = sample("world")["resource_effects"][0]
    with pytest.raises(ValidationError, match="Closure takes precedence"):
        ResourceEffect.model_validate({**effect, "capacity_limit": 30})
    effect.update(unavailable=False, capacity_limit=30)
    assert ResourceEffect.model_validate(effect).capacity_limit == 30


@pytest.mark.parametrize("field,value", [
    ("affected_session_ids", ["unknown"]),
    ("unresolved_session_ids", []),
    ("parent_world_id", None),
    ("conflicts", []),
])
def test_problem_world_rejects_inconsistent_snapshot(sample, field, value):
    with pytest.raises(ValidationError):
        World.model_validate({**sample("world"), field: value})


def test_verified_partial_and_unavailable_outcomes(sample):
    data = sample("solution")
    problem = sample("world")
    optimized = data["optimized_world"]
    for field in ("assignments", "unresolved_session_ids", "conflicts", "metrics"):
        optimized[field] = problem[field]
    verification = data["verification"]
    verification.update(unscheduled_sessions=1, unresolved_session_ids=problem["unresolved_session_ids"])
    assert VerificationResult.model_validate(verification).passed
    with pytest.raises(ValidationError, match="must match unresolved"):
        OptimizationSolution.model_validate(data)
    data["recovery_status"] = "partial"
    assert OptimizationSolution.model_validate(data).recovery_status == "partial"
    for assignment in optimized["assignments"]:
        assignment.update(status="unscheduled", room_id=None, faculty_id=None, slot_id=None)
    optimized["unresolved_session_ids"] = [a["session_id"] for a in optimized["assignments"]]
    optimized["metrics"].update(scheduled_sessions=0, unscheduled_sessions=2, room_utilization_percent=0)
    verification.update(unscheduled_sessions=2, unresolved_session_ids=optimized["unresolved_session_ids"])
    with pytest.raises(ValidationError, match="all-unscheduled"):
        OptimizationSolution.model_validate(data)
    data.update(recovery_status="unavailable", optimized_world=None)
    assert OptimizationSolution.model_validate(data).optimized_world is None
    data.update(solver_status="unknown", verification=None)
    assert OptimizationSolution.model_validate(data).verification is None


def test_api_request_and_job_outcome_shapes(sample):
    event = sample("scenario")["events"][0]
    request = ConfirmScenarioRequest(campus_id="fixture-campus", name="Closure", events=[event])
    request.validate_against_campus(CampusDataset.model_validate(sample("campus")))
    assert request.original_statement is None
    assert ParseScenarioResponse(status="parsed", events=[event], clarification=None).events
    assert ParseScenarioResponse(status="clarification_required", events=[], clarification="Which floor?")
    with pytest.raises(ValidationError):
        ParseScenarioResponse(status="unsupported", events=[event], clarification=None)
    assert StartOptimizationRequest(scenario_id="s", problem_world_id="w").time_limit_seconds == 30
    with pytest.raises(ValidationError):
        StartOptimizationRequest(scenario_id="s", problem_world_id="w", time_limit_seconds=31)
    with pytest.raises(ValidationError):
        SimulateScenarioRequest(unexpected=True)
    assert JobStatusResponse(job_id="j", status="completed", solution_id="s").error is None
    with pytest.raises(ValidationError):
        JobStatusResponse(job_id="j", status="completed")
    with pytest.raises(ValidationError):
        JobStatusResponse(job_id="j", status="failed")


def test_timetable_payload_carries_sessions_slots_and_display_labels(sample):
    data = sample("campus")
    row = {
        "session": data["sessions"][0], "assignment": data["baseline_assignments"][0],
        "department_id": "dept-cse", "cohort_name": "CSE Year 1",
        "assigned_faculty_name": "Synthetic Faculty 001", "room_code": "A-104",
    }
    args = dict(campus_id="fixture-campus", world_id="fixture-current", time_slots=data["time_slots"])
    assert TimetableResponse(rows=[row], **args).rows[0].session.duration_periods == 2
    row["room_code"] = None
    with pytest.raises(ValidationError, match="labels are required"):
        TimetableResponse(rows=[row], **args)


def test_comparison_without_optimized_world(sample):
    problem = sample("world")["metrics"]
    args = dict(
        scenario_id="s", current_world_id="current", problem_world_id="problem",
        current_metrics=problem, problem_metrics=problem, optimized_world_id=None,
        optimized_metrics=None,
    )
    assert WorldComparison(solution_id=None, verification_status=None, **args)
    assert WorldComparison(solution_id="s", verification_status="unavailable", **args)
    with pytest.raises(ValidationError):
        WorldComparison(solution_id="s", verification_status="complete", **args)
