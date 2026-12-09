"""Apply confirmed disruption windows to a new immutable snapshot."""

from collections import defaultdict
from datetime import UTC, datetime
from uuid import uuid4

from shared.models import (
    BuildingClosure, CampusDataset, CapacityReduction, ConflictCategory, DisruptionEvent,
    FacultyAbsence, FloorClosure, ResourceEffect, ResourceType, Scenario, UnscheduledAssignment,
    World, WorldType,
)
from intelligence.schedule import compute_metrics, detect_conflicts


def resource_effects(campus: CampusDataset, events: tuple[DisruptionEvent, ...]) -> tuple[ResourceEffect, ...]:
    expanded = defaultdict(list)
    for event in events:
        if isinstance(event, FacultyAbsence):
            kind, targets = ResourceType.FACULTY, (event.target_id,)
        elif isinstance(event, (BuildingClosure, FloorClosure)):
            kind = ResourceType.ROOM
            targets = tuple(
                room.id for room in campus.rooms if room.building_id == event.target_id
                and (not isinstance(event, FloorClosure) or room.floor_number == event.floor_number)
            )
        else:
            kind, targets = ResourceType.ROOM, (event.target_id,)
        for target in targets:
            for day in event.days:
                for period in event.periods:
                    expanded[kind, target, f"{day}-{period}"].append(event)
    results = []
    for (kind, target, slot), contributors in sorted(expanded.items()):
        unavailable = any(not isinstance(event, CapacityReduction) for event in contributors)
        results.append(ResourceEffect(
            resource_type=kind, resource_id=target, slot_id=slot, unavailable=unavailable,
            capacity_limit=None if unavailable else min(event.new_capacity for event in contributors),
            event_ids=tuple(sorted(event.id for event in contributors)),
        ))
    return tuple(results)


def simulate(campus: CampusDataset, current: World, scenario: Scenario) -> World:
    scenario.validate_against_campus(campus)
    current.validate_against_campus(campus)
    if current.world_type != WorldType.CURRENT:
        raise ValueError("Simulation requires the Current World")
    effects = resource_effects(campus, scenario.events)
    historical = tuple(
        finding.model_copy(update={
            "category": ConflictCategory.DISRUPTION_IMPACT, "id": f"impact-{finding.id}",
        })
        for finding in detect_conflicts(campus, current.assignments, effects) if finding.event_ids
    )
    affected = {session_id for finding in historical for session_id in finding.session_ids}
    assignments = tuple(
        UnscheduledAssignment(session_id=assignment.session_id, status="unscheduled")
        if assignment.session_id in affected else assignment
        for assignment in current.assignments
    )
    unresolved = tuple(sorted(a.session_id for a in assignments if isinstance(a, UnscheduledAssignment)))
    conflicts = historical + detect_conflicts(campus, assignments, effects)
    return World(
        id=f"world-{uuid4().hex}", campus_id=campus.campus.id, scenario_id=scenario.id,
        parent_world_id=current.id, world_type=WorldType.PROBLEM, dataset_kind=current.dataset_kind,
        events=scenario.events, resource_effects=effects, assignments=assignments,
        affected_session_ids=tuple(sorted(affected)), unresolved_session_ids=unresolved,
        conflicts=conflicts, metrics=compute_metrics(campus, assignments, conflicts, effects, len(affected)),
        created_at=datetime.now(UTC),
    )
