import asyncio
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from threading import Barrier, Event
from time import monotonic
from uuid import uuid4

import httpx
import pytest

from backend.config import Settings
from backend.database import Repository
from backend.jobs import Jobs
from backend.main import create_app, create_default_app
from shared.models import (
    CampusDataset, CampusGenerationConfig, JobStatus, OptimizationSolution, Scenario,
    VerificationResult, World,
)


class IllustrativeEngine:
    """Explicit test double backed by the approved illustrative fixtures."""

    optimization_available = True

    def __init__(self, sample):
        self.sample = sample
        self.simulations = 0
        self.fail_optimization = False
        self.infeasible = False

    def generate(self, config):
        data = self.sample("campus")
        campus_id = str(uuid4())
        data["campus"].update(id=campus_id, name=config.name, seed=config.seed)
        for session in data["sessions"]:
            session["campus_id"] = campus_id
        dataset = CampusDataset.model_validate(data)
        current = self.sample("world")
        current.update(
            id=str(uuid4()), campus_id=campus_id, scenario_id=None, parent_world_id=None,
            world_type="current", events=[], resource_effects=[], affected_session_ids=[],
            unresolved_session_ids=[], conflicts=[], assignments=data["baseline_assignments"],
        )
        current["metrics"].update(
            scheduled_sessions=2, unscheduled_sessions=0, affected_sessions=0,
            conflict_count=0, room_utilization_percent=25,
        )
        return dataset, World.model_validate(current)

    def parse(self, dataset, statement):
        from shared.api_models import ParseScenarioResponse

        return ParseScenarioResponse(
            status="parsed", events=self.sample("scenario")["events"], clarification=None,
        )

    def simulate(self, dataset, current, scenario):
        self.simulations += 1
        data = self.sample("world")
        data.update(
            id=str(uuid4()), campus_id=dataset.campus.id, scenario_id=scenario.id,
            parent_world_id=current.id, events=scenario.events,
        )
        return World.model_validate(data)

    def optimize(self, dataset, problem, strategy, time_limit_seconds):
        if self.fail_optimization:
            raise RuntimeError("private test diagnostic")
        data = self.sample("solution")
        data.update(solution_id=str(uuid4()), scenario_id=problem.scenario_id, problem_world_id=problem.id)
        if self.infeasible:
            data.update(solver_status="infeasible", recovery_status="unavailable",
                        optimized_world=None, verification=None)
        else:
            data["optimized_world"].update(
                id=str(uuid4()), campus_id=dataset.campus.id, scenario_id=problem.scenario_id,
                parent_world_id=problem.id,
            )
        return OptimizationSolution.model_validate(data)

    def verify(self, dataset, world):
        return VerificationResult(
            passed=True, hard_violations=0, unscheduled_sessions=len(world.unresolved_session_ids),
            unresolved_session_ids=world.unresolved_session_ids, violations=(),
        )


@pytest.fixture
def config():
    directory = Path(".pytest_cache") / "backend-tests"
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{uuid4()}.db"
    yield Settings(database_path=path)
    path.unlink(missing_ok=True)


async def poll(client, submitted, timeout=5):
    assert submitted.status_code == 202
    job_url = f'/api/jobs/{submitted.json()["job_id"]}'
    deadline = monotonic() + timeout
    while monotonic() < deadline:
        response = await client.get(job_url)
        assert response.status_code == 200
        job = response.json()
        if job["status"] in {"completed", "failed"}:
            return job
        await asyncio.sleep(0.01)
    pytest.fail("Optimization job did not finish")


def request_session(app, exercise):
    async def run():
        async with app.router.lifespan_context(app):
            transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                await asyncio.wait_for(exercise(client), timeout=15)

    asyncio.run(run())


def test_health_validation_cors_and_service_unavailable(config, sample):
    app = create_app(config)
    dataset, current = IllustrativeEngine(sample).generate(CampusGenerationConfig())
    repo = Repository(config.database_path)
    repo.initialize()
    repo.save_campus(dataset, current)

    async def exercise(client):
        response = await client.get("/api/health", headers={"Origin": config.frontend_origin})
        assert response.json()["status"] == "ok"
        assert response.headers["access-control-allow-origin"] == config.frontend_origin
        assert "access-control-allow-origin" not in (
            await client.get("/api/health", headers={"Origin": "https://untrusted.example"})
        ).headers
        invalid = await client.post("/api/campus/generate", json={"seed": "bad"})
        assert invalid.status_code == 422
        assert invalid.json()["error"]["code"] == "VALIDATION_ERROR"
        unavailable = await client.post("/api/campus/generate", json={})
        assert unavailable.status_code == 503
        assert unavailable.json()["error"]["code"] == "INTELLIGENCE_UNAVAILABLE"
        parsed = await client.post("/api/scenarios/parse", json={
            "campus_id": dataset.campus.id, "statement": "Close the lab",
        })
        assert parsed.status_code == 503
        confirmed = await client.post("/api/scenarios", json={
            "campus_id": dataset.campus.id, "name": "Closure", "events": sample("scenario")["events"],
        })
        assert confirmed.status_code == 201
        scenario_id = confirmed.json()["scenario_id"]
        assert (await client.post(f"/api/scenarios/{scenario_id}/simulate", json={})).status_code == 503
        missing = await client.get("/api/campus/missing/current")
        assert missing.status_code == 404
        assert missing.json()["error"]["code"] == "ENTITY_NOT_FOUND"

    request_session(app, exercise)


def test_backend_workflow_with_injected_engine(config, sample):
    engine = IllustrativeEngine(sample)
    app = create_app(config, engine)
    persisted = []

    async def exercise(client):
        generated = await client.post("/api/campus/generate", json={"seed": 7})
        assert generated.status_code == 201, generated.text
        campus_id = generated.json()["campus_id"]
        campus_url = f"/api/campus/{campus_id}"
        assert (await client.get(campus_url + "/layout")).json()["floors"]
        assert (await client.get(campus_url + "/summary")).json()["room_count"] == 2
        baseline = (await client.get(campus_url + "/current")).json()
        parsed = await client.post("/api/scenarios/parse", json={"campus_id": campus_id, "statement": "Close lab"})
        assert parsed.status_code == 200
        confirm_body = {"campus_id": campus_id, "name": "Lab closure", "events": parsed.json()["events"]}
        bad = {**confirm_body, "events": [{**confirm_body["events"][0], "target_id": "unknown"}]}
        assert (await client.post("/api/scenarios", json=bad)).status_code == 422
        confirmed = await client.post("/api/scenarios", json=confirm_body)
        assert confirmed.status_code == 201, confirmed.text
        scenario_id = confirmed.json()["scenario_id"]
        prefix = f"/api/scenarios/{scenario_id}"
        assert (await client.get(prefix + "/comparison")).status_code == 409
        first = await client.post(prefix + "/simulate", json={})
        again = await client.post(prefix + "/simulate", json={})
        assert first.status_code == again.status_code == 201
        assert first.json() == again.json()
        assert engine.simulations == 1
        problem = first.json()
        before = (await client.get(prefix + "/comparison")).json()
        assert before["optimized_world_id"] is None
        assert before["problem_metrics"]["affected_sessions"] == 1
        payload = {"scenario_id": scenario_id, "problem_world_id": problem["id"]}
        assert (await client.post("/api/jobs/optimize", json={
            **payload, "problem_world_id": baseline["id"],
        })).status_code == 409
        job = await poll(client, await client.post("/api/jobs/optimize", json=payload))
        assert job["status"] == "completed", job
        solution_id = job["solution_id"]
        persisted.append(solution_id)
        solution = (await client.get(f"/api/solutions/{solution_id}")).json()
        assert solution["recovery_status"] == "complete"
        optimized = solution["optimized_world"]
        assert optimized["affected_session_ids"] == problem["affected_session_ids"]
        comparison = (await client.get(prefix + "/comparison")).json()
        assert comparison["optimized_world_id"] == optimized["id"]
        url = f'/api/worlds/{optimized["id"]}/timetable'
        rows = await client.get(url, params={"room_id": "room-a-104"})
        assert rows.status_code == 200, rows.text
        assert len(rows.json()["rows"]) == 1
        assert rows.json()["rows"][0]["assignment"]["slot_id"] == "monday-3"
        assert (await client.get(url, params={"bad_filter": "x"})).status_code == 422
        assert (await client.get(campus_url + "/current")).json() == baseline

        engine.infeasible = True
        unavailable = await poll(client, await client.post("/api/jobs/optimize", json=payload))
        assert unavailable["status"] == "completed"
        latest = (await client.get(prefix + "/comparison")).json()
        assert latest["verification_status"] == "unavailable"
        assert latest["optimized_world_id"] is None
        selected = (await client.get(prefix + "/comparison", params={"solution_id": solution_id})).json()
        assert selected["verification_status"] == "complete"

        engine.fail_optimization = True
        failure = await poll(client, await client.post("/api/jobs/optimize", json=payload))
        assert failure["status"] == "failed"
        assert failure["error"]["code"] == "OPTIMIZATION_FAILED"
        assert "private" not in failure["error"]["message"]

    request_session(app, exercise)
    restarted = create_app(config)

    async def read_after_restart(client):
        response = await client.get(f"/api/solutions/{persisted[0]}")
        assert response.json()["recovery_status"] == "complete"

    request_session(restarted, read_after_restart)


def test_repository_isolation_immutability_and_rollback(config, sample):
    repo = Repository(config.database_path)
    repo.initialize()
    repo.initialize()
    engine = IllustrativeEngine(sample)
    first, current = engine.generate(CampusGenerationConfig())
    second, other = engine.generate(CampusGenerationConfig())
    repo.save_campus(first, current)
    repo.save_campus(second, other)
    assert repo.campus(first.campus.id).rooms == repo.campus(second.campus.id).rooms
    with repo.transaction() as db:
        assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert "assignments" not in json.loads(db.execute(
            "SELECT payload FROM worlds WHERE id = ?", (current.id,)
        ).fetchone()[0])
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        with repo.transaction(write=True) as db:
            db.execute(
                "INSERT INTO scenarios VALUES (?, ?, ?)", ("scenario", first.campus.id, "{}"),
            )
            db.execute(
                "INSERT INTO worlds VALUES (?, ?, ?, ?, ?, ?)",
                ("cross-campus", first.campus.id, "scenario", other.id, "problem", "{}"),
            )
    with pytest.raises(sqlite3.IntegrityError, match="immutable"):
        with repo.transaction(write=True) as db:
            db.execute("UPDATE assignments SET room_id = 'new' WHERE world_id = ?", (current.id,))
    with pytest.raises(sqlite3.IntegrityError, match="immutable"):
        with repo.transaction(write=True) as db:
            db.execute("DELETE FROM worlds WHERE id = ?", (current.id,))
    third, third_world = engine.generate(CampusGenerationConfig())
    with pytest.raises(sqlite3.IntegrityError):
        repo.save_campus(third, third_world.model_copy(update={"id": current.id}))
    with repo.transaction() as db:
        assert db.execute("SELECT COUNT(*) FROM campuses").fetchone()[0] == 2
        assert db.execute("SELECT COUNT(*) FROM assignments").fetchone()[0] == 4


def test_jobs_capacity_and_state_transitions():
    from backend.errors import ServiceError

    started, release = Event(), Event()
    jobs = Jobs(capacity=2, history=2)

    def block():
        started.set()
        assert release.wait(5)
        return "solution-1"

    try:
        running = jobs.submit(block)
        assert started.wait(5)
        queued = jobs.submit(lambda: "solution-2")
        assert jobs.get(running).status == JobStatus.RUNNING
        assert jobs.get(queued).status == JobStatus.QUEUED
        with pytest.raises(ServiceError, match="queue is full"):
            jobs.submit(lambda: "solution-3")
    finally:
        release.set()
        jobs.close()
    assert jobs.get(running).solution_id == "solution-1"
    assert jobs.get(queued).solution_id == "solution-2"


def test_concurrent_simulation_writes_reuse_one_snapshot(config, sample):
    repo = Repository(config.database_path)
    repo.initialize()
    engine = IllustrativeEngine(sample)
    campus, current = engine.generate(CampusGenerationConfig())
    repo.save_campus(campus, current)
    scenario = Scenario.model_validate({
        **sample("scenario"), "campus_id": campus.campus.id, "created_at": datetime.now(UTC),
    })
    repo.save_scenario(scenario)
    assert repo.scenario(scenario.id) == scenario
    problem = engine.simulate(campus, current, scenario)
    barrier = Barrier(2, timeout=5)

    def persist(world):
        barrier.wait()
        return repo.save_problem(world)

    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(persist, problem)
        second = executor.submit(persist, problem.model_copy(update={"id": "other-problem"}))
        assert first.result(timeout=10) == second.result(timeout=10) == repo.problem(scenario.id)


def test_openapi_matches_registered_routes(config):
    from shared.export_schemas import DEFAULT_OUTPUT, schema_text

    schema = create_app(config).openapi()
    assert len(schema["paths"]) == 25
    assert "/api/campus/{campus_id}/reports/decisions/{scenario_id}/{solution_id}" in schema["paths"]
    assert DEFAULT_OUTPUT.with_name("api-contract.json").read_text(encoding="utf-8") == schema_text(schema)
    response = schema["paths"]["/api/campus/generate"]["post"]["responses"]
    assert response["503"]["content"]["application/json"]["schema"]["$ref"].endswith("/ErrorResponse")


def test_default_api_runs_real_intelligence_and_persists_worlds(config):
    app = create_default_app(config)
    scenario_ids = []

    async def exercise(client):
        generated = await client.post("/api/campus/generate", json={})
        assert generated.status_code == 201, generated.text
        campus_id = generated.json()["campus_id"]
        campus_url = f"/api/campus/{campus_id}"
        summary = (await client.get(campus_url + "/summary")).json()
        assert (summary["room_count"], summary["student_count"], summary["session_count"]) == (80, 1000, 240)
        layout = (await client.get(campus_url + "/layout")).json()
        assert len(layout["navigation_graph"]["nodes"]) == 188
        names_by_id = {department["id"]: department["name"] for department in layout["departments"]}
        assert len(names_by_id) == 4
        assert {building["department_id"] for building in layout["buildings"]} == names_by_id.keys()
        assert names_by_id["dept-cse"] == "Computer Science and Engineering"
        current = (await client.get(campus_url + "/current")).json()
        assert current["metrics"]["scheduled_sessions"] == 240
        movement_url = f'/api/worlds/{current["id"]}/movement'
        movement = (await client.get(movement_url)).json()
        assert movement["weekly"]["transitions"] == 160
        assert movement["weekly"]["student_distance_m"] == current["metrics"]["estimated_walking_distance_m"]
        filtered = await client.get(movement_url, params={"cohort_id": "cohort-cse-y1", "day": "monday"})
        assert filtered.status_code == 200
        assert filtered.json()["transitions"]
        assert all(row["day"] == "monday" and row["cohort_id"] == "cohort-cse-y1"
                   for row in filtered.json()["transitions"])
        assert (await client.get(movement_url, params={"day": "sunday"})).status_code == 422
        assert (await client.get(movement_url, params={"cohort_id": "unknown"})).status_code == 404
        parsed = await client.post("/api/scenarios/parse", json={
            "campus_id": campus_id, "statement": "Close floor 2 of building B on Tuesday and Wednesday.",
        })
        assert parsed.status_code == 200, parsed.text
        assert parsed.json()["status"] == "parsed"
        confirmed = await client.post("/api/scenarios", json={
            "campus_id": campus_id, "name": "Floor closure", "events": parsed.json()["events"],
        })
        assert confirmed.status_code == 201, confirmed.text
        scenario_id = confirmed.json()["scenario_id"]
        scenario_ids.append(scenario_id)
        url = f"/api/scenarios/{scenario_id}/simulate"
        result = await client.post(url, json={})
        assert result.status_code == 201, result.text
        problem = result.json()
        assert problem["affected_session_ids"]
        assert problem["affected_session_ids"] == problem["unresolved_session_ids"]
        assert (await client.post(url, json={})).json() == problem
        assert (await client.get(campus_url + "/current")).json() == current
        timetable = await client.get(f'/api/worlds/{problem["id"]}/timetable')
        assert timetable.status_code == 200, timetable.text
        assert len(timetable.json()["rows"]) == 240
    request_session(app, exercise)

    async def after_restart(client):
        comparison = await client.get(f"/api/scenarios/{scenario_ids[0]}/comparison")
        assert comparison.status_code == 200
        assert comparison.json()["problem_metrics"]["affected_sessions"] > 0
        assert comparison.json()["optimized_world_id"] is None

    request_session(create_default_app(config), after_restart)


@pytest.mark.parametrize(("solver_available", "strategy"), [
    (False, "minimize_disruption"), (True, "minimize_disruption"), (True, "minimize_walking"), (True, "balance_utilization"),
])
def test_default_api_optimization(config, solver_available, strategy, monkeypatch):
    import intelligence.engine as engine_module

    if solver_available:
        pytest.importorskip("ortools.sat.python.cp_model")
    else:
        def missing_solver(name):
            raise ModuleNotFoundError(name)

        monkeypatch.setattr(engine_module, "import_module", missing_solver)

    outcome = {}

    async def exercise(client):
        generated = await client.post("/api/campus/generate", json={})
        assert generated.status_code == 201
        campus_id = generated.json()["campus_id"]
        parsed = await client.post("/api/scenarios/parse", json={
            "campus_id": campus_id, "statement": "Close room A-101 on Monday during periods 1 to 3.",
        })
        assert parsed.status_code == 200
        confirmed = await client.post("/api/scenarios", json={
            "campus_id": campus_id, "name": "Room closure", "events": parsed.json()["events"],
        })
        assert confirmed.status_code == 201
        scenario_id = confirmed.json()["scenario_id"]
        simulated = await client.post(f"/api/scenarios/{scenario_id}/simulate", json={})
        assert simulated.status_code == 201
        problem = simulated.json()
        assert problem["metrics"]["scheduled_sessions"] == 239
        body = {"scenario_id": scenario_id, "problem_world_id": problem["id"], "time_limit_seconds": 5, "strategy": strategy}
        unsupported = await client.post("/api/jobs/optimize", json={**body, "strategy": "invalid"})
        assert unsupported.status_code == 422
        posted = await client.post("/api/jobs/optimize", json=body)
        if not solver_available:
            assert posted.status_code == 503
            assert posted.json()["error"]["code"] == "OPTIMIZATION_UNAVAILABLE"
            return
        job = await poll(client, posted, timeout=9)
        assert job["status"] == "completed", job
        solution_id = job["solution_id"]
        stored = await client.get(f"/api/solutions/{solution_id}")
        assert stored.status_code == 200
        solution = stored.json()
        assert solution["strategy"] == strategy
        assert solution["verification"]["passed"] and solution["recovery_status"] == "complete"
        optimized = solution["optimized_world"]
        assert optimized["affected_session_ids"] == problem["affected_session_ids"]
        assert optimized["metrics"]["scheduled_sessions"] == 240
        movement = (await client.get(f'/api/worlds/{optimized["id"]}/movement')).json()
        assert movement["weekly"]["student_distance_m"] == optimized["metrics"]["estimated_walking_distance_m"]
        assert movement["scheduled_sessions"] == 240
        if strategy == "balance_utilization":
            usage = optimized["metrics"]["resources"]
            assert len(usage["rooms"]) == 80
            assert usage["available_room_periods"] == 2397
            assert usage["occupied_room_periods"] == 272
            assert usage["unused_seat_periods"] == solution["objective_value"]
            assert solution["solver_status"] == "feasible"
        if strategy == "minimize_walking":
            assert solution["objective_value"] == movement["weekly"]["student_distance_m"]
            assert solution["solver_status"] == "feasible"
        timetable = await client.get(f'/api/worlds/{optimized["id"]}/timetable')
        assert timetable.status_code == 200 and len(timetable.json()["rows"]) == 240
        compared = await client.get(f"/api/scenarios/{scenario_id}/comparison")
        assert compared.status_code == 200 and compared.json()["verification_status"] == "complete"
        outcome.update(solution_id=solution_id, scenario_id=scenario_id, solution=solution)

    request_session(create_default_app(config), exercise)
    if solver_available:
        async def after_restart(client):
            stored = await client.get(f'/api/solutions/{outcome["solution_id"]}')
            assert stored.status_code == 200 and stored.json() == outcome["solution"]
            compared = await client.get(f'/api/scenarios/{outcome["scenario_id"]}/comparison')
            assert compared.json()["solution_id"] == outcome["solution_id"]

        request_session(create_default_app(config), after_restart)
