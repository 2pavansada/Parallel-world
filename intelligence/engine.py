"""Phase 3A adapter for the backend intelligence protocol."""

from datetime import UTC, datetime
from uuid import uuid4

from shared.models import (
    CampusDataset, CampusGenerationConfig, ConflictCategory, OptimizationSolution,
    OptimizationStrategy, VerificationResult, World, WorldType,
)
from shared.api_models import ParseScenarioResponse
from intelligence.campus import generate_campus
from intelligence.parser import parse_statement
from intelligence.schedule import compute_metrics, detect_conflicts
from intelligence.simulation import simulate


class CampusIntelligence:
    optimization_available = False

    def generate(self, config: CampusGenerationConfig) -> tuple[CampusDataset, World]:
        campus = generate_campus(config)
        assignments = campus.baseline_assignments
        conflicts = detect_conflicts(campus, assignments)
        if conflicts:
            raise ValueError("Generated baseline failed scheduling checks")
        current = World(
            id=f"world-{uuid4().hex}", campus_id=campus.campus.id, scenario_id=None,
            parent_world_id=None, world_type=WorldType.CURRENT,
            events=(), resource_effects=(), assignments=assignments, affected_session_ids=(),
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
        findings = detect_conflicts(dataset, world.assignments, world.resource_effects)
        hard = tuple(item for item in findings if item.category == ConflictCategory.HARD_VIOLATION)
        unresolved = world.unresolved_session_ids
        return VerificationResult(
            passed=not hard, hard_violations=len(hard), violations=hard,
            unscheduled_sessions=len(unresolved), unresolved_session_ids=unresolved,
        )

    def optimize(
        self, dataset: CampusDataset, problem: World, strategy: OptimizationStrategy,
        time_limit_seconds: int,
    ) -> OptimizationSolution:
        raise NotImplementedError("Optimization is planned for Phase 3B")
