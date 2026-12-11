"""Canonical campus and simulation data contracts."""

from collections import Counter
from enum import StrEnum
from typing import Annotated, Iterable, Literal, Self

from pydantic import (
    AwareDatetime, BaseModel, ConfigDict, Field, PositiveFloat,
    StringConstraints, model_validator,
)


class ContractModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)


Identifier = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]*$")]
Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Count = Annotated[int, Field(strict=True, ge=0)]
PositiveInt = Annotated[int, Field(strict=True, gt=0)]
Period = Annotated[int, Field(strict=True, ge=1, le=6)]
Year = Annotated[int, Field(strict=True, ge=1, le=4)]
Checksum = Annotated[str, StringConstraints(pattern=r"^[a-f0-9]{64}$")]
LocalTime = Annotated[str, StringConstraints(pattern=r"^(?:[01][0-9]|2[0-3]):[0-5][0-9]$")]


class Weekday(StrEnum):
    MONDAY = "monday"
    TUESDAY = "tuesday"
    WEDNESDAY = "wednesday"
    THURSDAY = "thursday"
    FRIDAY = "friday"


class RoomType(StrEnum):
    LECTURE = "lecture"
    LAB = "lab"
    SEMINAR = "seminar"


class NodeType(StrEnum):
    ENTRANCE = "entrance"
    ROOM_DOOR = "room_door"
    CORRIDOR = "corridor"
    STAIR = "stair"
    OUTDOOR = "outdoor"


class WorldType(StrEnum):
    CURRENT = "current"
    PROBLEM = "problem"
    OPTIMIZED = "optimized"


class ScenarioStatus(StrEnum):
    DRAFT = "draft"
    CONFIRMED = "confirmed"
    SIMULATED = "simulated"


class ParseStatus(StrEnum):
    PARSED = "parsed"
    CLARIFICATION_REQUIRED = "clarification_required"
    UNSUPPORTED = "unsupported"


class AssignmentStatus(StrEnum):
    SCHEDULED = "scheduled"
    UNSCHEDULED = "unscheduled"


class DisruptionType(StrEnum):
    ROOM_CLOSURE = "room_closure"
    FLOOR_CLOSURE = "floor_closure"
    BUILDING_CLOSURE = "building_closure"
    FACULTY_ABSENCE = "faculty_absence"
    CAPACITY_REDUCTION = "capacity_reduction"


class ConflictCategory(StrEnum):
    DISRUPTION_IMPACT = "disruption_impact"
    HARD_VIOLATION = "hard_violation"
    UNSCHEDULED = "unscheduled"


class ConflictSeverity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ConflictType(StrEnum):
    ROOM_DOUBLE_BOOKING = "room_double_booking"
    FACULTY_DOUBLE_BOOKING = "faculty_double_booking"
    COHORT_DOUBLE_BOOKING = "cohort_double_booking"
    RESOURCE_UNAVAILABLE = "resource_unavailable"
    CAPACITY_VIOLATION = "capacity_violation"
    ROOM_TYPE_MISMATCH = "room_type_mismatch"
    FACULTY_UNQUALIFIED = "faculty_unqualified"
    FACULTY_DAILY_LOAD = "faculty_daily_load"
    INVALID_DURATION = "invalid_duration"
    INVALID_OCCUPANCY = "invalid_occupancy"
    INVALID_REFERENCE = "invalid_reference"
    MISSING_ASSIGNMENT = "missing_assignment"
    DUPLICATE_ASSIGNMENT = "duplicate_assignment"
    UNSCHEDULED = "unscheduled"


class OptimizationStrategy(StrEnum):
    MINIMIZE_DISRUPTION = "minimize_disruption"
    MINIMIZE_WALKING = "minimize_walking"
    BALANCE_UTILIZATION = "balance_utilization"


class JobStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class SolverStatus(StrEnum):
    OPTIMAL = "optimal"
    FEASIBLE = "feasible"
    INFEASIBLE = "infeasible"
    UNKNOWN = "unknown"
    MODEL_INVALID = "model_invalid"
    HEURISTIC = "heuristic"


class RecoveryStatus(StrEnum):
    COMPLETE = "complete"
    PARTIAL = "partial"
    UNAVAILABLE = "unavailable"


def require_unique(values: Iterable, label: str) -> None:
    items = tuple(values)
    if len(set(items)) != len(items):
        raise ValueError(f"Duplicate {label}")


class CampusGenerationConfig(ContractModel):
    """Version 1 configuration for the synthetic demo campus."""

    name: Label = "Parallel World Campus"
    seed: Count = 2026
    buildings: Literal[4] = 4
    floors_per_building: Literal[4] = 4
    rooms_per_floor: Literal[5] = 5
    floor_count: Literal[16] = 16
    room_count: Literal[80] = 80
    department_count: Literal[4] = 4
    student_count: Literal[1000] = 1000
    cohort_count: Literal[16] = 16
    faculty_count: Literal[60] = 60
    weekly_slot_count: Literal[30] = 30
    session_count: Literal[240] = 240
    occupied_cohort_periods: Literal[272] = 272
    cohort_sizes: tuple[Literal[63], Literal[63], Literal[62], Literal[62]] = (63, 63, 62, 62)
    faculty_per_department: Literal[15] = 15
    max_daily_periods: Literal[5] = 5
    building_width: Literal[30] = 30
    building_depth: Literal[20] = 20
    floor_height: Literal[3.5] = 3.5
    lecture_rooms_per_floor: Literal[3] = 3
    labs_per_floor: Literal[1] = 1
    seminar_rooms_per_floor: Literal[1] = 1
    lecture_capacity: Literal[80] = 80
    lab_capacity: Literal[65] = 65
    seminar_capacity: Literal[65] = 65
    lectures_per_cohort: Literal[12] = 12
    labs_per_cohort: Literal[2] = 2
    seminars_per_cohort: Literal[1] = 1
    lab_duration_periods: Literal[2] = 2
    academic_days: tuple[Weekday, ...] = tuple(Weekday)
    period_times: tuple[tuple[LocalTime, LocalTime], ...] = (
        ("09:00", "10:00"),
        ("10:00", "11:00"),
        ("11:15", "12:15"),
        ("12:15", "13:15"),
        ("14:00", "15:00"),
        ("15:00", "16:00"),
    )
    building_origin_xy: tuple[tuple[int, int], ...] = ((0, 0), (50, 0), (0, 40), (50, 40))


class CampusMetadata(ContractModel):
    id: Identifier
    name: Label
    seed: Count
    generator_version: Label
    checksum: Checksum | None
    synthetic_data: Literal[True] = True
    dataset_kind: Literal["generated", "custom", "illustrative_fixture"] = "generated"

    @model_validator(mode="after")
    def require_generated_checksum(self) -> Self:
        if self.dataset_kind == "generated" and self.checksum is None:
            raise ValueError("Generated campus requires a content checksum")
        return self


class Point2D(ContractModel):
    x: float
    y: float


class Rect(Point2D):
    width: PositiveFloat
    depth: PositiveFloat


class Department(ContractModel):
    id: Identifier
    code: Identifier
    name: Label


class Building(ContractModel):
    id: Identifier
    code: Identifier
    name: Label
    department_id: Identifier
    origin: Point2D
    width: PositiveFloat
    depth: PositiveFloat
    floors: PositiveInt
    color: str | None = None
    floor_height: PositiveFloat


class FloorLayout(ContractModel):
    building_id: Identifier
    floor_number: PositiveInt
    corridor: Rect


class Room(ContractModel):
    id: Identifier
    building_id: Identifier
    name: Label | None = None
    room_code: Identifier
    floor_number: PositiveInt
    room_type: RoomType
    capacity: PositiveInt
    rect: Rect
    door_node_id: Identifier


class NavigationNode(Point2D):
    id: Identifier
    elevation: float
    building_id: Identifier | None
    floor_number: PositiveInt | None
    node_type: NodeType

    @model_validator(mode="after")
    def check_location(self) -> Self:
        outdoor = self.node_type == NodeType.OUTDOOR
        if outdoor and (self.building_id is not None or self.floor_number is not None):
            raise ValueError("Outdoor nodes have no building or floor")
        if not outdoor and (self.building_id is None or self.floor_number is None):
            raise ValueError("Indoor nodes require a building and floor")
        return self


class NavigationEdge(ContractModel):
    source: Identifier
    target: Identifier
    distance_m: PositiveFloat


class NavigationGraph(ContractModel):
    nodes: tuple[NavigationNode, ...]
    edges: tuple[NavigationEdge, ...]

    @model_validator(mode="after")
    def check_edges(self) -> Self:
        node_ids = {node.id for node in self.nodes}
        require_unique((node.id for node in self.nodes), "navigation node ID")
        require_unique((frozenset((edge.source, edge.target)) for edge in self.edges), "undirected edge")
        for edge in self.edges:
            if edge.source == edge.target or {edge.source, edge.target} - node_ids:
                raise ValueError("Navigation edge requires two distinct existing nodes")
        return self


class Cohort(ContractModel):
    id: Identifier
    department_id: Identifier
    home_building_id: Identifier
    name: Label
    academic_year: Year
    student_count: PositiveInt


class Subject(ContractModel):
    code: Identifier
    name: Label
    department_id: Identifier


class Faculty(ContractModel):
    id: Identifier
    department_id: Identifier
    name: Label
    qualifications: tuple[Identifier, ...]
    available_slot_ids: tuple[Identifier, ...]
    max_daily_periods: Period = 5


class AcademicSession(ContractModel):
    id: Identifier
    campus_id: Identifier
    cohort_id: Identifier
    faculty_id: Identifier
    subject_code: Identifier
    subject_name: Label
    required_room_type: RoomType
    enrollment: PositiveInt
    duration_periods: Period


class TimeSlot(ContractModel):
    id: Identifier
    day: Weekday
    period: Period
    start_time: LocalTime
    end_time: LocalTime

    @model_validator(mode="after")
    def check_slot(self) -> Self:
        if self.id != f"{self.day}-{self.period}":
            raise ValueError("Slot ID must match its weekday and period")
        if self.start_time >= self.end_time:
            raise ValueError("Slot requires increasing local times")
        return self


class ScheduledAssignment(ContractModel):
    session_id: Identifier
    status: Literal[AssignmentStatus.SCHEDULED]
    room_id: Identifier
    faculty_id: Identifier
    slot_id: Identifier = Field(description="Starting weekly time slot")


class UnscheduledAssignment(ContractModel):
    session_id: Identifier
    status: Literal[AssignmentStatus.UNSCHEDULED]
    room_id: None = None
    faculty_id: None = None
    slot_id: None = None


Assignment = Annotated[ScheduledAssignment | UnscheduledAssignment, Field(discriminator="status")]


class CampusDataset(ContractModel):
    campus: CampusMetadata
    departments: tuple[Department, ...]
    buildings: tuple[Building, ...]
    floors: tuple[FloorLayout, ...]
    rooms: tuple[Room, ...]
    faculty: tuple[Faculty, ...]
    cohorts: tuple[Cohort, ...]
    subjects: tuple[Subject, ...]
    sessions: tuple[AcademicSession, ...]
    time_slots: tuple[TimeSlot, ...]
    navigation_graph: NavigationGraph
    baseline_assignments: tuple[Assignment, ...]

    @model_validator(mode="after")
    def check_references(self) -> Self:
        def index(records, label):
            require_unique((record.id for record in records), f"{label} ID")
            return {record.id: record for record in records}

        departments = index(self.departments, "department")
        buildings = index(self.buildings, "building")
        rooms = index(self.rooms, "room")
        faculty = index(self.faculty, "faculty")
        cohorts = index(self.cohorts, "cohort")
        sessions = index(self.sessions, "session")
        slots = index(self.time_slots, "slot")
        nodes = index(self.navigation_graph.nodes, "navigation node")
        require_unique((subject.code for subject in self.subjects), "subject code")
        subjects = {subject.code: subject for subject in self.subjects}
        require_unique(((floor.building_id, floor.floor_number) for floor in self.floors), "floor")
        floors = {(floor.building_id, floor.floor_number) for floor in self.floors}

        for building in self.buildings:
            if building.department_id not in departments:
                raise ValueError("Building references an unknown department")
        expected_floors = {(b.id, n) for b in self.buildings for n in range(1, b.floors + 1)}
        if floors != expected_floors:
            raise ValueError("Floor layouts must match building floor counts")
        for floor in self.floors:
            self._check_rect(floor.corridor, buildings[floor.building_id])
        for node in self.navigation_graph.nodes:
            if node.building_id is not None and (node.building_id, node.floor_number) not in floors:
                raise ValueError("Navigation node references an unknown floor")
        for room in self.rooms:
            door = nodes.get(room.door_node_id)
            location = (room.building_id, room.floor_number)
            if location not in floors or door is None or door.node_type != NodeType.ROOM_DOOR:
                raise ValueError("Room must reference a valid floor and door node")
            if location != (door.building_id, door.floor_number):
                raise ValueError("Room and door node must share a floor")
            self._check_rect(room.rect, buildings[room.building_id])
        for cohort in self.cohorts:
            if cohort.department_id not in departments or cohort.home_building_id not in buildings:
                raise ValueError("Cohort references an unknown department or building")
        for subject in self.subjects:
            if subject.department_id not in departments:
                raise ValueError("Subject references an unknown department")
        for person in self.faculty:
            if person.department_id not in departments or set(person.qualifications) - subjects.keys():
                raise ValueError("Faculty references an unknown department or subject")
            if set(person.available_slot_ids) - slots.keys():
                raise ValueError("Faculty references an unknown slot")
            require_unique(person.qualifications, "faculty qualification")
            require_unique(person.available_slot_ids, "faculty availability slot")
        for session in self.sessions:
            subject = subjects.get(session.subject_code)
            if session.campus_id != self.campus.id or session.cohort_id not in cohorts:
                raise ValueError("Session references an unknown campus or cohort")
            if session.faculty_id not in faculty or subject is None or subject.name != session.subject_name:
                raise ValueError("Session must reference existing faculty and a matching subject")
        require_unique((a.session_id for a in self.baseline_assignments), "baseline assignment")
        if {a.session_id for a in self.baseline_assignments} != sessions.keys():
            raise ValueError("Baseline must account for each session exactly once")
        for assignment in self.baseline_assignments:
            if isinstance(assignment, ScheduledAssignment) and (
                assignment.room_id not in rooms or assignment.faculty_id not in faculty
                or assignment.slot_id not in slots
            ):
                raise ValueError("Baseline assignment references an unknown resource or start slot")
        if self.campus.dataset_kind == "generated":
            self.validate_demo_profile()
        return self

    def validate_demo_profile(self) -> None:
        """Check the published dataset totals independently of timetable feasibility."""
        config = CampusGenerationConfig()
        actual = (
            len(self.buildings), len(self.floors), len(self.rooms), len(self.departments),
            sum(cohort.student_count for cohort in self.cohorts), len(self.cohorts),
            len(self.faculty), len(self.time_slots), len(self.sessions),
            sum(session.duration_periods for session in self.sessions),
        )
        expected = (
            config.buildings, config.floor_count, config.room_count, config.department_count,
            config.student_count, config.cohort_count, config.faculty_count,
            config.weekly_slot_count, config.session_count, config.occupied_cohort_periods,
        )
        if actual != expected:
            raise ValueError("Generated campus totals do not match the demo profile")
        if any(building.floors != config.floors_per_building for building in self.buildings):
            raise ValueError("Generated building floor count does not match the demo profile")
        rooms_by_floor = Counter((r.building_id, r.floor_number, r.room_type) for r in self.rooms)
        for floor in self.floors:
            counts = tuple(
                rooms_by_floor[floor.building_id, floor.floor_number, room_type]
                for room_type in RoomType
            )
            if counts != (config.lecture_rooms_per_floor, config.labs_per_floor, config.seminar_rooms_per_floor):
                raise ValueError("Generated room mix does not match the demo profile")
        faculty_counts = Counter(person.department_id for person in self.faculty)
        for department in self.departments:
            cohorts = sorted(
                (c for c in self.cohorts if c.department_id == department.id),
                key=lambda cohort: cohort.academic_year,
            )
            if (
                faculty_counts[department.id] != config.faculty_per_department
                or tuple(c.academic_year for c in cohorts) != (1, 2, 3, 4)
                or tuple(c.student_count for c in cohorts) != config.cohort_sizes
            ):
                raise ValueError("Generated department staffing or cohort sizes do not match the demo profile")
        workload = Counter((s.cohort_id, s.required_room_type, s.duration_periods) for s in self.sessions)
        for cohort in self.cohorts:
            if (
                workload[cohort.id, RoomType.LECTURE, 1] != config.lectures_per_cohort
                or workload[cohort.id, RoomType.LAB, config.lab_duration_periods] != config.labs_per_cohort
                or workload[cohort.id, RoomType.SEMINAR, 1] != config.seminars_per_cohort
            ):
                raise ValueError("Generated cohort workload does not match the demo profile")
        expected_slots = {
            (day, period, start, end)
            for day in config.academic_days
            for period, (start, end) in enumerate(config.period_times, start=1)
        }
        if {(s.day, s.period, s.start_time, s.end_time) for s in self.time_slots} != expected_slots:
            raise ValueError("Generated time slots do not match the demo profile")

    @staticmethod
    def _check_rect(rect: Rect, building: Building) -> None:
        if (rect.x < 0 or rect.y < 0 or rect.x + rect.width > building.width
                or rect.y + rect.depth > building.depth):
            raise ValueError("Local rectangle must fit within its building")


class EventWindow(ContractModel):
    id: Identifier
    target_id: Identifier
    days: Annotated[tuple[Weekday, ...], Field(min_length=1)]
    periods: Annotated[tuple[Period, ...], Field(min_length=1)]
    floor_number: None = None
    new_capacity: None = None

    @model_validator(mode="after")
    def check_window(self) -> Self:
        require_unique(self.days, "event weekday")
        require_unique(self.periods, "event period")
        return self


class RoomClosure(EventWindow):
    type: Literal[DisruptionType.ROOM_CLOSURE]


class FloorClosure(EventWindow):
    type: Literal[DisruptionType.FLOOR_CLOSURE]
    floor_number: PositiveInt


class BuildingClosure(EventWindow):
    type: Literal[DisruptionType.BUILDING_CLOSURE]


class FacultyAbsence(EventWindow):
    type: Literal[DisruptionType.FACULTY_ABSENCE]


class CapacityReduction(EventWindow):
    type: Literal[DisruptionType.CAPACITY_REDUCTION]
    new_capacity: Count


DisruptionEvent = Annotated[
    RoomClosure | FloorClosure | BuildingClosure | FacultyAbsence | CapacityReduction,
    Field(discriminator="type"),
]
Events = Annotated[tuple[DisruptionEvent, ...], Field(min_length=1)]


class Scenario(ContractModel):
    id: Identifier
    campus_id: Identifier
    name: Label
    original_statement: Label | None = None
    events: Events
    status: ScenarioStatus
    created_at: AwareDatetime

    @model_validator(mode="after")
    def check_events(self) -> Self:
        require_unique((event.id for event in self.events), "event ID")
        return self

    def validate_against_campus(self, dataset: CampusDataset) -> None:
        if self.campus_id != dataset.campus.id:
            raise ValueError("Scenario belongs to a different campus")
        validate_event_targets(self.events, dataset)


def validate_event_targets(events: Iterable[DisruptionEvent], dataset: CampusDataset) -> None:
    """Check references before scenario persistence or event application."""
    rooms = {room.id: room for room in dataset.rooms}
    buildings = {building.id: building for building in dataset.buildings}
    faculty = {person.id for person in dataset.faculty}
    slots = {(slot.day, slot.period) for slot in dataset.time_slots}
    for event in events:
        if {(day, period) for day in event.days for period in event.periods} - slots:
            raise ValueError("Event window references an unknown campus slot")
        if isinstance(event, FacultyAbsence):
            if event.target_id not in faculty:
                raise ValueError("Event targets an unknown faculty member")
        elif isinstance(event, (BuildingClosure, FloorClosure)):
            building = buildings.get(event.target_id)
            if building is None:
                raise ValueError("Event targets an unknown building")
            if isinstance(event, FloorClosure) and event.floor_number > building.floors:
                raise ValueError("Event targets an unknown building floor")
        else:
            room = rooms.get(event.target_id)
            if room is None:
                raise ValueError("Event targets an unknown room")
            if isinstance(event, CapacityReduction) and event.new_capacity >= room.capacity:
                raise ValueError("A capacity reduction must lower the baseline room capacity")


class ResourceType(StrEnum):
    ROOM = "room"
    FACULTY = "faculty"


class ResourceEffect(ContractModel):
    resource_type: ResourceType
    resource_id: Identifier
    slot_id: Identifier
    unavailable: bool
    capacity_limit: Count | None = None
    event_ids: Annotated[tuple[Identifier, ...], Field(min_length=1)]

    @model_validator(mode="after")
    def check_effect(self) -> Self:
        require_unique(self.event_ids, "effect event ID")
        if self.unavailable:
            if self.capacity_limit is not None:
                raise ValueError("Closure takes precedence over capacity limits")
        elif self.resource_type != ResourceType.ROOM or self.capacity_limit is None:
            raise ValueError("An available resource effect requires a room capacity limit")
        return self


class Conflict(ContractModel):
    id: Identifier
    type: ConflictType
    category: ConflictCategory
    severity: ConflictSeverity
    session_ids: Annotated[tuple[Identifier, ...], Field(min_length=1)]
    entity_ids: tuple[Identifier, ...] = ()
    slot_ids: tuple[Identifier, ...] = ()
    event_ids: tuple[Identifier, ...] = ()
    message: Label

    @model_validator(mode="after")
    def check_category(self) -> Self:
        if self.category == ConflictCategory.DISRUPTION_IMPACT and not self.event_ids:
            raise ValueError("Disruption impact requires originating event IDs")
        if (self.type == ConflictType.UNSCHEDULED) != (self.category == ConflictCategory.UNSCHEDULED):
            raise ValueError("Unscheduled findings require the unscheduled type and category")
        for ids in (self.session_ids, self.entity_ids, self.slot_ids, self.event_ids):
            require_unique(ids, "conflict reference")
        return self


class RoomUsage(ContractModel):
    occupied_room_periods: Count
    available_room_periods: Count
    student_periods: Count
    occupied_seat_periods: Count


class ResourceMetrics(RoomUsage):
    seat_utilization_percent: Annotated[float, Field(ge=0, le=100)] | None
    unused_seat_periods: Count
    rooms: dict[Identifier, RoomUsage]


class WorldMetrics(ContractModel):
    total_sessions: Count
    scheduled_sessions: Count
    unscheduled_sessions: Count
    affected_sessions: Count
    conflict_count: Count
    hard_violations: Count
    room_changes: Count
    slot_changes: Count
    faculty_changes: Count
    resources: ResourceMetrics | None = None
    room_utilization_percent: Annotated[float, Field(ge=0, le=100)] | None
    estimated_walking_distance_m: Annotated[float, Field(ge=0)] | None = None

    @model_validator(mode="after")
    def check_counts(self) -> Self:
        if self.scheduled_sessions + self.unscheduled_sessions != self.total_sessions:
            raise ValueError("Scheduled and unscheduled counts must sum to total sessions")
        if self.hard_violations > self.conflict_count or self.affected_sessions > self.total_sessions:
            raise ValueError("Hard violation or affected session count exceeds its total")
        if max(self.room_changes, self.slot_changes, self.faculty_changes) > self.scheduled_sessions:
            raise ValueError("Assignment changes cannot exceed scheduled sessions")
        return self


class World(ContractModel):
    id: Identifier
    campus_id: Identifier
    scenario_id: Identifier | None
    parent_world_id: Identifier | None
    world_type: WorldType
    dataset_kind: Literal["generated", "custom", "illustrative_fixture"] = "generated"
    events: tuple[DisruptionEvent, ...]
    resource_effects: tuple[ResourceEffect, ...]
    assignments: tuple[Assignment, ...]
    affected_session_ids: tuple[Identifier, ...]
    unresolved_session_ids: tuple[Identifier, ...]
    conflicts: tuple[Conflict, ...]
    metrics: WorldMetrics
    created_at: AwareDatetime

    @model_validator(mode="after")
    def check_snapshot(self) -> Self:
        if self.world_type == WorldType.CURRENT:
            if any((self.scenario_id, self.parent_world_id, self.events,
                    self.resource_effects, self.affected_session_ids)):
                raise ValueError("Current World cannot have scenario lineage or disruption state")
        elif not self.scenario_id or not self.parent_world_id or not self.events:
            raise ValueError("Derived world requires scenario, parent, and events")
        if self.parent_world_id == self.id:
            raise ValueError("A world cannot be its own parent")
        require_unique((a.session_id for a in self.assignments), "world assignment")
        require_unique(self.affected_session_ids, "affected session")
        require_unique(self.unresolved_session_ids, "unresolved session")
        require_unique((event.id for event in self.events), "event ID")
        require_unique((conflict.id for conflict in self.conflicts), "conflict ID")
        require_unique(
            ((effect.resource_type, effect.resource_id, effect.slot_id) for effect in self.resource_effects),
            "effective resource slot",
        )
        event_ids = {event.id for event in self.events}
        session_ids = {a.session_id for a in self.assignments}
        if set(self.affected_session_ids) - session_ids:
            raise ValueError("Affected session IDs must appear in assignments")
        unresolved = {a.session_id for a in self.assignments if isinstance(a, UnscheduledAssignment)}
        if set(self.unresolved_session_ids) != unresolved:
            raise ValueError("Unresolved IDs must match unscheduled assignments")
        for effect in self.resource_effects:
            if set(effect.event_ids) - event_ids:
                raise ValueError("Resource effect references an unknown event")
        for conflict in self.conflicts:
            if set(conflict.event_ids) - event_ids or set(conflict.session_ids) - session_ids:
                raise ValueError("World conflict references an unknown event or session")
            if conflict.category == ConflictCategory.DISRUPTION_IMPACT and (
                set(conflict.session_ids) - set(self.affected_session_ids)
            ):
                raise ValueError("Disruption diagnostics must reference affected sessions")
        hard_count = sum(c.category == ConflictCategory.HARD_VIOLATION for c in self.conflicts)
        active_count = sum(c.category != ConflictCategory.DISRUPTION_IMPACT for c in self.conflicts)
        if (
            self.metrics.total_sessions != len(self.assignments)
            or self.metrics.unscheduled_sessions != len(unresolved)
            or self.metrics.affected_sessions != len(self.affected_session_ids)
            or self.metrics.hard_violations != hard_count
            or self.metrics.conflict_count != active_count
        ):
            raise ValueError("World metrics must match assignments and conflict categories")
        return self

    def validate_against_campus(self, dataset: CampusDataset) -> None:
        if self.campus_id != dataset.campus.id:
            raise ValueError("World belongs to a different campus")
        if self.dataset_kind != dataset.campus.dataset_kind:
            raise ValueError("World and campus dataset kinds differ")
        if {a.session_id for a in self.assignments} != {session.id for session in dataset.sessions}:
            raise ValueError("World must account for every session in its campus")
        validate_event_targets(self.events, dataset)
        rooms = {room.id for room in dataset.rooms}
        faculty = {person.id for person in dataset.faculty}
        slots = {slot.id for slot in dataset.time_slots}
        for assignment in self.assignments:
            if isinstance(assignment, ScheduledAssignment) and (
                assignment.room_id not in rooms or assignment.faculty_id not in faculty
                or assignment.slot_id not in slots
            ):
                raise ValueError("World assignment references an unknown resource or start slot")
        for effect in self.resource_effects:
            resources = rooms if effect.resource_type == ResourceType.ROOM else faculty
            if effect.resource_id not in resources or effect.slot_id not in slots:
                raise ValueError("World effect references an unknown resource or slot")

    def validate_parent(self, parent: "World") -> None:
        if self.parent_world_id != parent.id or self.campus_id != parent.campus_id:
            raise ValueError("Parent must match the world lineage and campus")
        if self.world_type == WorldType.PROBLEM and parent.world_type == WorldType.CURRENT:
            return
        if (
            self.world_type == WorldType.OPTIMIZED and parent.world_type == WorldType.PROBLEM
            and self.scenario_id == parent.scenario_id and self.events == parent.events
            and self.resource_effects == parent.resource_effects
            and set(self.affected_session_ids) == set(parent.affected_session_ids)
        ):
            return
        raise ValueError("Invalid world transition or changed disruption state")


class VerificationResult(ContractModel):
    passed: bool
    hard_violations: Count
    unscheduled_sessions: Count
    unresolved_session_ids: tuple[Identifier, ...]
    violations: tuple[Conflict, ...]

    @model_validator(mode="after")
    def check_result(self) -> Self:
        require_unique(self.unresolved_session_ids, "verification unresolved session")
        require_unique((finding.id for finding in self.violations), "verification finding ID")
        if any(finding.category != ConflictCategory.HARD_VIOLATION for finding in self.violations):
            raise ValueError("Verification violations must be hard violations")
        if self.hard_violations != len(self.violations) or self.passed != (self.hard_violations == 0):
            raise ValueError("Verification flags must match its hard violations")
        if self.unscheduled_sessions != len(self.unresolved_session_ids):
            raise ValueError("Verification unscheduled count must match unresolved IDs")
        return self


class SolverOutcome(ContractModel):
    strategy: OptimizationStrategy
    solver_status: SolverStatus
    original_solver_status: SolverStatus | None = None
    runtime_seconds: Annotated[float, Field(ge=0)]
    objective_value: float | None = None
    solver_seed: Count | None = None


class OptimizationCandidate(SolverOutcome):
    assignments: tuple[Assignment, ...] | None


class OptimizationSolution(SolverOutcome):
    solution_id: Identifier
    scenario_id: Identifier
    problem_world_id: Identifier
    recovery_status: RecoveryStatus
    verification: VerificationResult | None
    optimized_world: World | None

    @model_validator(mode="after")
    def check_recovery(self) -> Self:
        world = self.optimized_world
        verification = self.verification
        if self.recovery_status == RecoveryStatus.UNAVAILABLE:
            if world is not None:
                raise ValueError("Unavailable recovery cannot expose an Optimized World")
            return self
        if world is None or verification is None or not verification.passed:
            raise ValueError("Usable recovery requires a verified Optimized World")
        if self.solver_status not in {SolverStatus.OPTIMAL, SolverStatus.FEASIBLE, SolverStatus.HEURISTIC}:
            raise ValueError("Usable recovery requires a solver outcome with a candidate")
        if (
            world.world_type != WorldType.OPTIMIZED or world.scenario_id != self.scenario_id
            or world.parent_world_id != self.problem_world_id or world.metrics.hard_violations
            or set(world.unresolved_session_ids) != set(verification.unresolved_session_ids)
        ):
            raise ValueError("Optimized World lineage and verification must agree")
        if not world.metrics.scheduled_sessions:
            raise ValueError("An all-unscheduled candidate is unavailable")
        complete = verification.unscheduled_sessions == 0
        if complete != (self.recovery_status == RecoveryStatus.COMPLETE):
            raise ValueError("Recovery status must match unresolved sessions")
        return self
