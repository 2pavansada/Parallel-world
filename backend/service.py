from datetime import UTC, datetime
from uuid import uuid4

from backend.database import Repository
from backend.errors import ServiceError, missing
from backend.intelligence import Intelligence
from backend.jobs import Jobs
from intelligence.movement import calculate_movement
from intelligence.optimization import SUPPORTED_STRATEGIES
from shared import api_models as api
from shared.models import (
    CampusDataset, CampusGenerationConfig, Scenario, ScenarioStatus, World, WorldType,
    validate_event_targets,
)
from shared.movement import MovementQuery, MovementResponse


def with_walking_distance(campus: CampusDataset, world: World) -> World:
    # Derive metrics at the API boundary so historical worlds need no migration.
    distance = calculate_movement(campus, world).weekly.student_distance_m
    return world.model_copy(update={"metrics": world.metrics.model_copy(update={
        "estimated_walking_distance_m": distance,
    })})


class BackendService:
    def __init__(self, repository: Repository, jobs: Jobs, intelligence: Intelligence | None):
        self.repository = repository
        self.jobs = jobs
        self.intelligence = intelligence

    def current(self, campus_id: str) -> World:
        return with_walking_distance(self.repository.campus(campus_id), self.repository.current(campus_id))

    def solution(self, solution_id: str) -> api.OptimizationSolutionResponse:
        solution = self.repository.solution(solution_id)
        world = solution.optimized_world
        if world is None:
            return solution
        return solution.model_copy(update={
            "optimized_world": with_walking_distance(self.repository.campus(world.campus_id), world),
        })

    def movement(self, world_id: str, query: MovementQuery) -> MovementResponse:
        world = self.repository.world(world_id)
        campus = self.repository.campus(world.campus_id)
        if query.cohort_id is not None and not any(cohort.id == query.cohort_id for cohort in campus.cohorts):
            raise missing("Cohort")
        return calculate_movement(campus, world, query)

    def _engine(self) -> Intelligence:
        if self.intelligence is None:
            raise ServiceError(503, "INTELLIGENCE_UNAVAILABLE", "The intelligence engine is not configured.")
        return self.intelligence

    def generate(self, body: api.GenerateCampusRequest) -> api.GenerateCampusResponse:
        engine = self._engine()
        dataset, current = engine.generate(CampusGenerationConfig(name=body.name, seed=body.seed))
        if (dataset.campus.name, dataset.campus.seed) != (body.name, body.seed):
            raise ValueError("Generated campus does not match the request")
        current.validate_against_campus(dataset)
        verification = engine.verify(dataset, current)
        if not verification.passed or verification.unscheduled_sessions or current.unresolved_session_ids:
            raise ServiceError(409, "BASELINE_VERIFICATION_FAILED", "The generated baseline failed verification.")
        self.repository.save_campus(dataset, current)
        return api.GenerateCampusResponse(
            campus_id=dataset.campus.id, current_world_id=current.id, seed=dataset.campus.seed,
            baseline_verified=True,
        )

    def layout(self, campus_id: str) -> api.CampusLayoutResponse:
        dataset = self.repository.campus(campus_id)
        return api.CampusLayoutResponse(
            campus_id=campus_id, coordinate_system=api.CoordinateSystem(),
            buildings=dataset.buildings, floors=dataset.floors, rooms=dataset.rooms,
            navigation_graph=dataset.navigation_graph,
        )

    def summary(self, campus_id: str) -> api.CampusSummaryResponse:
        dataset = self.repository.campus(campus_id)
        return api.CampusSummaryResponse(
            campus_id=campus_id, name=dataset.campus.name, building_count=len(dataset.buildings),
            floor_count=len(dataset.floors), room_count=len(dataset.rooms),
            student_count=sum(cohort.student_count for cohort in dataset.cohorts),
            department_count=len(dataset.departments), cohort_count=len(dataset.cohorts),
            faculty_count=len(dataset.faculty), weekly_slots=len(dataset.time_slots),
            session_count=len(dataset.sessions), synthetic_data=True,
        )

    def parse(self, body: api.ParseScenarioRequest) -> api.ParseScenarioResponse:
        dataset = self.repository.campus(body.campus_id)
        parsed = self._engine().parse(dataset, body.statement)
        validate_event_targets(parsed.events, dataset)
        return parsed

    def confirm(self, body: api.ConfirmScenarioRequest) -> api.ConfirmScenarioResponse:
        dataset = self.repository.campus(body.campus_id)
        try:
            body.validate_against_campus(dataset)
        except ValueError as exc:
            raise ServiceError(422, "INVALID_SCENARIO", str(exc)) from exc
        scenario = Scenario(
            id=str(uuid4()), **body.model_dump(), status=ScenarioStatus.CONFIRMED,
            created_at=datetime.now(UTC),
        )
        self.repository.save_scenario(scenario)
        return api.ConfirmScenarioResponse(scenario_id=scenario.id)

    def simulate(self, scenario_id: str) -> api.SimulateScenarioResponse:
        scenario = self.repository.scenario(scenario_id)
        existing = self.repository.problem(scenario_id)
        if existing is not None:
            return with_walking_distance(self.repository.campus(existing.campus_id), existing)
        if scenario.status != ScenarioStatus.CONFIRMED:
            raise ServiceError(409, "SCENARIO_NOT_CONFIRMED", "Confirm the scenario before simulation.")
        engine = self._engine()
        dataset = self.repository.campus(scenario.campus_id)
        current = self.repository.current(scenario.campus_id)
        problem = engine.simulate(dataset, current, scenario)
        problem.validate_against_campus(dataset)
        if problem.scenario_id != scenario_id or problem.events != scenario.events:
            raise ValueError("Problem World does not match the confirmed scenario")
        return with_walking_distance(dataset, self.repository.save_problem(problem))

    def optimize(self, body: api.StartOptimizationRequest) -> api.StartOptimizationResponse:
        scenario = self.repository.scenario(body.scenario_id)
        problem = self.repository.world(body.problem_world_id)
        if problem.world_type != WorldType.PROBLEM or problem.scenario_id != scenario.id:
            raise ServiceError(409, "INVALID_PROBLEM_WORLD", "Select the scenario's Problem World.")
        if body.strategy not in SUPPORTED_STRATEGIES:
            raise ServiceError(400, "UNSUPPORTED_STRATEGY", "Choose Minimize Disruption or Minimize Student Walking Distance.")
        engine = self._engine()
        if not engine.optimization_available:
            raise ServiceError(503, "OPTIMIZATION_UNAVAILABLE", "The optimization solver is unavailable.")
        dataset = self.repository.campus(problem.campus_id)

        def persist_result() -> str:
            solution = engine.optimize(dataset, problem, body.strategy, body.time_limit_seconds)
            if (
                solution.problem_world_id != problem.id or solution.scenario_id != scenario.id
                or solution.strategy != body.strategy
            ):
                raise ValueError("Optimization result does not match the request")
            optimized = solution.optimized_world
            if optimized is not None:
                optimized.validate_against_campus(dataset)
                optimized.validate_parent(problem)
                independent = engine.verify(dataset, optimized)
                if not independent.passed or (
                    set(independent.unresolved_session_ids) != set(optimized.unresolved_session_ids)
                ):
                    raise ValueError("Optimization result failed independent verification")
                solution = api.OptimizationSolutionResponse.model_validate({
                    **solution.model_dump(), "verification": independent,
                })
            self.repository.save_solution(solution)
            return solution.solution_id

        return api.StartOptimizationResponse(job_id=self.jobs.submit(persist_result))

    def compare(self, scenario_id: str, query: api.ComparisonQuery) -> api.WorldComparison:
        scenario = self.repository.scenario(scenario_id)
        if query.solution_id is None:
            solution = self.repository.latest_solution(scenario_id)
        else:
            solution = self.repository.solution(query.solution_id)
            if solution.scenario_id != scenario_id:
                raise ServiceError(409, "SOLUTION_SCENARIO_MISMATCH", "Select a solution for this scenario.")
        problem = (
            self.repository.world(solution.problem_world_id)
            if solution else self.repository.problem(scenario_id)
        )
        if problem is None:
            raise ServiceError(409, "PROBLEM_WORLD_REQUIRED", "Simulate the scenario before comparing worlds.")
        current = self.repository.world(problem.parent_world_id)
        optimized = solution.optimized_world if solution else None
        campus = self.repository.campus(problem.campus_id)
        return api.WorldComparison(
            scenario_id=scenario_id, solution_id=solution.solution_id if solution else None,
            current_world_id=current.id, problem_world_id=problem.id,
            optimized_world_id=optimized.id if optimized else None,
            current_metrics=with_walking_distance(campus, current).metrics,
            problem_metrics=with_walking_distance(campus, problem).metrics,
            optimized_metrics=with_walking_distance(campus, optimized).metrics if optimized else None,
            verification_status=solution.recovery_status if solution else None,
        )

    def timetable(self, world_id: str, query: api.TimetableQuery) -> api.TimetableResponse:
        world = self.repository.world(world_id)
        campus = self.repository.campus(world.campus_id)
        sessions = {session.id: session for session in campus.sessions}
        cohorts = {cohort.id: cohort for cohort in campus.cohorts}
        faculty = {person.id: person for person in campus.faculty}
        rooms = {room.id: room for room in campus.rooms}
        rows = []
        for assignment in world.assignments:
            session = sessions[assignment.session_id]
            cohort = cohorts[session.cohort_id]
            if (
                (query.department_id and query.department_id != cohort.department_id)
                or (query.cohort_id and query.cohort_id != cohort.id)
                or (query.faculty_id and query.faculty_id != assignment.faculty_id)
                or (query.room_id and query.room_id != assignment.room_id)
            ):
                continue
            rows.append(api.TimetableRow(
                session=session, assignment=assignment, department_id=cohort.department_id,
                cohort_name=cohort.name,
                assigned_faculty_name=faculty[assignment.faculty_id].name if assignment.faculty_id else None,
                room_code=rooms[assignment.room_id].room_code if assignment.room_id else None,
            ))
        return api.TimetableResponse(
            campus_id=campus.campus.id, world_id=world_id, time_slots=campus.time_slots, rows=rows,
        )
