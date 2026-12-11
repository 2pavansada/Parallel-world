"""Bounded CP-SAT room reassignment for a verified recovery timetable."""

from collections import defaultdict
from math import inf
from time import monotonic

from intelligence.movement import calculate_movement, room_distances
from intelligence.schedule import occupied_slots
from shared.models import Assignment, CampusDataset, ResourceType, ScheduledAssignment, World

MAX_ROOM_CHOICES = 10
MILLIMETRES_PER_METRE = 1_000


def minimize_walking_rooms(
    campus: CampusDataset,
    problem: World,
    incumbent: tuple[Assignment, ...],
    deadline: float,
    solver_seed: int,
) -> tuple[tuple[Assignment, ...], float | None]:
    """Keep the recovered sessions, start slots and instructors fixed."""
    from ortools.sat.python import cp_model

    world = problem.model_copy(update={"assignments": incumbent})
    movement = calculate_movement(campus, world)
    original_total = movement.weekly.student_distance_m
    if not movement.transitions or original_total == 0 or monotonic() >= deadline:
        return incumbent, original_total

    distances = room_distances(campus)
    slots = {slot.id: slot for slot in campus.time_slots}
    by_period = {(slot.day, slot.period): slot for slot in campus.time_slots}
    sessions = {session.id: session for session in campus.sessions}
    baseline = {a.session_id: a.room_id for a in campus.baseline_assignments if isinstance(a, ScheduledAssignment)}
    assignments = {a.session_id: a for a in incumbent if isinstance(a, ScheduledAssignment)}
    effects = {(e.resource_id, e.slot_id): e for e in problem.resource_effects if e.resource_type == ResourceType.ROOM}
    neighbors = defaultdict(list)
    for transition in movement.transitions:
        neighbors[transition.origin_session_id].append(transition.destination_room_id)
        neighbors[transition.destination_session_id].append(transition.origin_room_id)

    model = cp_model.CpModel()
    options = {}
    occupancy = defaultdict(list)
    changes = []

    def permits(room_id, slot_id, enrollment):
        effect = effects.get((room_id, slot_id))
        return effect is None or (
            not effect.unavailable and (effect.capacity_limit is None or effect.capacity_limit >= enrollment)
        )

    for session_id, assignment in assignments.items():
        if monotonic() >= deadline:
            return incumbent, original_total
        session = sessions[session_id]
        footprint = occupied_slots(by_period, slots[assignment.slot_id], session.duration_periods)
        candidates = [
            room.id for room in campus.rooms
            if room.room_type == session.required_room_type and room.capacity >= session.enrollment
            and all(permits(room.id, slot.id, session.enrollment) for slot in footprint)
        ]
        preferred = tuple(dict.fromkeys((assignment.room_id, baseline.get(session_id))))
        nearby = sorted(
            (room_id for room_id in candidates if room_id not in preferred),
            key=lambda room_id: (
                sum(distances[room_id].get(neighbor, inf) for neighbor in neighbors[session_id]), room_id,
            ),
        )
        rooms = ([room_id for room_id in preferred if room_id in candidates] + nearby)[:MAX_ROOM_CHOICES]
        room_choice = model.new_int_var(0, len(rooms) - 1, "")
        flags = [model.new_bool_var("") for _ in rooms]
        model.add_map_domain(room_choice, flags)
        model.add_hint(room_choice, rooms.index(assignment.room_id))
        options[session_id] = room_choice, rooms
        for room_id, used in zip(rooms, flags):
            for slot in footprint:
                occupancy[room_id, slot.id].append(used)
            if session_id in baseline and room_id != baseline[session_id]:
                changes.append(used)
    for choices in occupancy.values():
        if len(choices) > 1:
            model.add_at_most_one(choices)

    walking_costs = []
    for transition in movement.transitions:
        if monotonic() >= deadline:
            return incumbent, original_total
        origin, from_rooms = options[transition.origin_session_id]
        destination, to_rooms = options[transition.destination_session_id]
        rows = [
            (i, j, round(distances[from_room][to_room] * MILLIMETRES_PER_METRE) * transition.cohort_size)
            for i, from_room in enumerate(from_rooms) for j, to_room in enumerate(to_rooms)
            if to_room in distances[from_room]
        ]
        if not rows:
            return incumbent, original_total
        cost = model.new_int_var(0, max(row[2] for row in rows), "")
        model.add_allowed_assignments([origin, destination, cost], rows)
        walking_costs.append(cost)

    # Each extra millimetre outweighs all possible baseline room changes.
    model.minimize(sum(walking_costs) * (len(assignments) + 1) + sum(changes))
    remaining = deadline - monotonic()
    if remaining <= 0:
        return incumbent, original_total
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = remaining
    solver.parameters.num_search_workers = 1
    solver.parameters.random_seed = solver_seed
    if solver.solve(model) not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return incumbent, original_total

    recovered = tuple(
        assignment.model_copy(update={
            "room_id": options[assignment.session_id][1][solver.value(options[assignment.session_id][0])],
        }) if isinstance(assignment, ScheduledAssignment) else assignment
        for assignment in incumbent
    )
    exact_total = calculate_movement(campus, world.model_copy(update={"assignments": recovered})).weekly.student_distance_m
    if exact_total is None or (original_total is not None and exact_total > original_total):
        return incumbent, original_total
    return recovered, exact_total
