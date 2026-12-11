import pytest

from backend.main import create_default_app
from test_backend import config, poll, request_session
from test_builder import settings


def test_saved_reports_are_scoped_and_preserve_history(config):
    pytest.importorskip("ortools")

    async def exercise(client):
        demo = (await client.post("/api/campus/generate", json={})).json()["campus_id"]
        custom = settings()
        draft = (await client.post("/api/builder/drafts", json=custom)).json()["id"]
        generated = await client.post(f"/api/builder/drafts/{draft}/generate", json=custom)
        assert generated.status_code == 201, generated.text
        campus = generated.json()["id"]
        prefix = f"/api/campus/{campus}/reports"
        before = (await client.get(f"/api/campus/{campus}/current")).json()

        async def simulate(statement):
            answer = await client.post("/api/scenarios/parse", json={"campus_id": campus, "statement": statement})
            assert answer.json()["status"] == "parsed", answer.text
            created = await client.post("/api/scenarios", json={
                "campus_id": campus, "name": statement, "original_statement": statement,
                "events": answer.json()["events"],
            })
            scenario = created.json()["scenario_id"]
            return scenario, (await client.post(f"/api/scenarios/{scenario}/simulate", json={})).json()

        async def solve(scenario, world, strategy):
            response = await client.post("/api/jobs/optimize", json={
                "scenario_id": scenario, "problem_world_id": world["id"], "strategy": strategy, "time_limit_seconds": 3,
            })
            return (await poll(client, response, timeout=6))["solution_id"]

        partial, problem = await simulate(
            "Close room IN-3 for the entire academic week; close room TE-3 for the entire academic week")
        no_solution = (await client.get(prefix + "/snapshot", params={"scenario_id": partial})).json()
        assert no_solution["problem"] == problem and no_solution["solution"] is None
        old = await solve(partial, problem, "minimize_disruption")
        new = await solve(partial, problem, "balance_utilization")
        unavailable, closed = await simulate("Close all academic buildings for the entire academic week.")
        failed = await solve(unavailable, closed, "minimize_disruption")

        history = (await client.get(prefix + "/history")).json()
        assert history["institution"] == "SYNORA"
        assert [x["id"] for x in history["scenarios"]] == [unavailable, partial]
        assert [x["id"] for x in history["scenarios"][1]["runs"]] == [new, old]
        payload = (await client.get(prefix + "/snapshot", params={"scenario_id": partial, "solution_id": old})).json()
        result = payload["solution"]
        assert result["solution_id"] == old and result["recovery_status"] == "partial"
        assert result["verification"]["passed"] and result["verification"]["unscheduled_sessions"] == 2
        optimized = result["optimized_world"]
        metrics = optimized["metrics"]
        assert metrics["resources"]["occupied_room_periods"] == 9
        compare = (await client.get(f"/api/scenarios/{partial}/comparison", params={"solution_id": old})).json()
        assert compare["optimized_metrics"] == metrics
        movement = (await client.get(f'/api/worlds/{optimized["id"]}/movement')).json()
        assert movement["weekly"]["student_distance_m"] == metrics["estimated_walking_distance_m"]
        assert movement["required_sessions"] == 11 and movement["scheduled_sessions"] == 9
        failure = (await client.get(prefix + "/snapshot", params={"scenario_id": unavailable, "solution_id": failed})).json()["solution"]
        assert failure["solver_status"] == "infeasible" and failure["recovery_status"] == "unavailable"
        assert failure["verification"] is None and failure["optimized_world"] is None

        other = f"/api/campus/{demo}/reports"
        assert (await client.get(other + "/history")).json()["scenarios"] == []
        assert (await client.get(other + "/snapshot", params={"scenario_id": partial, "solution_id": old})).status_code == 404
        assert (await client.get(prefix + "/snapshot", params={"scenario_id": unavailable, "solution_id": old})).status_code == 404
        assert payload["current"] == before == (await client.get(f"/api/campus/{campus}/current")).json()

    request_session(create_default_app(config), exercise)

