"""Offline campus adapter for the backend intelligence protocol."""

from datetime import UTC, datetime
from importlib import import_module
from uuid import uuid4

from shared.models import (
    CampusDataset, CampusGenerationConfig, OptimizationSolution,
    OptimizationStrategy, VerificationResult, World, WorldType,
)
from shared.api_models import ParseScenarioResponse
from intelligence.campus import generate_campus
from intelligence.optimization import optimize, verify_assignments
from intelligence.parser import parse_statement
from intelligence.schedule import compute_metrics, detect_conflicts
from intelligence.simulation import simulate


class CampusIntelligence:
    @property
    def optimization_available(self) -> bool:
        try:
            import_module("ortools.sat.python.cp_model")
        except (ImportError, OSError):
            return False
        return True

    def generate(self, config: CampusGenerationConfig) -> tuple[CampusDataset, World]:
        return self.baseline(generate_campus(config))

    def baseline(self, campus: CampusDataset) -> tuple[CampusDataset, World]:
        assignments = campus.baseline_assignments
        conflicts = detect_conflicts(campus, assignments)
        if conflicts:
            raise ValueError("Generated baseline failed scheduling checks")
        current = World(
            id=f"world-{uuid4().hex}", campus_id=campus.campus.id, scenario_id=None,
            parent_world_id=None, world_type=WorldType.CURRENT,
            dataset_kind=campus.campus.dataset_kind, events=(), resource_effects=(), assignments=assignments, affected_session_ids=(),
            unresolved_session_ids=(), conflicts=conflicts,
            metrics=compute_metrics(campus, assignments, conflicts), created_at=datetime.now(UTC),
        )
        return campus, current

    def parse(self, dataset: CampusDataset, statement: str) -> ParseScenarioResponse:
        return parse_statement(dataset, statement)

    simulate = staticmethod(simulate)

    def verify(self, dataset: CampusDataset, world: World) -> VerificationResult:
        # Rebuild findings from actual reservations rather than relying on stored metrics.
        world.validate_against_campus(dataset)
        return verify_assignments(dataset, world, world.assignments)

    def optimize(
        self, dataset: CampusDataset, problem: World, strategy: OptimizationStrategy,
        time_limit_seconds: int,
    ) -> OptimizationSolution:
        return optimize(dataset, problem, strategy, time_limit_seconds)
