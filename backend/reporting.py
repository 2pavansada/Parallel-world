"""Read-only reporting over campus-owned historical records."""

from typing import Annotated

from fastapi import APIRouter, Query, Request

from backend.errors import missing
from backend.service import with_analytics
from intelligence.explanations import explain
from shared.explanations import DecisionExplanation
from shared.models import Identifier, Scenario
from shared.reporting import ReportHistory, ReportQuery, ReportRun, ReportScenario, ReportSnapshot

router = APIRouter(prefix="/api/campus/{campus_id}/reports", tags=["Reports"])


@router.get("/decisions/{scenario_id}/{solution_id}")
def decisions(request: Request, campus_id: Identifier, scenario_id: Identifier, solution_id: Identifier) -> DecisionExplanation:
    repo = request.app.state.service.repository
    scenario = repo.scenario(scenario_id)
    if scenario.campus_id != campus_id:
        raise missing("Scenario")
    problem = repo.problem(scenario_id)
    solution = repo.solution(solution_id)
    if problem is None or solution.scenario_id != scenario_id or solution.problem_world_id != problem.id:
        raise missing("Solution")
    return explain(repo.campus(campus_id), repo.current(campus_id), scenario, problem, solution)


@router.get("/history")
def history(request: Request, campus_id: Identifier) -> ReportHistory:
    repo = request.app.state.service.repository
    campus = repo.campus(campus_id)
    with repo.transaction() as db:
        institution = db.execute(
            "SELECT json_extract(config, '$.institution') FROM builder_campuses WHERE campus_id = ?",
            (campus_id,),
        ).fetchone()
        scenarios = db.execute("""
            SELECT s.payload, w.id AS problem_id FROM scenarios s
            LEFT JOIN worlds w ON w.scenario_id = s.id AND w.world_type = 'problem'
            WHERE s.campus_id = ? ORDER BY s.rowid DESC
            """, (campus_id,)).fetchall()
        runs = {}
        for row in db.execute("""
            SELECT r.id, r.scenario_id, r.created_at,
                   json_extract(r.payload, '$.strategy') AS strategy,
                   json_extract(r.payload, '$.recovery_status') AS recovery
            FROM optimization_results r JOIN scenarios s ON s.id = r.scenario_id
            WHERE s.campus_id = ? ORDER BY r.created_at DESC, r.id DESC
            """, (campus_id,)):
            runs.setdefault(row["scenario_id"], []).append(
                ReportRun(id=row["id"], created_at=row["created_at"],
                          strategy=row["strategy"], recovery=row["recovery"])
            )
        entries = []
        for row in scenarios:
            scenario = Scenario.model_validate_json(row["payload"])
            entries.append(ReportScenario(id=scenario.id, name=scenario.name, created_at=scenario.created_at,
                                          simulated=row["problem_id"] is not None, runs=runs.get(scenario.id, ())))
    return ReportHistory(campus_id=campus_id, institution=institution[0] if institution else None,
                         departments=campus.departments, cohorts=campus.cohorts, faculty=campus.faculty,
                         scenarios=entries)


@router.get("/snapshot")
def snapshot(request: Request, campus_id: Identifier, query: Annotated[ReportQuery, Query()]) -> ReportSnapshot:
    repo = request.app.state.service.repository
    campus = repo.campus(campus_id)
    scenario = repo.scenario(query.scenario_id) if query.scenario_id else None
    if scenario and scenario.campus_id != campus_id:
        raise missing("Scenario")
    problem = repo.problem(scenario.id) if scenario else None
    solution = repo.solution(query.solution_id) if query.solution_id else None
    if solution:
        if not problem or solution.scenario_id != scenario.id or solution.problem_world_id != problem.id:
            raise missing("Solution")
        if solution.optimized_world:
            solution = solution.model_copy(update={"optimized_world": with_analytics(campus, solution.optimized_world)})
    return ReportSnapshot(current=with_analytics(campus, repo.current(campus_id)), scenario=scenario,
                          problem=with_analytics(campus, problem) if problem else None, solution=solution)

