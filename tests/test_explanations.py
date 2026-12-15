from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.config import Settings
from backend.database import Repository
from backend.main import create_default_app
from demos.pscmr_relocation import CAMPUS_ID, install
from intelligence.engine import CampusIntelligence
from intelligence.explanations import explain
from shared.models import OptimizationStrategy, Scenario


@pytest.fixture(scope="module")
def demo(tmp_path_factory):
    path = tmp_path_factory.mktemp("decision-tests") / "demo.db"
    install(path)
    repo = Repository(path)
    return path, repo.campus(CAMPUS_ID), repo.current(CAMPUS_ID)


@pytest.mark.parametrize(("statement", "kind", "room", "status", "slot"), [
    ("Close room TE-101 on Friday during period 5.", "room_closure", "TE-105", "complete", "friday-5"),
    ("Close floor 1 of Building A on Friday during period 5.", "floor_closure", None, "complete", None),
    ("Close building A on Friday during period 5.", "building_closure", None, "complete", None),
    ("Make faculty-CSE-002 unavailable on Friday during period 5.", "faculty_absence", None, "complete", None),
    ("Reduce room TE-101 capacity to 20 on Friday during period 5.", "capacity_reduction", "TE-105", "complete", "friday-5"),
    ("Make faculty-CSE-002 unavailable for the entire academic week.", "faculty_absence", None, "partial", None),
    ("Close building A for the entire academic week.", "building_closure", None, "unavailable", None),
])
def test_saved_assignment_evidence(demo, statement, kind, room, status, slot):
    pytest.importorskip("ortools.sat.python.cp_model")
    _, campus, current = demo
    engine, scenario, problem = simulate(campus, current, statement)
    result = engine.optimize(campus, problem, OptimizationStrategy.MINIMIZE_DISRUPTION, 5)
    before = tuple(item.model_dump_json() for item in (campus, current, problem, result))
    evidence = explain(campus, current, scenario, problem, result)
    assert tuple(item.model_dump_json() for item in (campus, current, problem, result)) == before
    assert evidence.recovery_status == status and evidence.events[0].kind == kind
    decision = next(d for d in evidence.decisions if d.subject == "Programming")
    assert decision.triggers[0].event_ids == (evidence.events[0].id,)
    assert decision.original.room == "TE-101"
    if status == "complete":
        assert evidence.verification.passed and all(c.satisfied for c in decision.constraints)
        assert decision.optimized is not None
        actual = next(a for a in result.optimized_world.assignments if a.session_id == decision.session_id)
        assert (actual.slot_id == "friday-5") == (slot == "friday-5")
    else:
        assert decision.optimized is None and decision.status == "unresolved"
        assert all(m.change is None for m in evidence.measures)
        expected = "all suitable classrooms" if kind == "building_closure" else "No qualified faculty member is available"
        assert any(expected in reason for reason in decision.reasons)
    if room:
        assert decision.optimized.room == room
        alternatives = {item.room: item for item in decision.alternatives}
        assert alternatives["TE-104"].status == "feasible"
        assert any("unique classroom-specific" in reason for reason in decision.reasons)
        assert any(c.constraint == "Seating capacity" for c in alternatives["TE-102"].blockers)
        assert alternatives["TE-101"].status == ("unavailable" if kind == "room_closure" else "ineligible")


def simulate(campus, current, statement):
    engine = CampusIntelligence()
    parsed = engine.parse(campus, statement)
    assert parsed.status == "parsed", parsed.clarification
    scenario = Scenario(id="decision-test", campus_id=CAMPUS_ID, name=statement, events=parsed.events,
                        original_statement=statement, status="confirmed", created_at=datetime.now(UTC))
    return engine, scenario, engine.simulate(campus, current, scenario)


@pytest.mark.parametrize("strategy", [OptimizationStrategy.MINIMIZE_WALKING, OptimizationStrategy.BALANCE_UTILIZATION])
def test_strategy_measures(demo, strategy):
    pytest.importorskip("ortools.sat.python.cp_model")
    _, campus, current = demo
    engine, scenario, problem = simulate(campus, current, "Close room TE-101 on Friday during period 5.")
    solution = engine.optimize(campus, problem, strategy, 5)
    data = explain(campus, current, scenario, problem, solution)
    assert data.strategy == strategy and data.verification.passed
    assert data.measures[0].current == 240 and data.measures[0].change_percent is not None
    assert all(any(route.world == "Optimized" for route in d.routes) for d in data.decisions)
    assert data.measures[1].current == data.measures[1].optimized == 75
    assert data.measures[2].change == 0


def test_unreachable_graph_routes_suppress_walking_delta(demo):
    pytest.importorskip("ortools.sat.python.cp_model")
    _, campus, current = demo
    campus = campus.model_copy(update={"navigation_graph": campus.navigation_graph.model_copy(update={"edges": ()})})
    engine, scenario, problem = simulate(campus, current, "Close room TE-101 on Friday during period 5.")
    solution = engine.optimize(campus, problem, OptimizationStrategy.MINIMIZE_DISRUPTION, 5)
    data = explain(campus, current, scenario, problem, solution)
    walking = data.measures[0]
    assert walking.current is walking.optimized is walking.change is walking.change_percent is None
    assert all(r.status == "unreachable" and r.distance_m is None for r in data.decisions[0].routes)


def test_timeout_evidence_and_historical_api_scope(demo, tmp_path):
    _, campus, current = demo
    path = tmp_path / "history.db"
    install(path)
    repo = Repository(path)
    current = repo.current(CAMPUS_ID)
    engine, scenario, problem = simulate(campus, current, "Close room TE-101 on Friday during period 5.")
    timed_out = engine.optimize(campus, problem, OptimizationStrategy.MINIMIZE_DISRUPTION, 0)
    repo.save_scenario(scenario)
    repo.save_problem(problem)
    repo.save_solution(timed_out)
    old = path.read_bytes()
    route = f"/api/campus/{CAMPUS_ID}/reports/decisions/{scenario.id}/{timed_out.solution_id}"
    with TestClient(create_default_app(Settings(database_path=Path(path)))) as client:
        response = client.get(route)
        assert response.status_code == 200
        data = response.json()
        assert data["solver_status"] == "unknown" and data["verification"] is None
        assert any("time budget" in note for note in data["limitations"])
        assert data["decisions"][0]["optimized"] is None
        assert client.get(route.replace(CAMPUS_ID, "different-campus")).status_code == 404
        assert client.get(route.replace(scenario.id, "different-scenario")).status_code == 404
        assert client.get(route.replace(timed_out.solution_id, "different-run")).status_code == 404
    assert path.read_bytes() == old
