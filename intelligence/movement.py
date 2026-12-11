"""Schedule-derived cohort travel on the campus's weighted navigation graph."""

from collections import Counter, defaultdict
from functools import cache
from heapq import heappop, heappush

from shared.models import CampusDataset, ScheduledAssignment, Weekday, World
from shared.movement import (
    MovementCohort, MovementDay, MovementQuery, MovementResponse, MovementSummary,
    MovementTransition, RoutePoint,
)


def _dijkstra(adjacency, origin: str, destination: str | None = None):
    queue = [(0.0, origin)]
    distances = {origin: 0.0}
    previous = {}
    while queue:
        distance, node = heappop(queue)
        if distance != distances[node]:
            continue
        if node == destination:
            break
        for neighbor, weight in adjacency[node]:
            candidate = distance + weight
            if candidate < distances.get(neighbor, float("inf")):
                distances[neighbor] = candidate
                previous[neighbor] = node
                heappush(queue, (candidate, neighbor))
    return distances, previous


def shortest_path(adjacency, origin: str, destination: str) -> tuple[tuple[str, float], ...]:
    """Return node IDs and cumulative edge weights, or an empty path."""
    if origin not in adjacency or destination not in adjacency:
        return ()
    distances, previous = _dijkstra(adjacency, origin, destination)
    if destination not in distances:
        return ()
    node = destination
    path = [(node, distances[node])]
    while node != origin:
        node = previous[node]
        path.append((node, distances[node]))
    return tuple(reversed(path))


def _adjacency(campus: CampusDataset) -> dict[str, list[tuple[str, float]]]:
    adjacency = {node.id: [] for node in campus.navigation_graph.nodes}
    for edge in campus.navigation_graph.edges:
        adjacency[edge.source].append((edge.target, edge.distance_m))
        adjacency[edge.target].append((edge.source, edge.distance_m))
    return adjacency


def room_distances(campus: CampusDataset) -> dict[str, dict[str, float]]:
    """Compute each door's distances once. Disconnected pairs are absent."""
    adjacency = _adjacency(campus)
    by_door = {
        door: _dijkstra(adjacency, door)[0]
        for door in {room.door_node_id for room in campus.rooms} & adjacency.keys()
    }
    result = {}
    for origin in campus.rooms:
        distances = by_door.get(origin.door_node_id, {})
        result[origin.id] = {
            destination.id: 0.0 if origin.id == destination.id else distances[destination.door_node_id]
            for destination in campus.rooms
            if origin.id == destination.id or destination.door_node_id in distances
        }
    return result


def summarize(transitions: list[MovementTransition], omitted: int) -> MovementSummary:
    distances = [row.distance_m for row in transitions if row.distance_m is not None]
    unavailable = len(transitions) - len(distances)
    complete = bool(distances) and not unavailable
    return MovementSummary(
        transitions=len(transitions), unavailable_routes=unavailable, omitted_transitions=omitted,
        inter_building_transitions=sum(row.inter_building for row in transitions),
        inter_floor_transitions=sum(row.inter_floor for row in transitions),
        representative_distance_m=sum(distances) if complete else None,
        student_distance_m=sum(row.distance_m * row.cohort_size for row in transitions) if complete else None,
        average_transition_m=sum(distances) / len(distances) if complete else None,
        longest_transition_m=max(distances) if complete else None,
        distance_status="incomplete_routes" if unavailable else "available" if complete else "no_transitions",
    )


def calculate_movement(
    campus: CampusDataset, world: World, query: MovementQuery | None = None,
) -> MovementResponse:
    query = query or MovementQuery()
    cohorts = {item.id: item for item in campus.cohorts}
    rooms = {item.id: item for item in campus.rooms}
    sessions = {item.id: item for item in campus.sessions
                if query.cohort_id is None or item.cohort_id == query.cohort_id}
    slots = {slot.id: slot for slot in campus.time_slots}
    slot_by_period = {(slot.day, slot.period): slot for slot in campus.time_slots}
    nodes = {node.id: node for node in campus.navigation_graph.nodes}
    adjacency = _adjacency(campus)
    path_for = cache(lambda origin, destination: shortest_path(adjacency, origin, destination))
    by_day = defaultdict(list)
    originals = defaultdict(list)
    scheduled = set()
    for assignment in world.assignments:
        if isinstance(assignment, ScheduledAssignment) and assignment.session_id in sessions:
            slot = slots[assignment.slot_id]
            cohort = sessions[assignment.session_id].cohort_id
            by_day[cohort, slot.day].append(assignment)
            scheduled.add(assignment.session_id)
    for assignment in campus.baseline_assignments:
        if isinstance(assignment, ScheduledAssignment) and assignment.session_id in sessions:
            slot = slots[assignment.slot_id]
            originals[sessions[assignment.session_id].cohort_id, slot.day].append(assignment)
    omitted = Counter()
    results = defaultdict(list)
    for (cohort_id, day) in sorted(by_day.keys() | originals.keys()):
        key = cohort_id, day
        sort_key = lambda assignment: (slots[assignment.slot_id].period, assignment.session_id)
        actual = sorted(by_day[key], key=sort_key)
        baseline = sorted(originals[key], key=sort_key)
        missing_periods = [slots[a.slot_id].period for a in baseline if a.session_id not in scheduled]
        omitted[day] += sum(
            first.session_id not in scheduled or second.session_id not in scheduled
            for first, second in zip(baseline, baseline[1:])
        )
        for first, second in zip(actual, actual[1:]):
            start = slots[first.slot_id]
            arrival = slots[second.slot_id]
            if any(start.period < period <= arrival.period for period in missing_periods):
                continue
            end = slot_by_period[day, start.period + sessions[first.session_id].duration_periods - 1]
            origin, destination = rooms[first.room_id], rooms[second.room_id]
            if origin.id == destination.id:
                status = "same_room"
                path = ((origin.door_node_id, 0.0),) if origin.door_node_id in nodes else ()
            elif origin.door_node_id not in nodes or destination.door_node_id not in nodes:
                status, path = "missing_endpoint", ()
            else:
                path = path_for(origin.door_node_id, destination.door_node_id)
                status = "routed" if path else "unreachable"
            points = tuple(RoutePoint(node=nodes[node_id], distance_from_origin_m=distance)
                           for node_id, distance in path)
            first_hour, first_minute = map(int, end.end_time.split(":"))
            next_hour, next_minute = map(int, arrival.start_time.split(":"))
            results[day].append(MovementTransition(
                id=f"{first.session_id}--{second.session_id}", cohort_id=cohort_id,
                cohort_size=cohorts[cohort_id].student_count, day=day,
                origin_session_id=first.session_id, destination_session_id=second.session_id,
                origin_room_id=origin.id, destination_room_id=destination.id,
                origin_slot_id=start.id, destination_slot_id=arrival.id,
                origin_end_time=end.end_time, destination_start_time=arrival.start_time,
                available_minutes=(next_hour - first_hour) * 60 + next_minute - first_minute,
                path=points, status=status,
                distance_m=path[-1][1] if path else 0.0 if status == "same_room" else None,
                inter_building=origin.building_id != destination.building_id,
                inter_floor=origin.floor_number != destination.floor_number or any(
                    a.node.elevation != b.node.elevation for a, b in zip(points, points[1:])
                ),
            ))
    days = tuple(day for day in Weekday if any(slot.day == day for slot in slots.values()))
    weekly = [row for day in days for row in results[day]]
    return MovementResponse(
        world_id=world.id, cohort_id=query.cohort_id, day=query.day,
        cohorts=tuple(MovementCohort(
            id=item.id, name=item.name, department_id=item.department_id, student_count=item.student_count,
        ) for item in sorted(cohorts.values(), key=lambda item: item.id)),
        scheduled_sessions=len(scheduled), required_sessions=len(sessions),
        transitions=weekly if query.day is None else results[query.day],
        daily=tuple(MovementDay(day=day, summary=summarize(results[day], omitted[day])) for day in days),
        weekly=summarize(weekly, sum(omitted.values())),
    )
