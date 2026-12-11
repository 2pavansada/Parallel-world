"""Occupancy, conflict detection and metrics shared by campus and simulation."""

from collections import defaultdict
from collections.abc import Iterable, Mapping
from itertools import count

from shared.models import (
    Assignment, CampusDataset, Conflict, ConflictCategory, ConflictType, ResourceEffect,
    ResourceMetrics, ResourceType, RoomUsage, ScheduledAssignment, TimeSlot, Weekday, WorldMetrics,
)

SlotIndex = Mapping[tuple[Weekday, int], TimeSlot]


def occupied_slots(by_period: SlotIndex, start: TimeSlot, duration: int) -> tuple[TimeSlot, ...]:
    result = [start]
    for period in range(start.period + 1, start.period + duration):
        following = by_period.get((start.day, period))
        if following is None or result[-1].end_time != following.start_time:
            return ()
        result.append(following)
    return tuple(result)


def detect_conflicts(
    campus: CampusDataset, assignments: Iterable[Assignment], effects: Iterable[ResourceEffect] = (),
) -> tuple[Conflict, ...]:
    sessions = {item.id: item for item in campus.sessions}
    rooms = {item.id: item for item in campus.rooms}
    faculty = {item.id: item for item in campus.faculty}
    slots = {item.id: item for item in campus.time_slots}
    by_period = {(item.day, item.period): item for item in campus.time_slots}
    restrictions = {(e.resource_type, e.resource_id, e.slot_id): e for e in effects}
    bookings = defaultdict(set)
    teaching_load = defaultdict(list)
    results = []
    seen = set()
    sequence = count(1)

    def add(kind, message, session_ids, entity_ids=(), slot_ids=(), event_ids=()):
        unscheduled = kind == ConflictType.UNSCHEDULED
        results.append(Conflict(
            id=f"conflict-{next(sequence)}", type=kind,
            category=ConflictCategory.UNSCHEDULED if unscheduled else ConflictCategory.HARD_VIOLATION,
            severity="medium" if unscheduled else "high", message=message,
            session_ids=tuple(sorted(set(session_ids))), entity_ids=tuple(dict.fromkeys(entity_ids)),
            slot_ids=tuple(sorted(set(slot_ids))), event_ids=tuple(sorted(set(event_ids))),
        ))

    for assignment in sorted(assignments, key=lambda item: item.session_id):
        session = sessions.get(assignment.session_id)
        ids = (assignment.session_id,)
        if assignment.session_id in seen:
            add(ConflictType.DUPLICATE_ASSIGNMENT, "Session has multiple assignment rows.", ids)
            continue
        seen.add(assignment.session_id)
        if session is None:
            add(ConflictType.INVALID_REFERENCE, "Assignment references an unknown session.", ids)
            continue
        if not isinstance(assignment, ScheduledAssignment):
            add(ConflictType.UNSCHEDULED, "Session has no resource reservation.", ids)
            continue
        room = rooms.get(assignment.room_id)
        teacher = faculty.get(assignment.faculty_id)
        start = slots.get(assignment.slot_id)
        if room is None or teacher is None or start is None:
            add(ConflictType.INVALID_REFERENCE, "Assignment references an unknown resource or slot.", ids,
                (assignment.room_id, assignment.faculty_id), (assignment.slot_id,))
            continue
        occupied = occupied_slots(by_period, start, session.duration_periods)
        if not occupied:
            add(ConflictType.INVALID_OCCUPANCY, "Session crosses a break or the end of the day.", ids,
                (room.id,), (start.id,))
            continue
        occupied_ids = tuple(slot.id for slot in occupied)
        if room.room_type != session.required_room_type:
            add(ConflictType.ROOM_TYPE_MISMATCH, "Room type does not match the session.", ids, (room.id,), occupied_ids)
        if room.capacity < session.enrollment:
            add(ConflictType.CAPACITY_VIOLATION, "Enrollment exceeds room capacity.", ids, (room.id,), occupied_ids)
        if session.subject_code not in teacher.qualifications:
            add(ConflictType.FACULTY_UNQUALIFIED, "Faculty member is not qualified for this subject.", ids,
                (teacher.id,), occupied_ids)
        unavailable = set(occupied_ids) - set(teacher.available_slot_ids)
        if unavailable:
            add(ConflictType.RESOURCE_UNAVAILABLE, "Faculty member is outside their teaching availability.",
                ids, (teacher.id,), unavailable)
        for slot in occupied:
            for kind, resource in (
                (ConflictType.ROOM_DOUBLE_BOOKING, room.id),
                (ConflictType.FACULTY_DOUBLE_BOOKING, teacher.id),
                (ConflictType.COHORT_DOUBLE_BOOKING, session.cohort_id),
            ):
                bookings[kind, resource, slot.id].add(session.id)
            teaching_load[teacher.id, slot.day].append((session.id, slot.id))
            for kind, resource in ((ResourceType.ROOM, room.id), (ResourceType.FACULTY, teacher.id)):
                effect = restrictions.get((kind, resource, slot.id))
                if effect is None:
                    continue
                if effect.unavailable:
                    add(ConflictType.RESOURCE_UNAVAILABLE, "Disruption makes the assigned resource unavailable.",
                        ids, (resource,), (slot.id,), effect.event_ids)
                elif effect.capacity_limit is not None and effect.capacity_limit < session.enrollment:
                    add(ConflictType.CAPACITY_VIOLATION, "Disrupted room capacity is below enrollment.",
                        ids, (resource,), (slot.id,), effect.event_ids)

    for session_id in sorted(sessions.keys() - seen):
        add(ConflictType.MISSING_ASSIGNMENT, "Session is missing its assignment row.", (session_id,))
    for (kind, resource, slot_id), session_ids in sorted(bookings.items()):
        if len(session_ids) > 1:
            add(kind, "Resource is booked for overlapping sessions.", session_ids, (resource,), (slot_id,))
    for (faculty_id, _), load in sorted(teaching_load.items()):
        if len(load) > faculty[faculty_id].max_daily_periods:
            add(ConflictType.FACULTY_DAILY_LOAD, "Faculty daily teaching-period limit exceeded.",
                (session for session, _ in load), (faculty_id,), (slot for _, slot in load))
    return tuple(results)


def effective_capacities(campus, effects):
    capacities = {(room.id, slot.id): room.capacity for room in campus.rooms for slot in campus.time_slots}
    for effect in effects:
        if effect.resource_type == ResourceType.ROOM:
            key = effect.resource_id, effect.slot_id
            capacities[key] = None if effect.unavailable else min(capacities[key], effect.capacity_limit)
    return capacities


def resource_metrics(campus: CampusDataset, assignments: Iterable[Assignment],
                     effects: Iterable[ResourceEffect] = ()) -> ResourceMetrics:
    capacities = effective_capacities(campus, effects)
    sessions = {s.id: s for s in campus.sessions}
    slots = {s.id: s for s in campus.time_slots}
    periods = {(s.day, s.period): s for s in campus.time_slots}
    used = defaultdict(dict)
    for a in assignments:
        if isinstance(a, ScheduledAssignment):
            session = sessions[a.session_id]
            for slot in occupied_slots(periods, slots[a.slot_id], session.duration_periods):
                used[a.room_id][slot.id] = session.enrollment
    rows = {}
    for room in campus.rooms:
        bookings = used[room.id]
        rows[room.id] = RoomUsage(
            occupied_room_periods=sum(capacities[room.id, slot] is not None for slot in bookings),
            available_room_periods=sum(capacities[room.id, slot.id] is not None for slot in campus.time_slots),
            student_periods=sum(bookings.values()),
            occupied_seat_periods=sum(capacities[room.id, slot] or 0 for slot in bookings),
        )
    totals = {key: sum(getattr(row, key) for row in rows.values()) for key in RoomUsage.model_fields}
    seats, students = totals["occupied_seat_periods"], totals["student_periods"]
    return ResourceMetrics(**totals, rooms=rows, unused_seat_periods=seats - students,
                           seat_utilization_percent=100 * students / seats if seats else None)


def compute_metrics(
    campus: CampusDataset, assignments: Iterable[Assignment], conflicts: Iterable[Conflict],
    effects: Iterable[ResourceEffect] = (), affected_count: int = 0,
) -> WorldMetrics:
    baseline = {
        assignment.session_id: assignment
        for assignment in campus.baseline_assignments if isinstance(assignment, ScheduledAssignment)
    }
    assignments = tuple(assignments)
    resources = resource_metrics(campus, assignments, effects)
    active = tuple(item for item in conflicts if item.category != ConflictCategory.DISRUPTION_IMPACT)
    scheduled = room_changes = slot_changes = faculty_changes = 0
    for assignment in assignments:
        if not isinstance(assignment, ScheduledAssignment):
            continue
        scheduled += 1
        original = baseline.get(assignment.session_id)
        if original is not None:
            room_changes += original.room_id != assignment.room_id
            slot_changes += original.slot_id != assignment.slot_id
            faculty_changes += original.faculty_id != assignment.faculty_id
    return WorldMetrics(
        total_sessions=len(assignments), scheduled_sessions=scheduled,
        unscheduled_sessions=len(assignments) - scheduled, affected_sessions=affected_count,
        conflict_count=len(active),
        hard_violations=sum(item.category == ConflictCategory.HARD_VIOLATION for item in active),
        room_changes=room_changes, slot_changes=slot_changes, faculty_changes=faculty_changes,
        resources=resources,
        room_utilization_percent=(100 * resources.occupied_room_periods / resources.available_room_periods
                                  if resources.available_room_periods else None),
        estimated_walking_distance_m=None,
    )
