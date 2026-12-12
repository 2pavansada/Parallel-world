from collections import Counter, defaultdict
from datetime import UTC, datetime
from math import dist

import pytest

from intelligence.engine import CampusIntelligence
from intelligence.schedule import detect_conflicts
from shared.models import CampusGenerationConfig, Scenario


@pytest.fixture(scope="module")
def generated():
    return CampusIntelligence().generate(CampusGenerationConfig())


def scenario_for(campus, text):
    result = CampusIntelligence().parse(campus, text)
    assert result.status == "parsed", result.clarification
    return Scenario(
        id="test-scenario", campus_id=campus.campus.id, name=text, events=result.events,
        status="confirmed", created_at=datetime.now(UTC),
    )


def test_deterministic_content_and_exact_counts(generated):
    campus, world = generated
    repeat, _ = CampusIntelligence().generate(CampusGenerationConfig())
    different, _ = CampusIntelligence().generate(CampusGenerationConfig(seed=2027))
    assert campus.campus.checksum == repeat.campus.checksum != different.campus.checksum
    assert campus.campus.id != repeat.campus.id
    assert campus.baseline_assignments == repeat.baseline_assignments
    assert len(campus.departments) == len(campus.buildings) == 4
    assert len(campus.floors) == 16
    assert Counter(room.room_type for room in campus.rooms) == {"lecture": 48, "lab": 16, "seminar": 16}
    assert sum(cohort.student_count for cohort in campus.cohorts) == 1000
    assert (len(campus.cohorts), len(campus.faculty), len(campus.sessions), len(campus.time_slots)) == (16, 60, 240, 30)
    assert sum(session.duration_periods for session in campus.sessions) == 272
    assert world.metrics.room_utilization_percent == pytest.approx(100 * 272 / 2400)
    assert world.metrics.estimated_walking_distance_m is None


def test_navigation_nodes_are_connected_and_weighted(generated):
    campus, _ = generated
    nodes = {node.id: node for node in campus.navigation_graph.nodes}
    adjacency = defaultdict(set)
    for edge in campus.navigation_graph.edges:
        a, b = nodes[edge.source], nodes[edge.target]
        assert edge.distance_m == pytest.approx(dist((a.x, a.y, a.elevation), (b.x, b.y, b.elevation)))
        adjacency[a.id].add(b.id)
        adjacency[b.id].add(a.id)
    visited = set()
    pending = [next(iter(nodes))]
    while pending:
        node = pending.pop()
        if node not in visited:
            visited.add(node)
            pending.extend(adjacency[node] - visited)
    assert visited == nodes.keys()
    assert {node.node_type for node in nodes.values()} == {"entrance", "room_door", "corridor", "stair", "outdoor"}
    for room in campus.rooms:
        door = nodes[room.door_node_id]
        assert door.floor_number == room.floor_number
        assert door.elevation == (room.floor_number - 1) * 3.5


def test_baseline_occupancy_independently(generated):
    campus, world = generated
    sessions = {session.id: session for session in campus.sessions}
    rooms = {room.id: room for room in campus.rooms}
    faculty = {person.id: person for person in campus.faculty}
    slots = {slot.id: slot for slot in campus.time_slots}
    occupied = set()
    load = Counter()
    for assignment in world.assignments:
        session = sessions[assignment.session_id]
        teacher = faculty[assignment.faculty_id]
        room = rooms[assignment.room_id]
        start = slots[assignment.slot_id]
        assert room.room_type == session.required_room_type
        assert room.capacity >= session.enrollment
        assert session.subject_code in teacher.qualifications
        if session.duration_periods == 2:
            assert start.period in {1, 3, 5}
        previous = None
        for period in range(start.period, start.period + session.duration_periods):
            slot = slots[f"{start.day}-{period}"]
            if previous:
                assert previous.end_time == slot.start_time
            previous = slot
            assert slot.id in teacher.available_slot_ids
            resources = {(resource, slot.id) for resource in (assignment.faculty_id, assignment.room_id, session.cohort_id)}
            assert not (occupied & resources)
            occupied.update(resources)
            load[teacher.id, slot.day] += 1
    assert all(periods <= faculty[person].max_daily_periods for (person, _), periods in load.items())
    assert CampusIntelligence().verify(campus, world).passed
    assert world.metrics.scheduled_sessions == 240
    assert world.metrics.hard_violations == world.metrics.conflict_count == 0


@pytest.mark.parametrize(("text", "kind"), [
    ("Close room A-101 on Monday during periods 1 to 3.", "room_closure"),
    ("Close floor 2 of building B on Tuesday and Wednesday.", "floor_closure"),
    ("Close building C on Friday.", "building_closure"),
    ("Make faculty-cse-001 unavailable on Monday.", "faculty_absence"),
    ("Reduce the capacity of room A-101 to 30 students on Monday.", "capacity_reduction"),
])
def test_supported_disruptions(generated, text, kind):
    campus, current = generated
    original = current.model_dump_json()
    baseline = campus.model_dump_json()
    scenario = scenario_for(campus, text)
    assert scenario.events[0].type == kind
    problem = CampusIntelligence().simulate(campus, current, scenario)
    assert problem.affected_session_ids
    assert problem.affected_session_ids == problem.unresolved_session_ids
    assert problem.metrics.conflict_count == len(problem.unresolved_session_ids)
    assert problem.metrics.hard_violations == 0
    assert {finding.category for finding in problem.conflicts} == {"disruption_impact", "unscheduled"}
    assert current.model_dump_json() == original and campus.model_dump_json() == baseline


@pytest.mark.parametrize(("text", "status"), [
    ("Close building B", "clarification_required"),
    ("Close room 101 on Monday", "clarification_required"),
    ("Close room A-101 on the weekend", "clarification_required"),
    ("Close room A-101 on Monday during periods 6 to 2", "clarification_required"),
    ("Close floor 9 of building B on Monday", "clarification_required"),
    ("Reduce room A-101 capacity to 100 on Monday", "clarification_required"),
    ("Close building B on Monday; close room 101 on Friday", "clarification_required"),
    ("Tell me how to improve scheduling", "unsupported"),
])
def test_uncertain_or_unsupported_input_does_not_emit_events(generated, text, status):
    campus, _ = generated
    result = CampusIntelligence().parse(campus, text)
    assert result.status == status
    assert result.clarification
    assert result.events == ()


def test_overlap_precedence_and_utilization(generated):
    campus, current = generated
    scenario = scenario_for(campus, (
        "Reduce room A-101 capacity to 55 on Monday; reduce room A-101 capacity to 30 on Monday; "
        "close room A-101 on Monday during period 1"
    ))
    problem = CampusIntelligence().simulate(campus, current, scenario)
    effects = {effect.slot_id: effect for effect in problem.resource_effects}
    assert effects["monday-1"].unavailable and effects["monday-1"].capacity_limit is None
    assert len(effects["monday-1"].event_ids) == 3
    assert not effects["monday-2"].unavailable and effects["monday-2"].capacity_limit == 30
    durations = {session.id: session.duration_periods for session in campus.sessions}
    removed = sum(durations[session_id] for session_id in problem.affected_session_ids)
    assert problem.metrics.room_utilization_percent == pytest.approx(100 * (272 - removed) / 2399)
    assert len(set(problem.affected_session_ids)) == len(problem.affected_session_ids)


def test_closure_of_second_lab_period_unschedules_entire_lab(generated):
    campus, current = generated
    lab_ids = {session.id for session in campus.sessions if session.duration_periods == 2}
    booking = next(item for item in current.assignments if item.session_id in lab_ids)
    day, period = booking.slot_id.split("-")
    room = next(room for room in campus.rooms if room.id == booking.room_id)
    scenario = scenario_for(campus, f"Close room {room.room_code} on {day} during period {int(period) + 1}.")
    problem = CampusIntelligence().simulate(campus, current, scenario)
    assert problem.affected_session_ids == (booking.session_id,)
    assert problem.metrics.room_utilization_percent == pytest.approx(100 * 270 / 2399)


def test_full_campus_closure_has_undefined_utilization(generated):
    campus, current = generated
    scenario = scenario_for(campus, "Close all academic buildings for the entire academic week.")
    problem = CampusIntelligence().simulate(campus, current, scenario)
    assert problem.metrics.room_utilization_percent is None
    assert problem.metrics.scheduled_sessions == 0
    assert problem.metrics.affected_sessions == problem.metrics.unscheduled_sessions == 240
    assert problem.metrics.conflict_count == 240


def test_conflict_detector_rebuilds_hard_findings(generated):
    campus, current = generated
    lab = next(session for session in campus.sessions if session.duration_periods == 2)
    booking = next(item for item in current.assignments if item.session_id == lab.id)
    broken = booking.model_copy(update={"slot_id": "monday-2"})
    assert "invalid_occupancy" in {f.type for f in detect_conflicts(campus, [broken])}
    lecture = next(session for session in campus.sessions if session.required_room_type == "lecture"
                   and session.cohort_id == lab.cohort_id)
    custom_campus = campus.model_copy(update={
        "rooms": tuple(room.model_copy(update={"capacity": 30}) if room.id == booking.room_id else room
                       for room in campus.rooms),
        "faculty": tuple(person.model_copy(update={"available_slot_ids": (), "max_daily_periods": 1})
                         if person.id == booking.faculty_id else person for person in campus.faculty),
    })
    conflict = booking.model_copy(update={"session_id": lecture.id})
    findings = detect_conflicts(custom_campus, [booking, conflict])
    assert {
        "capacity_violation", "room_type_mismatch", "faculty_unqualified", "resource_unavailable",
        "room_double_booking", "faculty_double_booking", "cohort_double_booking", "faculty_daily_load",
    } <= {finding.type for finding in findings}
    assignments = tuple(broken if a.session_id == lab.id else a for a in current.assignments)
    corrupt = current.model_copy(update={"assignments": assignments})
    assert not CampusIntelligence().verify(campus, corrupt).passed

@pytest.mark.parametrize(("statement", "target", "floor", "event_count"), [
    ("Close the second floor of Building B on Tuesday and Wednesday.", "building-b", 2, 1),
    ("Make faculty member faculty-cse-001 unavailable on Monday.", "faculty-cse-001", None, 1),
    ("Close the entire campus for the complete academic week.", None, None, 4),
])
def test_jury_scenario_wording(generated, statement, target, floor, event_count):
    campus, _ = generated
    scenario = scenario_for(campus, statement)
    assert len(scenario.events) == event_count
    if target:
        assert scenario.events[0].target_id == target
        assert getattr(scenario.events[0], "floor_number", None) == floor
    else:
        assert {event.target_id for event in scenario.events} == {b.id for b in campus.buildings}
        assert all(len(event.days) == 5 and len(event.periods) == 6 for event in scenario.events)
