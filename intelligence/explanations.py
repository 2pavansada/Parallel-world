"""Explain stored decisions using timetable and resource evidence."""

from collections import defaultdict

from intelligence.movement import calculate_movement
from intelligence.schedule import occupied_slots, resource_metrics
from shared.explanations import (
    ConstraintEvidence, DecisionExplanation, DecisionMeasure, ExplainedBooking, ExplainedEvent,
    ExplainedRoute, RoomAlternative, SessionDecision,
)
from shared.models import ConflictCategory, ResourceType, ScheduledAssignment

OBJECTIVES = {
    "minimize_disruption": "Recover sessions and preserve unaffected bookings, then prioritize original starts and minimize resource changes.",
    "minimize_walking": "Recover sessions first, then consider room changes for shorter cohort-weighted graph routes at the recovered starts.",
    "balance_utilization": "Recover sessions first, then consider room fit and unused seat-periods at the recovered starts.",
}
UNKNOWN_SELECTION = (
    "Multiple feasible alternatives were available. The optimizer selected this assignment as part of the overall "
    "optimization solution. A unique classroom-specific selection reason cannot be established from the available solver data."
)


class DecisionContext:
    def __init__(self, campus, problem, reference):
        self.rooms = {room.id: room for room in campus.rooms}
        self.buildings = {building.id: building.name for building in campus.buildings}
        self.faculty = {person.id: person for person in campus.faculty}
        self.slots = {slot.id: slot for slot in campus.time_slots}
        self.periods = {(slot.day, slot.period): slot for slot in campus.time_slots}
        self.effects = {(e.resource_type, e.resource_id, e.slot_id): e for e in problem.resource_effects}
        self.booked = defaultdict(set)
        self.workload = defaultdict(dict)
        sessions = {session.id: session for session in campus.sessions}
        for a in reference.assignments:
            if isinstance(a, ScheduledAssignment):
                session = sessions[a.session_id]
                start = self.slots[a.slot_id]
                footprint = occupied_slots(self.periods, start, session.duration_periods)
                self.workload[a.faculty_id, start.day][a.session_id] = len(footprint)
                for slot in footprint:
                    for kind, resource in (("room", a.room_id), ("faculty", a.faculty_id), ("cohort", session.cohort_id)):
                        self.booked[kind, resource, slot.id].add(a.session_id)

    def booking(self, assignment, session):
        if not isinstance(assignment, ScheduledAssignment):
            return None
        room = self.rooms[assignment.room_id]
        slot = self.slots[assignment.slot_id]
        return ExplainedBooking(
            room=room.room_code, building=self.buildings[room.building_id], floor=room.floor_number,
            day=slot.day, periods=tuple(s.period for s in occupied_slots(self.periods, slot, session.duration_periods)),
            faculty=self.faculty[assignment.faculty_id].name,
        )

    def evaluate(self, session, anchor, room):
        start = self.slots[anchor.slot_id]
        staff = self.faculty[anchor.faculty_id]
        footprint = occupied_slots(self.periods, start, session.duration_periods)
        slots = tuple(slot.id for slot in footprint)
        room_effects = [self.effects[ResourceType.ROOM, room.id, slot] for slot in slots
                        if (ResourceType.ROOM, room.id, slot) in self.effects]
        faculty_effects = [self.effects[ResourceType.FACULTY, staff.id, slot] for slot in slots
                           if (ResourceType.FACULTY, staff.id, slot) in self.effects]
        limits = [e for e in room_effects if e.capacity_limit is not None]
        capacity = min([room.capacity, *(e.capacity_limit for e in limits)])
        capacity_events = sorted({eid for effect in limits for eid in effect.event_ids})

        def blocked(kind, resource):
            return [slot for slot in slots if self.booked[kind, resource, slot] - {session.id}]

        def availability(effects, resource):
            closures = [f"{e.slot_id} ({', '.join(e.event_ids)})" for e in effects if e.unavailable]
            return (not closures, f"{resource} closed or unavailable at {', '.join(closures)}." if closures
                    else f"{resource} has no closure in the evaluated periods.")

        def occupancy(kind, resource):
            overlaps = blocked(kind.lower(), resource)
            return (not overlaps, f"{kind} already booked at {', '.join(overlaps)}." if overlaps
                    else f"{kind} has no overlapping booking.")

        unavailable = set(slots) - set(staff.available_slot_ids)
        load = sum(length for sid, length in self.workload[staff.id, start.day].items() if sid != session.id) + len(slots)
        checks = [
            ("Period continuity", bool(slots), f"Requires {session.duration_periods} consecutive period(s) within a day, without crossing a break."),
            ("Room disruption restrictions", *availability(room_effects, "Room")),
            ("Room type", room.room_type == session.required_room_type,
             f"{room.room_type.value.title()} room. The session requires {session.required_room_type.value}."),
            ("Seating capacity", capacity >= session.enrollment,
             f"{capacity} effective seats for {session.enrollment} students." +
             (f" Capacity limit from {', '.join(capacity_events)}."
              if capacity < room.capacity else "")),
            ("Faculty disruption restrictions", *availability(faculty_effects, "Faculty")),
            ("Faculty availability", not unavailable,
             f"Faculty availability excludes {', '.join(sorted(unavailable))}." if unavailable else "Faculty is available for these periods."),
            ("Faculty qualification", session.subject_code in staff.qualifications,
             f"{staff.name} {'is' if session.subject_code in staff.qualifications else 'is not'} qualified for {session.subject_name}."),
            ("Faculty workload", load <= staff.max_daily_periods, f"{load} of {staff.max_daily_periods} allowed teaching periods that day."),
            ("Classroom occupancy", *occupancy("Room", room.id)),
            ("Faculty occupancy", *occupancy("Faculty", staff.id)),
            ("Cohort occupancy", *occupancy("Cohort", session.cohort_id)),
        ]
        return tuple(ConstraintEvidence(constraint=name, satisfied=passed, detail=detail) for name, passed, detail in checks)

    def weekly_blockers(self, session):
        """Identify independent resource shortfalls across all starts, ignoring bookings."""
        footprints = [tuple(slot.id for slot in occupied_slots(self.periods, start, session.duration_periods))
                      for start in self.slots.values()]
        footprints = [slots for slots in footprints if slots]
        if not footprints:
            return ["No start slot can accommodate the required consecutive periods."]

        def permits(kind, resource, slot):
            effect = self.effects.get((kind, resource, slot))
            return effect is None or (not effect.unavailable and
                                      (effect.capacity_limit is None or effect.capacity_limit >= session.enrollment))

        rooms = [room for room in self.rooms.values() if room.room_type == session.required_room_type
                 and room.capacity >= session.enrollment]
        staff = [person for person in self.faculty.values() if session.subject_code in person.qualifications]
        reasons = []
        if not rooms:
            reasons.append("The campus has no room of the required type with enough seats.")
        elif not any(all(permits(ResourceType.ROOM, room.id, slot) for slot in slots)
                     for room in rooms for slots in footprints):
            reasons.append("Closures or capacity limits rule out all suitable classrooms for every possible start.")
        if not staff:
            reasons.append("No faculty member is qualified for this subject.")
        elif not any(person.max_daily_periods >= session.duration_periods and all(
            slot in person.available_slot_ids and permits(ResourceType.FACULTY, person.id, slot) for slot in slots
        ) for person in staff for slots in footprints):
            reasons.append("No qualified faculty member is available for a full session at any possible start.")
        return reasons


def explain(campus, current, scenario, problem, solution):
    optimized = solution.optimized_world
    context = DecisionContext(campus, problem, optimized or problem)
    original = {a.session_id: a for a in current.assignments}
    final = {a.session_id: a for a in optimized.assignments} if optimized else {}
    affected = set(problem.affected_session_ids)
    cohorts = {c.id: c for c in campus.cohorts}
    departments = {d.id: d.name for d in campus.departments}
    events = {event.id: event for event in scenario.events}
    triggers = defaultdict(list)
    for finding in problem.conflicts:
        if finding.category == ConflictCategory.DISRUPTION_IMPACT:
            for sid in finding.session_ids:
                triggers[sid].append(finding)

    routes = defaultdict(list)
    walking = []
    for label, world in (("Current", current), ("Optimized", optimized)):
        movement = calculate_movement(campus, world) if world else None
        walking.append(movement.weekly.student_distance_m if movement else None)
        for trip in movement.transitions if movement else ():
            route = ExplainedRoute(
                world=label, origin=context.rooms[trip.origin_room_id].room_code,
                destination=context.rooms[trip.destination_room_id].room_code, origin_slot=trip.origin_slot_id,
                destination_slot=trip.destination_slot_id, distance_m=trip.distance_m, status=trip.status,
            )
            routes[trip.origin_session_id].append(route)
            routes[trip.destination_session_id].append(route)

    decisions = []
    changed = {sid for sid, assignment in final.items() if assignment != original.get(sid)}
    unresolved = set((optimized or problem).unresolved_session_ids)
    included = affected | changed | unresolved
    rooms = sorted(campus.rooms, key=lambda item: item.room_code)
    for session in campus.sessions:
        sid = session.id
        if sid not in included:
            continue
        prior, chosen = original.get(sid), final.get(sid)
        before, after = context.booking(prior, session), context.booking(chosen, session)
        anchor = chosen if after else prior
        if after:
            status = "recovered" if sid in affected else "changed" if sid in changed else "retained"
            summary = f"{session.subject_name} is scheduled in {after.room} on {after.day.title()} (period {after.periods[0]})."
        else:
            status, summary = "unresolved", f"{session.subject_name} has no recovered assignment in this run."
        alternatives, constraints, reasons = [], (), []
        if before and after:
            for name, same in (("classroom", prior.room_id == chosen.room_id), ("start slot", prior.slot_id == chosen.slot_id),
                               ("faculty member", prior.faculty_id == chosen.faculty_id)):
                reasons.append(f"Original {name} {'preserved' if same else 'changed'}.")
        if isinstance(anchor, ScheduledAssignment):
            for room in rooms:
                checks = context.evaluate(session, anchor, room)
                blockers = tuple(check for check in checks if not check.satisfied)
                selected = after is not None and room.id == chosen.room_id
                if selected:
                    constraints = checks
                local_status = ("selected" if selected else "unavailable" if any(
                    b.constraint == "Room disruption restrictions" for b in blockers
                ) else "ineligible" if blockers else "feasible")
                alternatives.append(RoomAlternative(
                    room=room.room_code, building=context.buildings[room.building_id], floor=room.floor_number,
                    seats=room.capacity, room_type=room.room_type, status=local_status, blockers=blockers,
                ))
            if after and any(a.status == "feasible" for a in alternatives):
                reasons.append(UNKNOWN_SELECTION)
            if not after:
                reasons.append("The original period and faculty have a locally feasible room." if any(
                    a.status == "feasible" for a in alternatives
                ) else "Every room has a blocker at the original period with the original faculty. See the room checks below.")
        if not after:
            blockers = context.weekly_blockers(session)
            reasons.extend(blockers or [
                "The saved evidence does not establish why this individual session stayed unresolved across all possible times and faculty."
            ])
        cohort = cohorts[session.cohort_id]
        decisions.append(SessionDecision(
            session_id=sid, subject=session.subject_name, department=departments[cohort.department_id],
            cohort=cohort.name, students=session.enrollment, original=before, optimized=after, status=status,
            triggers=triggers[sid], summary=summary, reasons=reasons, constraints=constraints,
            alternative_basis=after or before, alternatives=alternatives, routes=routes[sid],
        ))

    complete_coverage = all(a.status == "scheduled" for a in current.assignments) and optimized is not None and all(
        a.status == "scheduled" for a in optimized.assignments
    ) and set(final) == set(original)

    def measure(label, baseline, result, *, percent=False):
        delta = result - baseline if complete_coverage and baseline is not None and result is not None else None
        return DecisionMeasure(label=label, current=baseline, optimized=result, change=delta,
                               change_percent=100 * delta / baseline if percent and delta is not None and baseline else None)

    old_resources = resource_metrics(campus, current.assignments, current.resource_effects)
    new_resources = resource_metrics(campus, optimized.assignments, optimized.resource_effects) if optimized else None
    measures = [
        measure("Estimated walking (student-metres)", *walking, percent=True),
        measure("Seat utilization (%)", old_resources.seat_utilization_percent,
                new_resources.seat_utilization_percent if new_resources else None),
        measure("Unused seat-periods", old_resources.unused_seat_periods, new_resources.unused_seat_periods if new_resources else None),
    ]
    for title, field in (("Scheduled sessions", "scheduled_sessions"), ("Room changes", "room_changes"),
                         ("Start-slot changes", "slot_changes"), ("Faculty changes", "faculty_changes")):
        measures.append(DecisionMeasure(label=title, current=getattr(current.metrics, field),
                                        optimized=getattr(optimized.metrics, field) if optimized else None))
    recovered = sum(d.status == "recovered" for d in decisions)
    preserved = sum(original[sid] == final.get(sid) for sid in original.keys() - affected)
    summary = f"{recovered} of {len(affected)} affected sessions recovered. {len(unresolved)} sessions unresolved."
    if optimized:
        summary += f" {preserved} of {len(original.keys() - affected)} unaffected assignments preserved."
    else:
        summary += " The run produced no usable optimized timetable."
    limitations = [
        "Room checks hold all other bookings fixed and test one room swap at the shown time and faculty. They are local checks, not a new global solve.",
        "The saved solver result does not contain a classroom-by-classroom decision trace.",
        "Changes in walking and seat metrics require equivalent complete schedules. Walking also requires complete graph routes. Relative walking change requires a nonzero baseline.",
    ]
    if solution.solver_status == "infeasible":
        limitations.append("The solver reported infeasibility for the modeled recovery. This is a result for the whole run.")
    elif "unknown" in (solution.solver_status, solution.original_solver_status):
        limitations.append("Search ended without a conclusive solver status, which can occur when the time budget expires. Infeasibility was not established.")
    elif solution.solver_status != "optimal":
        limitations.append("The saved solver status does not certify global optimality.")
    if not solution.verification:
        limitations.append("No independent verification result is available for this run.")
    names = {**context.buildings, **{r.id: r.room_code for r in campus.rooms}, **{f.id: f.name for f in campus.faculty}}
    return DecisionExplanation(
        campus_id=campus.campus.id, campus_name=campus.campus.name, scenario_id=scenario.id,
        scenario=scenario.original_statement or scenario.name, solution_id=solution.solution_id, strategy=solution.strategy,
        solver_status=solution.solver_status, original_solver_status=solution.original_solver_status,
        recovery_status=solution.recovery_status, runtime_seconds=solution.runtime_seconds,
        verification=solution.verification, summary=summary, objective=OBJECTIVES[solution.strategy], limitations=limitations,
        events=[ExplainedEvent(id=e.id, kind=e.type, target=names.get(e.target_id, e.target_id), days=e.days,
                               periods=e.periods, floor=getattr(e, "floor_number", None),
                               seat_limit=getattr(e, "new_capacity", None)) for e in events.values()],
        measures=measures, decisions=decisions,
    )
