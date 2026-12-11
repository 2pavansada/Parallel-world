import pytest

from intelligence.engine import CampusIntelligence
from intelligence.movement import calculate_movement, shortest_path
from shared.models import CampusGenerationConfig, ScheduledAssignment, UnscheduledAssignment
from shared.movement import MovementQuery


@pytest.fixture(scope="module")
def campus_world():
    return CampusIntelligence().generate(CampusGenerationConfig())


def test_dijkstra_uses_weights_and_reports_disconnected_nodes():
    adjacency = {
        "A": [("B", 50), ("C", 3)], "B": [("A", 50), ("C", 4)],
        "C": [("A", 3), ("B", 4)], "D": [],
    }
    assert shortest_path(adjacency, "A", "B") == (("A", 0), ("C", 3), ("B", 7))
    assert not shortest_path(adjacency, "A", "D")
    assert not shortest_path(adjacency, "A", "missing")


def activities(campus, world, *, destination="room-a-101"):
    cohort = "cohort-cse-y1"
    lab = next(s for s in campus.sessions if s.cohort_id == cohort and s.duration_periods == 2)
    lectures = [s for s in campus.sessions if s.cohort_id == cohort and s.duration_periods == 1]
    first = ScheduledAssignment(
        session_id=lab.id, status="scheduled", room_id="room-a-104", faculty_id=lab.faculty_id,
        slot_id="monday-1",
    )
    second = ScheduledAssignment(
        session_id=lectures[0].id, status="scheduled", room_id=destination,
        faculty_id=lectures[0].faculty_id, slot_id="monday-3",
    )
    tomorrow = ScheduledAssignment(
        session_id=lectures[1].id, status="scheduled", room_id="room-a-101",
        faculty_id=lectures[1].faculty_id, slot_id="tuesday-1",
    )
    campus = campus.model_copy(update={"baseline_assignments": (first, second, tomorrow)})
    return campus, world.model_copy(update={"assignments": (tomorrow, second, first)}), cohort


@pytest.mark.parametrize(("room", "status", "cross_floor", "cross_building"), [
    ("room-a-104", "same_room", False, False),
    ("room-a-101", "routed", False, False),
    ("room-a-201", "routed", True, False),
    ("room-b-101", "routed", False, True),
])
def test_calculation_orders_sessions_and_uses_weighted_geometry(
    campus_world, room, status, cross_floor, cross_building,
):
    campus, world, cohort = activities(*campus_world, destination=room)
    result = calculate_movement(campus, world, MovementQuery(cohort_id=cohort, day="monday"))
    transition, = result.transitions
    assert transition.status == status
    assert transition.inter_floor == cross_floor
    assert transition.inter_building == cross_building
    assert transition.available_minutes == 15
    assert transition.origin_slot_id == "monday-1" and transition.destination_slot_id == "monday-3"
    assert result.weekly.transitions == 1
    assert result.daily[1].summary.distance_status == "no_transitions"
    weights = {frozenset((e.source, e.target)): e.distance_m for e in campus.navigation_graph.edges}
    assert transition.distance_m == pytest.approx(sum(
        weights[frozenset((a.node.id, b.node.id))] for a, b in zip(transition.path, transition.path[1:])
    ))
    assert result.weekly.student_distance_m == pytest.approx(transition.distance_m * 63)
    assert result.daily[0].summary.representative_distance_m == transition.distance_m


@pytest.mark.parametrize("missing_node", [False, True])
def test_route_unavailability_is_explicit(campus_world, missing_node):
    campus, world, cohort = activities(*campus_world)
    graph = campus.navigation_graph.model_copy(update={"edges": ()})
    if missing_node:
        graph = graph.model_copy(update={"nodes": tuple(node for node in graph.nodes if node.id != "node-a-101")})
    campus = campus.model_copy(update={"navigation_graph": graph})
    result = calculate_movement(campus, world, MovementQuery(cohort_id=cohort))
    assert result.transitions[0].status == ("missing_endpoint" if missing_node else "unreachable")
    assert result.weekly.unavailable_routes == 1
    assert result.weekly.student_distance_m is None


def test_unresolved_baseline_activity_suppresses_bridge_without_mutating_world(campus_world):
    campus, world, cohort = activities(*campus_world)
    third, middle, first = world.assignments
    third = third.model_copy(update={"slot_id": "monday-5"})
    campus = campus.model_copy(update={"baseline_assignments": (first, middle, third)})
    world = world.model_copy(update={"assignments": (
        first, UnscheduledAssignment(session_id=middle.session_id, status="unscheduled"), third,
    )})
    original = world.model_dump()
    result = calculate_movement(campus, world, MovementQuery(cohort_id=cohort))
    assert result.transitions == ()
    assert result.weekly.omitted_transitions == 2
    assert result.weekly.student_distance_m is None
    assert world.model_dump() == original


def test_daily_totals_reconcile_with_the_week(campus_world):
    campus, world = campus_world
    result = calculate_movement(campus, world)
    assert result.weekly.transitions == sum(day.summary.transitions for day in result.daily) == 160
    assert result.weekly.student_distance_m == pytest.approx(sum(day.summary.student_distance_m for day in result.daily))
    assert result.weekly.student_distance_m > result.weekly.representative_distance_m
