"""Read-only evidence for a saved optimization decision."""

from typing import Literal

from shared.models import (
    Conflict, ContractModel, Count, Identifier, OptimizationStrategy, RecoveryStatus,
    RoomType, SolverStatus, VerificationResult, Weekday,
)


class ExplainedBooking(ContractModel):
    room: str
    building: str
    floor: int
    day: Weekday
    periods: tuple[int, ...]
    faculty: str


class ExplainedEvent(ContractModel):
    id: Identifier
    kind: str
    target: str
    days: tuple[Weekday, ...]
    periods: tuple[int, ...]
    floor: int | None = None
    seat_limit: int | None = None


class ConstraintEvidence(ContractModel):
    constraint: str
    satisfied: bool
    detail: str


class RoomAlternative(ContractModel):
    room: str
    building: str
    floor: int
    seats: int
    room_type: RoomType
    status: Literal["selected", "feasible", "ineligible", "unavailable"]
    blockers: tuple[ConstraintEvidence, ...]


class ExplainedRoute(ContractModel):
    world: Literal["Current", "Optimized"]
    origin: str
    destination: str
    origin_slot: Identifier
    destination_slot: Identifier
    distance_m: float | None
    status: str


class SessionDecision(ContractModel):
    session_id: Identifier
    subject: str
    department: str
    cohort: str
    students: Count
    status: Literal["recovered", "changed", "retained", "unresolved"]
    original: ExplainedBooking | None
    optimized: ExplainedBooking | None
    triggers: tuple[Conflict, ...]
    summary: str
    reasons: tuple[str, ...]
    constraints: tuple[ConstraintEvidence, ...]
    alternative_basis: ExplainedBooking | None
    alternatives: tuple[RoomAlternative, ...]
    routes: tuple[ExplainedRoute, ...]


class DecisionMeasure(ContractModel):
    label: str
    current: float | None = None
    optimized: float | None = None
    change: float | None = None
    change_percent: float | None = None


class DecisionExplanation(ContractModel):
    campus_id: Identifier
    campus_name: str
    scenario_id: Identifier
    scenario: str
    solution_id: Identifier
    strategy: OptimizationStrategy
    solver_status: SolverStatus
    original_solver_status: SolverStatus | None
    recovery_status: RecoveryStatus
    runtime_seconds: float
    verification: VerificationResult | None
    summary: str
    objective: str
    events: tuple[ExplainedEvent, ...]
    limitations: tuple[str, ...]
    measures: tuple[DecisionMeasure, ...]
    decisions: tuple[SessionDecision, ...]
