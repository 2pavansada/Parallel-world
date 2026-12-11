"""Typed timetable movement results. All distances use metres."""

from typing import Literal

from shared.models import ContractModel, Count, Identifier, NavigationNode, Weekday


class MovementQuery(ContractModel):
    cohort_id: Identifier | None = None
    day: Weekday | None = None


class RoutePoint(ContractModel):
    node: NavigationNode
    distance_from_origin_m: float


class MovementTransition(ContractModel):
    id: Identifier
    cohort_id: Identifier
    cohort_size: Count
    day: Weekday
    origin_session_id: Identifier
    destination_session_id: Identifier
    origin_room_id: Identifier
    destination_room_id: Identifier
    origin_slot_id: Identifier
    destination_slot_id: Identifier
    origin_end_time: str
    destination_start_time: str
    available_minutes: int
    path: tuple[RoutePoint, ...]
    distance_m: float | None
    status: Literal["routed", "same_room", "unreachable", "missing_endpoint"]
    inter_building: bool
    inter_floor: bool


class MovementSummary(ContractModel):
    transitions: Count
    unavailable_routes: Count
    omitted_transitions: Count
    inter_building_transitions: Count
    inter_floor_transitions: Count
    representative_distance_m: float | None
    student_distance_m: float | None
    average_transition_m: float | None
    longest_transition_m: float | None
    distance_status: Literal["available", "no_transitions", "incomplete_routes"]


class MovementDay(ContractModel):
    day: Weekday
    summary: MovementSummary


class MovementCohort(ContractModel):
    id: Identifier
    department_id: Identifier
    name: str
    student_count: Count


class MovementResponse(ContractModel):
    world_id: Identifier
    cohort_id: Identifier | None
    day: Weekday | None
    cohorts: tuple[MovementCohort, ...]
    scheduled_sessions: Count
    required_sessions: Count
    transitions: tuple[MovementTransition, ...]
    daily: tuple[MovementDay, ...]
    weekly: MovementSummary
