"""REST request and response contracts consumed by future FastAPI routes."""

from typing import Annotated, Literal, Self

from pydantic import Field, JsonValue, model_validator

from shared.models import (
    AcademicSession, Assignment, Building, CampusDataset, CampusGenerationConfig, ContractModel,
    Count, Department, DisruptionEvent, Events, FloorLayout, Identifier, JobStatus, Label, NavigationGraph,
    OptimizationSolution, OptimizationStrategy, ParseStatus, RecoveryStatus, Room,
    ScenarioStatus, ScheduledAssignment, TimeSlot, World, WorldMetrics,
    require_unique, validate_event_targets,
)


class ErrorDetail(ContractModel):
    code: Identifier
    message: Label
    details: dict[str, JsonValue] = Field(default_factory=dict)


class ErrorResponse(ContractModel):
    error: ErrorDetail


class HealthResponse(ContractModel):
    status: Literal["ok"] = "ok"
    service: Literal["parallel-world"] = "parallel-world"
    version: Label


class GenerateCampusRequest(ContractModel):
    name: Label = CampusGenerationConfig.model_fields["name"].default
    seed: Count = CampusGenerationConfig.model_fields["seed"].default


class GenerateCampusResponse(ContractModel):
    campus_id: Identifier
    current_world_id: Identifier
    seed: Count
    baseline_verified: Literal[True]


class CoordinateSystem(ContractModel):
    units: Literal["meters"] = "meters"
    horizontal_axes: Literal["xy"] = "xy"
    elevation_axis: Literal["z"] = "z"
    room_coordinates: Literal["building_local"] = "building_local"
    graph_coordinates: Literal["campus_global"] = "campus_global"


class CampusLayoutResponse(ContractModel):
    campus_id: Identifier
    coordinate_system: CoordinateSystem
    departments: tuple[Department, ...] = ()
    buildings: tuple[Building, ...]
    floors: tuple[FloorLayout, ...]
    rooms: tuple[Room, ...]
    navigation_graph: NavigationGraph


class CampusSummaryResponse(ContractModel):
    campus_id: Identifier
    name: Label
    building_count: Count
    floor_count: Count
    room_count: Count
    student_count: Count
    department_count: Count
    cohort_count: Count
    faculty_count: Count
    weekly_slots: Count
    session_count: Count
    synthetic_data: Literal[True]


class ParseScenarioRequest(ContractModel):
    campus_id: Identifier
    statement: Label


class ParseScenarioResponse(ContractModel):
    status: ParseStatus
    events: tuple[DisruptionEvent, ...]
    clarification: Label | None

    @model_validator(mode="after")
    def check_parse(self) -> Self:
        if self.status == ParseStatus.PARSED:
            if not self.events or self.clarification is not None:
                raise ValueError("Parsed response requires events and no clarification")
        elif self.events or self.clarification is None:
            raise ValueError("Unparsed response requires an explanation and no confirmed events")
        require_unique((event.id for event in self.events), "parsed event ID")
        return self


class ConfirmScenarioRequest(ContractModel):
    campus_id: Identifier
    name: Label
    original_statement: Label | None = None
    events: Events

    @model_validator(mode="after")
    def check_events(self) -> Self:
        require_unique((event.id for event in self.events), "confirmed event ID")
        return self

    def validate_against_campus(self, dataset: CampusDataset) -> None:
        if self.campus_id != dataset.campus.id:
            raise ValueError("Scenario request belongs to a different campus")
        validate_event_targets(self.events, dataset)


class ConfirmScenarioResponse(ContractModel):
    scenario_id: Identifier
    status: Literal[ScenarioStatus.CONFIRMED] = ScenarioStatus.CONFIRMED


class SimulateScenarioRequest(ContractModel):
    """The route receives scenario_id as a path parameter."""


class StartOptimizationRequest(ContractModel):
    scenario_id: Identifier
    problem_world_id: Identifier
    strategy: OptimizationStrategy = OptimizationStrategy.MINIMIZE_DISRUPTION
    time_limit_seconds: Annotated[int, Field(strict=True, ge=1, le=30)] = 30


class StartOptimizationResponse(ContractModel):
    job_id: Identifier
    status: Literal[JobStatus.QUEUED] = JobStatus.QUEUED


class JobStatusResponse(ContractModel):
    job_id: Identifier
    status: JobStatus
    solution_id: Identifier | None = None
    error: ErrorDetail | None = None

    @model_validator(mode="after")
    def check_state(self) -> Self:
        if (self.solution_id is not None) != (self.status == JobStatus.COMPLETED):
            raise ValueError("A solution ID is required only for a completed job")
        if (self.error is not None) != (self.status == JobStatus.FAILED):
            raise ValueError("An error is required only for a failed job")
        return self


class ComparisonQuery(ContractModel):
    solution_id: Identifier | None = None


class WorldComparison(ContractModel):
    scenario_id: Identifier
    solution_id: Identifier | None
    current_world_id: Identifier
    problem_world_id: Identifier
    optimized_world_id: Identifier | None
    current_metrics: WorldMetrics
    problem_metrics: WorldMetrics
    optimized_metrics: WorldMetrics | None
    verification_status: RecoveryStatus | None

    @model_validator(mode="after")
    def check_comparison(self) -> Self:
        if (self.optimized_world_id is None) != (self.optimized_metrics is None):
            raise ValueError("Optimized world ID and metrics must be supplied together")
        if (self.solution_id is None) != (self.verification_status is None):
            raise ValueError("A selected solution requires its recovery status")
        usable = self.verification_status in {RecoveryStatus.COMPLETE, RecoveryStatus.PARTIAL}
        if usable != (self.optimized_world_id is not None):
            raise ValueError("Only usable recovery has an Optimized World")
        if self.optimized_metrics and (
            self.optimized_metrics.affected_sessions != self.problem_metrics.affected_sessions
            or self.optimized_metrics.total_sessions != self.problem_metrics.total_sessions
        ):
            raise ValueError("Comparison must preserve original disruption impact and session count")
        return self


class TimetableQuery(ContractModel):
    department_id: Identifier | None = None
    faculty_id: Identifier | None = None
    cohort_id: Identifier | None = None
    room_id: Identifier | None = None


class TimetableRow(ContractModel):
    session: AcademicSession
    assignment: Assignment
    department_id: Identifier
    cohort_name: Label
    assigned_faculty_name: Label | None = None
    room_code: Identifier | None = None

    @model_validator(mode="after")
    def check_assignment(self) -> Self:
        if self.session.id != self.assignment.session_id:
            raise ValueError("Timetable row session and assignment differ")
        scheduled = isinstance(self.assignment, ScheduledAssignment)
        if scheduled != (self.assigned_faculty_name is not None) or scheduled != (self.room_code is not None):
            raise ValueError("Room and assigned faculty labels are required only for scheduled rows")
        return self


class TimetableResponse(ContractModel):
    campus_id: Identifier
    world_id: Identifier
    time_slots: tuple[TimeSlot, ...]
    rows: tuple[TimetableRow, ...]

    @model_validator(mode="after")
    def check_rows(self) -> Self:
        require_unique((slot.id for slot in self.time_slots), "timetable slot")
        require_unique((row.session.id for row in self.rows), "timetable session")
        slots = {slot.id for slot in self.time_slots}
        for row in self.rows:
            if row.session.campus_id != self.campus_id:
                raise ValueError("Timetable row belongs to a different campus")
            if row.assignment.slot_id is not None and row.assignment.slot_id not in slots:
                raise ValueError("Timetable row references an unknown start slot")
        return self


CurrentWorldResponse = World
SimulateScenarioResponse = World
OptimizationSolutionResponse = OptimizationSolution
