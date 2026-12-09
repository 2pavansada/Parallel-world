"""The dependency boundary for the Phase 3 engine."""

from typing import Protocol

from shared.api_models import ParseScenarioResponse
from shared.models import (
    CampusDataset, CampusGenerationConfig, OptimizationSolution, OptimizationStrategy,
    Scenario, VerificationResult, World,
)


class Intelligence(Protocol):
    @property
    def optimization_available(self) -> bool: ...

    def generate(self, config: CampusGenerationConfig) -> tuple[CampusDataset, World]: ...

    def parse(self, dataset: CampusDataset, statement: str) -> ParseScenarioResponse: ...

    def simulate(self, dataset: CampusDataset, current: World, scenario: Scenario) -> World: ...

    def optimize(
        self, dataset: CampusDataset, problem: World, strategy: OptimizationStrategy,
        time_limit_seconds: int,
    ) -> OptimizationSolution: ...

    def verify(self, dataset: CampusDataset, world: World) -> VerificationResult: ...
