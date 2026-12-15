"""Generate shared geometry, academic records and a fully scheduled baseline."""

from collections import defaultdict
from hashlib import sha256
from itertools import combinations
from math import dist
from time import monotonic
from uuid import uuid4

from intelligence.optimization import _solve
from shared.builder import BuilderConfig
from shared.models import (
    AcademicSession, Building, CampusDataset, CampusGenerationConfig, Cohort, Department, Faculty,
    FloorLayout, NavigationEdge, NavigationGraph, NavigationNode, Room, TimeSlot,
    ScheduledAssignment, Subject, UnscheduledAssignment, World,
)


def crosses(a, b, rect):
    """Test whether an outdoor segment enters the open interior of a footprint."""
    enter, leave = 0.0, 1.0
    for start, end, low, width in zip(a, b, (rect.x, rect.y), (rect.width, rect.depth)):
        if start == end:
            if not low < start < low + width:
                return False
            continue
        t1, t2 = sorted(((low - start) / (end - start), (low + width - start) / (end - start)))
        enter, leave = max(enter, t1), min(leave, t2)
    return enter < leave


def preview(config: BuilderConfig):
    buildings, floors, rooms, nodes, edges, outdoor = [], [], [], {}, [], {}
    outdoor_positions = {}

    def node(key, x, y, z, kind, building=None, floor=None):
        nodes[key] = NavigationNode(id=key, x=x, y=y, elevation=z, node_type=kind,
                                    building_id=building, floor_number=floor)
        return key

    def exterior(key, x, y):
        if (x, y) not in outdoor_positions:
            outdoor_positions[x, y] = node(key, x, y, 0, "outdoor")
        actual = outdoor_positions[x, y]
        outdoor[actual] = (x, y)
        return actual

    def link(a, b):
        left, right = nodes[a], nodes[b]
        edges.append(NavigationEdge(source=a, target=b, distance_m=dist(
            (left.x, left.y, left.elevation), (right.x, right.y, right.elevation),
        )))

    for spec in config.buildings:
        key = f"building-{spec.code.lower()}"
        x, y = spec.x, spec.y
        buildings.append(Building(id=key, code=spec.code, name=spec.name, color=spec.color,
                                  department_id=spec.department, origin={"x": x, "y": y},
                                  width=spec.width, depth=spec.depth, floors=spec.floors,
                                  floor_height=spec.floor_height))
        center = spec.depth / 2
        entrance = node(f"{key}-entry", x, y + center, 0, "entrance", key, 1)
        link(entrance, exterior(f"{key}-approach", x - 0.25, y + center))
        for i, (cx, cy) in enumerate(((x, y), (x, y + spec.depth), (x + spec.width, y),
                                     (x + spec.width, y + spec.depth))):
            exterior(f"{key}-corner-{i}", cx, cy)
        previous = entrance
        for floor in range(1, spec.floors + 1):
            corridor_width = spec.corridor_for(floor)
            edge = (spec.depth - corridor_width) / 2
            z = (floor - 1) * spec.floor_height
            floors.append(FloorLayout(building_id=key, floor_number=floor,
                                      corridor={"x": 0, "y": edge, "width": spec.width, "depth": corridor_width}))
            stair = node(f"{key}-stair-{floor}", x + .5, y + center, z, "stair", key, floor)
            link(previous, stair)
            previous = stair
            corridor = {x + .5: stair}
            for spec_room in (r for r in spec.rooms if r.floor == floor):
                code = spec_room.code
                room_id = f"room-{code.lower()}"
                cx = x + spec_room.x + spec_room.width / 2
                north = spec_room.side == "north"
                door_y = edge if north else edge + corridor_width
                door = node(f"{room_id}-door", cx, y + door_y, z, "room_door", key, floor)
                if cx not in corridor:
                    corridor[cx] = node(f"{room_id}-hall", cx, y + center, z, "corridor", key, floor)
                link(door, corridor[cx])
                rooms.append(Room(id=room_id, name=spec_room.name, room_code=code, building_id=key,
                                  floor_number=floor, room_type=spec_room.kind, capacity=spec_room.capacity,
                                  rect={"x": spec_room.x, "y": door_y - spec_room.depth if north else door_y,
                                        "width": spec_room.width, "depth": spec_room.depth}, door_node_id=door))
            ordered = [corridor[cx] for cx in sorted(corridor)]
            for a, b in zip(ordered, ordered[1:]):
                link(a, b)
    for a, b in combinations(outdoor, 2):
        if not any(crosses(outdoor[a], outdoor[b], rect) for rect in config.buildings):
            link(a, b)
    return dict(departments=[Department(id=d.code, code=d.code, name=d.name) for d in config.departments],
                buildings=buildings, floors=floors, rooms=rooms,
                navigation_graph=NavigationGraph(nodes=list(nodes.values()), edges=edges))


def build_dataset(config: BuilderConfig, campus_id: str) -> CampusDataset:
    """Build campus resources and session requirements before assigning the timetable."""
    profile = CampusGenerationConfig()
    slots = [TimeSlot(id=f"{day}-{period}", day=day, period=period, start_time=start, end_time=end)
             for day in profile.academic_days
             for period, (start, end) in enumerate(profile.period_times, 1)]
    cohorts = {c.code: Cohort(id=c.code, name=c.code, academic_year=c.year, department_id=c.department,
                             home_building_id=f"building-{c.home.lower()}", student_count=c.size)
               for c in config.cohorts}
    subjects, sessions = [], []
    qualifications = defaultdict(set)

    def staff_id(department, index):
        return f"faculty-{department}-{index:03}"

    for req in config.requirements:
        cohort = cohorts[req.cohort]
        subjects.append(Subject(code=req.code, name=req.subject, department_id=cohort.department_id))
        for index in req.qualified_staff:
            qualifications[staff_id(cohort.department_id, index)].add(req.code)
        for number in range(1, req.count + 1):
            sessions.append(AcademicSession(
                id=f"session-{req.code}-{number:03}", campus_id=campus_id, cohort_id=cohort.id,
                faculty_id=staff_id(cohort.department_id, req.qualified_staff[0]), subject_code=req.code,
                subject_name=req.subject, required_room_type=req.kind, enrollment=cohort.student_count,
                duration_periods=req.duration,
            ))
    faculty = [Faculty(id=staff_id(d.code, i), name=f"{d.code} Faculty {i:03}", department_id=d.code,
                       qualifications=sorted(qualifications[staff_id(d.code, i)]),
                       available_slot_ids=[s.id for s in slots], max_daily_periods=5)
               for d in config.departments for i in range(1, d.faculty + 1)]
    geometry = preview(config)
    for session in sessions:
        if not any(room.room_type == session.required_room_type and room.capacity >= session.enrollment
                   for room in geometry["rooms"]):
            raise ValueError(f"{session.subject_name} needs a {session.required_room_type} room for {session.enrollment} students.")
    return CampusDataset(
        campus=dict(id=campus_id, name=config.name, seed=2026, generator_version="5D",
                    dataset_kind="custom", checksum=sha256(config.model_dump_json().encode()).hexdigest()),
        cohorts=list(cohorts.values()), subjects=subjects, faculty=faculty,
        sessions=sessions, time_slots=slots, **geometry,
        baseline_assignments=[UnscheduledAssignment(session_id=s.id, status="unscheduled") for s in sessions],
    )


def generate(config: BuilderConfig) -> CampusDataset:
    campus = build_dataset(config, f"campus-{uuid4().hex}")
    # The recovery model only reads effects and affected IDs from its search context.
    context = World.model_construct(resource_effects=(), affected_session_ids=())
    result = _solve(campus, context, monotonic() + 12, restricted=False, hint=())
    if not result.assignments or not all(isinstance(a, ScheduledAssignment) for a in result.assignments):
        raise ValueError(f"No complete timetable found ({result.status}). Review staffing, rooms and session requirements.")
    return CampusDataset.model_validate({**campus.model_dump(), "baseline_assignments": result.assignments})

