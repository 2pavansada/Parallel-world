"""Optimize room fit without changing recovered coverage, starts or teachers."""

from collections import defaultdict
from time import monotonic

from intelligence.schedule import effective_capacities, occupied_slots
from shared.models import Assignment, CampusDataset, ScheduledAssignment, World


def balance_rooms(
    campus: CampusDataset, problem: World, incumbent: tuple[Assignment, ...],
    deadline: float, solver_seed: int,
) -> tuple[Assignment, ...]:
    from ortools.sat.python import cp_model

    capacities = effective_capacities(campus, problem.resource_effects)
    sessions = {s.id: s for s in campus.sessions}
    slots = {s.id: s for s in campus.time_slots}
    periods = {(s.day, s.period): s for s in campus.time_slots}
    original = {a.session_id: a.room_id for a in campus.baseline_assignments if isinstance(a, ScheduledAssignment)}
    model = cp_model.CpModel()
    bookings = defaultdict(list)
    choices = {}
    costs = []
    square_bound = 0
    for a in incumbent:
        if monotonic() >= deadline:
            return incumbent
        if not isinstance(a, ScheduledAssignment):
            continue
        session = sessions[a.session_id]
        footprint = occupied_slots(periods, slots[a.slot_id], session.duration_periods)
        options = {}
        squares = []
        for room in campus.rooms:
            if room.room_type != session.required_room_type:
                continue
            seats = [capacities[room.id, slot.id] for slot in footprint]
            if any(size is None or size < session.enrollment for size in seats):
                continue
            slack = [size - session.enrollment for size in seats]
            flag = model.new_bool_var("")
            model.add_hint(flag, int(room.id == a.room_id))
            options[room.id] = flag
            for slot in footprint:
                bookings[room.id, slot.id].append(flag)
            squares.append(sum(x * x for x in slack))
            changed = room.id != original.get(a.session_id, room.id)
            costs.append((flag, sum(slack), squares[-1], int(changed), room.id == a.room_id))
        model.add_exactly_one(options.values())
        square_bound += max(squares)
        choices[a.session_id] = options

    for flags in bookings.values():
        if len(flags) > 1:
            model.add_at_most_one(flags)

    # One unit at each level dominates every possible lower-priority difference.
    terms = []
    bound = 0
    for flag, unused, squared, changed, incumbent_flag in costs:
        weight = (unused * (square_bound + 1) + squared) * (len(choices) + 1) + changed
        terms.append(weight * flag)
        if incumbent_flag:
            bound += weight
    cost = sum(terms)
    model.add(cost <= bound)
    model.minimize(cost)
    remaining = deadline - monotonic()
    if remaining <= 0:
        return incumbent
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = remaining
    solver.parameters.num_search_workers = 1
    solver.parameters.random_seed = solver_seed
    status = solver.solve(model)
    if status == cp_model.UNKNOWN:
        return incumbent
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        raise ValueError("Room allocation model rejected a verified incumbent")
    selected = {sid: next(room for room, flag in options.items() if solver.boolean_value(flag))
                for sid, options in choices.items()}
    return tuple(a.model_copy(update={"room_id": selected[a.session_id]})
                 if isinstance(a, ScheduledAssignment) else a for a in incumbent)
