import logging
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, Path, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from backend.builder import router as builder_router
from backend.config import Settings
from backend.database import Repository
from backend.errors import ServiceError
from backend.intelligence import Intelligence
from backend.jobs import Jobs
from backend.reporting import router as reports_router
from backend.service import BackendService
from intelligence.engine import CampusIntelligence
from shared import api_models as api
from shared.models import Identifier
from shared.movement import MovementQuery, MovementResponse

logger = logging.getLogger(__name__)
EntityId = Annotated[Identifier, Path()]
ERRORS = {status: {"model": api.ErrorResponse} for status in (400, 404, 409, 422, 500, 503)}


def create_app(settings: Settings | None = None, intelligence: Intelligence | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    repository = Repository(settings.database_path)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        repository.initialize()
        jobs = Jobs(settings.job_capacity, settings.job_history)
        app.state.service = BackendService(repository, jobs, intelligence)
        try:
            yield
        finally:
            jobs.close()

    app = FastAPI(title="PARALLEL WORLD", version="1.0.0", lifespan=lifespan, responses=ERRORS)
    app.add_middleware(
        CORSMiddleware, allow_origins=[settings.frontend_origin],
        allow_methods=["GET", "POST", "PUT"], allow_headers=["Content-Type"],
    )

    def error_response(status: int, detail: api.ErrorDetail) -> JSONResponse:
        body = api.ErrorResponse(error=detail)
        return JSONResponse(status_code=status, content=body.model_dump(mode="json"))

    @app.exception_handler(ServiceError)
    async def service_error(request: Request, exc: ServiceError):
        return error_response(exc.status, exc.detail)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, exc: RequestValidationError):
        issues = [
            {"location": list(item["loc"]), "type": item["type"], "message": item["msg"]}
            for item in exc.errors()
        ]
        return error_response(422, api.ErrorDetail(
            code="VALIDATION_ERROR", message="Request validation failed.", details={"issues": issues},
        ))

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException):
        response = error_response(exc.status_code, api.ErrorDetail(
            code="ENTITY_NOT_FOUND" if exc.status_code == 404 else "HTTP_ERROR",
            message="The requested endpoint was not found." if exc.status_code == 404 else "The HTTP request failed.",
        ))
        response.headers.update(exc.headers or {})
        return response

    @app.exception_handler(Exception)
    async def unexpected(request: Request, exc: Exception):
        logger.error("Unhandled backend error", exc_info=exc)
        return error_response(500, api.ErrorDetail(
            code="INTERNAL_ERROR", message="The backend could not complete the request.",
        ))

    def service(request: Request) -> BackendService:
        return request.app.state.service

    @app.get("/api/health")
    def health() -> api.HealthResponse:
        return api.HealthResponse(version=app.version)

    @app.post("/api/campus/generate", status_code=201)
    def generate_campus(request: Request, body: api.GenerateCampusRequest) -> api.GenerateCampusResponse:
        return service(request).generate(body)

    @app.get("/api/campus/{campus_id}/layout")
    def campus_layout(request: Request, campus_id: EntityId) -> api.CampusLayoutResponse:
        return service(request).layout(campus_id)

    @app.get("/api/campus/{campus_id}/summary")
    def campus_summary(request: Request, campus_id: EntityId) -> api.CampusSummaryResponse:
        return service(request).summary(campus_id)

    @app.get("/api/campus/{campus_id}/current")
    def current_world(request: Request, campus_id: EntityId) -> api.CurrentWorldResponse:
        return service(request).current(campus_id)

    @app.post("/api/scenarios/parse")
    def parse_scenario(request: Request, body: api.ParseScenarioRequest) -> api.ParseScenarioResponse:
        return service(request).parse(body)

    @app.post("/api/scenarios", status_code=201)
    def confirm_scenario(request: Request, body: api.ConfirmScenarioRequest) -> api.ConfirmScenarioResponse:
        return service(request).confirm(body)

    @app.post("/api/scenarios/{scenario_id}/simulate", status_code=201)
    def simulate_scenario(
        request: Request, scenario_id: EntityId, body: api.SimulateScenarioRequest,
    ) -> api.SimulateScenarioResponse:
        return service(request).simulate(scenario_id)

    @app.post("/api/jobs/optimize", status_code=202)
    def start_optimization(request: Request, body: api.StartOptimizationRequest) -> api.StartOptimizationResponse:
        return service(request).optimize(body)

    @app.get("/api/jobs/{job_id}")
    def job_status(request: Request, job_id: EntityId) -> api.JobStatusResponse:
        return service(request).jobs.get(job_id)

    @app.get("/api/solutions/{solution_id}")
    def get_solution(request: Request, solution_id: EntityId) -> api.OptimizationSolutionResponse:
        return service(request).solution(solution_id)

    @app.get("/api/scenarios/{scenario_id}/comparison")
    def compare_worlds(
        request: Request, scenario_id: EntityId, query: Annotated[api.ComparisonQuery, Query()],
    ) -> api.WorldComparison:
        return service(request).compare(scenario_id, query)

    @app.get("/api/worlds/{world_id}/timetable")
    def timetable(
        request: Request, world_id: EntityId, query: Annotated[api.TimetableQuery, Query()],
    ) -> api.TimetableResponse:
        return service(request).timetable(world_id, query)

    @app.get("/api/worlds/{world_id}/movement")
    def movement(
        request: Request, world_id: EntityId, query: Annotated[MovementQuery, Query()],
    ) -> MovementResponse:
        return service(request).movement(world_id, query)

    app.include_router(builder_router)
    app.include_router(reports_router)
    return app


def create_default_app(settings: Settings | None = None) -> FastAPI:
    return create_app(settings, intelligence=CampusIntelligence())


app = create_default_app()
