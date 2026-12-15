from datetime import UTC, datetime

import pytest

from backend.database import Repository
from demos.pscmr_relocation import CAMPUS_ID, install
from intelligence.engine import CampusIntelligence
from intelligence.movement import calculate_movement
from intelligence.optimization import verify_assignments
from shared.models import Scenario


def test_friday_relocation(tmp_path):
    pytest.importorskip("ortools.sat.python.cp_model")
    database = tmp_path / "demo.db"
    world_id = install(database)
    assert install(database) == world_id
    repo = Repository(database)
    campus, current = repo.campus(CAMPUS_ID), repo.current(CAMPUS_ID)
    engine = CampusIntelligence()
    assert engine.verify(campus, current).passed
    baseline = {row.session_id: row for row in current.assignments}
    assert {s.subject_name: (baseline[s.id].slot_id, baseline[s.id].room_id) for s in campus.sessions} == {
        "Mathematics": ("friday-4", "room-te-104"), "Programming": ("friday-5", "room-te-101"),
        "Data Structures": ("friday-6", "room-te-104"),
    }
    statement = "Close room TE-101 on Friday during period 5."
    events = engine.parse(campus, statement).events
    problem = engine.simulate(campus, current, Scenario(
        id="test-closure", campus_id=CAMPUS_ID, name=statement, events=events,
        status="confirmed", created_at=datetime.now(UTC),
    ))
    assert problem.affected_session_ids == ("session-PRO-001",)
    solution = engine.optimize(campus, problem, "minimize_disruption", 5)
    world = solution.optimized_world
    assert world and solution.recovery_status == "complete" and solution.solver_status == "optimal"
    assert engine.verify(campus, world) == solution.verification
    assert solution.verification.passed and not solution.verification.unscheduled_sessions
    assert world.resource_effects == problem.resource_effects
    assert (world.metrics.room_changes, world.metrics.slot_changes, world.metrics.faculty_changes) == (1, 0, 0)
    programming = next(a for a in world.assignments if a.session_id == problem.affected_session_ids[0])
    # TE-105 is spare on Friday. Both neighboring classes already use TE-104.
    assert programming.room_id == "room-te-105"
    assert programming.slot_id == "friday-5"
    assert all(a == baseline[a.session_id] for a in world.assignments if a != programming)
    for room, reason in [("room-te-101", "resource_unavailable"), ("room-te-102", "capacity_violation"),
                         ("room-te-103", "capacity_violation")]:
        invalid = tuple(a.model_copy(update={"room_id": room}) if a == programming else a for a in world.assignments)
        assert reason in {v.type for v in verify_assignments(campus, problem, invalid).violations}
    movement = calculate_movement(campus, world)
    assert [t.distance_m for t in movement.transitions] == [14, 14]
    assert movement.weekly.student_distance_m == 2 * 14 * 30
    assert calculate_movement(campus, problem).weekly.omitted_transitions == 2
    # With the spare room closed too, the same solver can use TE-104 with no walking.
    extra = "Close room TE-105 on Friday during period 5."
    events = engine.parse(campus, statement.rstrip(".") + "; " + extra).events
    two_closures = engine.simulate(campus, current, Scenario(
        id="both-closed", campus_id=CAMPUS_ID, name=extra, events=events,
        status="confirmed", created_at=datetime.now(UTC),
    ))
    fallback = engine.optimize(campus, two_closures, "minimize_disruption", 5)
    assert fallback.verification.passed and fallback.recovery_status == "complete"
    assert all(a.room_id == "room-te-104" for a in fallback.optimized_world.assignments)
    same_room = calculate_movement(campus, fallback.optimized_world)
    assert [(t.status, t.distance_m) for t in same_room.transitions] == [("same_room", 0)] * 2
    assert repo.current(CAMPUS_ID) == current


def test_same_period_beats_a_time_change_even_when_two_resources_must_change(tmp_path):
    pytest.importorskip("ortools.sat.python.cp_model")
    database = tmp_path / "tradeoff.db"
    install(database)
    repo = Repository(database)
    campus, current = repo.campus(CAMPUS_ID), repo.current(CAMPUS_ID)
    # Qualify a substitute in this test only. The original faculty and room are both
    # free in other periods, so moving time would require only one changed field.
    campus = campus.model_copy(update={"faculty": tuple(
        f.model_copy(update={"qualifications": (*f.qualifications, "PRO")}) if f.id == "faculty-CSE-001" else f
        for f in campus.faculty
    )})
    statement = ("Close room TE-101 on Friday during period 5; "
                 "make faculty-CSE-002 unavailable on Friday during period 5.")
    engine = CampusIntelligence()
    scenario = Scenario(id="test-tradeoff", campus_id=CAMPUS_ID, name="Friday recovery",
                        events=engine.parse(campus, statement).events, status="confirmed", created_at=datetime.now(UTC))
    problem = engine.simulate(campus, current, scenario)
    result = engine.optimize(campus, problem, "minimize_disruption", 5)
    assert result.verification.passed and result.recovery_status == "complete"
    metrics = result.optimized_world.metrics
    assert (metrics.slot_changes, metrics.room_changes, metrics.faculty_changes) == (0, 1, 1)
