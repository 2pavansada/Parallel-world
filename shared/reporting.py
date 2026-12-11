"""Contracts for read-only report history and snapshots."""

from datetime import datetime

from shared.models import (
    Cohort, ContractModel, Department, Faculty, Identifier, OptimizationSolution,
    OptimizationStrategy, RecoveryStatus, Scenario, World,
)


class ReportRun(ContractModel):
    id: Identifier
    created_at: datetime
    strategy: OptimizationStrategy
    recovery: RecoveryStatus


class ReportScenario(ContractModel):
    id: Identifier
    name: str
    created_at: datetime
    simulated: bool
    runs: tuple[ReportRun, ...]


class ReportHistory(ContractModel):
    campus_id: Identifier
    institution: str | None
    departments: tuple[Department, ...]
    cohorts: tuple[Cohort, ...]
    faculty: tuple[Faculty, ...]
    scenarios: tuple[ReportScenario, ...]


class ReportQuery(ContractModel):
    scenario_id: Identifier | None = None
    solution_id: Identifier | None = None


class ReportSnapshot(ContractModel):
    current: World
    scenario: Scenario | None = None
    problem: World | None = None
    solution: OptimizationSolution | None = None

