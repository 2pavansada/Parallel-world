"""Staged CP-SAT timetable recovery and independent result verification."""

import logging
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from time import monotonic
from typing import TYPE_CHECKING
from uuid import uuid4

from intelligence.schedule import compute_metrics, detect_conflicts, occupied_slots
from intelligence.utilization import balance_rooms
from intelligence.walking import minimize_walking_rooms
from shared.models import (
    Assignment, CampusDataset, ConflictCategory, OptimizationSolution, OptimizationStrategy,
    RecoveryStatus, ResourceType, ScheduledAssignment, SolverStatus, UnscheduledAssignment,
    VerificationResult, World, WorldType,
)

if TYPE_CHECKING:
    from ortools.sat.python import cp_model

logger = logging.getLogger(__name__)
SOLVER_SEED = 2026
SUPPORTED_STRATEGIES = {OptimizationStrategy.MINIMIZE_DISRUPTION, OptimizationStrategy.MINIMIZE_WALKING,
                        OptimizationStrategy.BALANCE_UTILIZATION}


class BudgetExpired(Exception):
    """The bounded search has exhausted its time allowance."""


@dataclass(frozen=True)
class SearchResult:
    status: SolverStatus
    assignments: tuple[Assignment, ...] | None = None


def _objective_weights(session_count: int) -> tuple[int, int, int]:
    # At most two resource changes and one start change per session.
    start = 2 * session_count + 1
    unaffected = (session_count + 1) * start
    return (session_count + 1) * unaffected, unaffected, start


def _reserved_room_days(campus, affected):
    days = {slot.id: slot.day for slot in campus.time_slots}
    return {(a.room_id, days[a.slot_id]) for a in campus.baseline_assignments
            if isinstance(a, ScheduledAssignment) and a.session_id not in affected}


def _solve(
    campus: CampusDataset, problem: World, deadline: float, *, restricted: bool,
    hint: tuple[Assignment, ...],
) -> SearchResult:
    from ortools.sat.python import cp_model

    def check_time():
        if monotonic() >= deadline:
            raise BudgetExpired

    model = cp_model.CpModel()
    baseline = {a.session_id: a for a in campus.baseline_assignments}
    affected = set(problem.affected_session_ids)
    reserved_days = _reserved_room_days(campus, affected)
    hints = {a.session_id: a for a in hint}
    slots = {(slot.day, slot.period): slot for slot in campus.time_slots}
    effects = {(effect.resource_type, effect.resource_id, effect.slot_id): effect
               for effect in problem.resource_effects}
    faculty = {person.id: person for person in campus.faculty}
    available = {person.id: set(person.available_slot_ids) for person in campus.faculty}
    occupancy = defaultdict(list)
    workload = defaultdict(list)
    selected = {}
    scheduled_vars = []
    unaffected_changes = []
    start_changes = []
    field_changes = []
    shared_room_days = []

    def permits(kind, resource_id, slot_id, enrollment):
        effect = effects.get((kind, resource_id, slot_id))
        return effect is None or (
            not effect.unavailable and (effect.capacity_limit is None or effect.capacity_limit >= enrollment)
        )

    try:
        for session in campus.sessions:
            check_time()
            original = baseline[session.id]
            fixed = restricted and session.id not in affected and isinstance(original, ScheduledAssignment)
            hint_assignment = hints.get(session.id)
            session_options = []
            exact = None
            rooms = [room for room in campus.rooms if room.room_type == session.required_room_type
                     and room.capacity >= session.enrollment and (not fixed or room.id == original.room_id)]
            teachers = [person for person in campus.faculty if session.subject_code in person.qualifications
                        and (not fixed or person.id == original.faculty_id)]
            for start in campus.time_slots:
                check_time()
                if fixed and start.id != original.slot_id:
                    continue
                footprint = occupied_slots(slots, start, session.duration_periods)
                if not footprint:
                    continue
                slot_ids = tuple(slot.id for slot in footprint)
                eligible_teachers = [
                    person for person in teachers if all(
                        slot_id in available[person.id] and permits(ResourceType.FACULTY, person.id, slot_id, 0)
                        for slot_id in slot_ids
                    )
                ]
                if not eligible_teachers:
                    continue
                eligible_rooms = [
                    room for room in rooms if all(
                        permits(ResourceType.ROOM, room.id, slot_id, session.enrollment) for slot_id in slot_ids
                    )
                ]
                if not eligible_rooms:
                    continue

                # Factor room and instructor choices at a common start, avoiding their Cartesian product.
                active = model.new_bool_var("")
                room_vars = {room.id: model.new_bool_var("") for room in eligible_rooms}
                teacher_vars = {person.id: model.new_bool_var("") for person in eligible_teachers}
                model.add(sum(room_vars.values()) == active)
                model.add(sum(teacher_vars.values()) == active)
                session_options.append((start.id, active, room_vars, teacher_vars))

                for slot_id in slot_ids:
                    occupancy["cohort", session.cohort_id, slot_id].append(active)
                    for room_id, choice in room_vars.items():
                        occupancy["room", room_id, slot_id].append(choice)
                    for faculty_id, choice in teacher_vars.items():
                        occupancy["faculty", faculty_id, slot_id].append(choice)
                for faculty_id, choice in teacher_vars.items():
                    workload[faculty_id, start.day].append(session.duration_periods * choice)
                if isinstance(original, ScheduledAssignment):
                    field_changes.extend(choice for room_id, choice in room_vars.items()
                                         if room_id != original.room_id)
                    field_changes.extend(choice for teacher_id, choice in teacher_vars.items()
                                         if teacher_id != original.faculty_id)
                    if session.id in affected:
                        shared_room_days.extend(choice for room_id, choice in room_vars.items()
                                                if room_id != original.room_id and (room_id, start.day) in reserved_days)
                    if start.id != original.slot_id:
                        start_changes.append(active)
                    elif original.room_id in room_vars and original.faculty_id in teacher_vars:
                        exact = (room_vars[original.room_id], teacher_vars[original.faculty_id])
                if isinstance(hint_assignment, ScheduledAssignment) and start.id == hint_assignment.slot_id:
                    if hint_assignment.room_id in room_vars and hint_assignment.faculty_id in teacher_vars:
                        model.add_hint(active, 1)
                        model.add_hint(room_vars[hint_assignment.room_id], 1)
                        model.add_hint(teacher_vars[hint_assignment.faculty_id], 1)

            scheduled = model.new_bool_var("")
            model.add(sum(option[1] for option in session_options) == scheduled)
            if fixed:
                model.add(scheduled == 1)
            if isinstance(original, ScheduledAssignment) and session.id not in affected:
                if exact is None:
                    unaffected_changes.append(1)
                else:
                    unchanged = model.new_bool_var("")
                    model.add_multiplication_equality(unchanged, exact)
                    unaffected_changes.append(1 - unchanged)
            selected[session.id] = session_options
            scheduled_vars.append(scheduled)

        for choices in occupancy.values():
            check_time()
            if len(choices) > 1:
                model.add_at_most_one(choices)
        for (faculty_id, _), choices in workload.items():
            check_time()
            model.add(sum(choices) <= faculty[faculty_id].max_daily_periods)

        count = len(campus.sessions)
        primary_weight, secondary_weight, start_weight = _objective_weights(count)
        # Exclude all-unscheduled outcomes, which the contract defines as unusable.
        model.add(sum(scheduled_vars) >= 1)
        disruption_cost = (
            (count - sum(scheduled_vars)) * primary_weight
            + sum(unaffected_changes) * secondary_weight
            + sum(start_changes) * start_weight
            + sum(field_changes)
        )
        # Break equally disruptive relocations in favor of spare rooms for that day.
        model.minimize(disruption_cost * (len(affected) + 1) + sum(shared_room_days))
        check_time()
    except BudgetExpired:
        return SearchResult(SolverStatus.UNKNOWN)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = max(0.0, deadline - monotonic())
    solver.parameters.num_search_workers = 1
    solver.parameters.random_seed = SOLVER_SEED
    status = {
        cp_model.OPTIMAL: SolverStatus.OPTIMAL,
        cp_model.FEASIBLE: SolverStatus.FEASIBLE,
        cp_model.INFEASIBLE: SolverStatus.INFEASIBLE,
        cp_model.MODEL_INVALID: SolverStatus.MODEL_INVALID,
        cp_model.UNKNOWN: SolverStatus.UNKNOWN,
    }[solver.solve(model)]
    if status not in {SolverStatus.OPTIMAL, SolverStatus.FEASIBLE}:
        return SearchResult(status)

    assignments = []
    for session_id, options in selected.items():
        chosen = next((option for option in options if solver.boolean_value(option[1])), None)
        if chosen is None:
            assignments.append(UnscheduledAssignment(session_id=session_id, status="unscheduled"))
            continue
        slot_id, _, rooms, teachers = chosen
        assignments.append(ScheduledAssignment(
            session_id=session_id, status="scheduled", slot_id=slot_id,
            room_id=next(key for key, choice in rooms.items() if solver.boolean_value(choice)),
            faculty_id=next(key for key, choice in teachers.items() if solver.boolean_value(choice)),
        ))
    return SearchResult(status, tuple(assignments))


def verify_assignments(
    campus: CampusDataset, problem: World, assignments: tuple[Assignment, ...],
) -> VerificationResult:
    findings = detect_conflicts(campus, assignments, problem.resource_effects)
    hard = tuple(finding for finding in findings if finding.category == ConflictCategory.HARD_VIOLATION)
    unresolved = tuple(sorted({a.session_id for a in assignments if isinstance(a, UnscheduledAssignment)}))
    return VerificationResult(
        passed=not hard, hard_violations=len(hard), violations=hard,
        unscheduled_sessions=len(unresolved), unresolved_session_ids=unresolved,
    )


def _objective(campus: CampusDataset, problem: World, assignments: tuple[Assignment, ...]) -> int:
    original = {a.session_id: a for a in campus.baseline_assignments}
    affected = set(problem.affected_session_ids)
    count = len(campus.sessions)
    primary_weight, secondary_weight, start_weight = _objective_weights(count)
    reserved_days = _reserved_room_days(campus, affected)
    days = {slot.id: slot.day for slot in campus.time_slots}
    unscheduled = unaffected = starts = fields = shared_room_days = 0
    for assignment in assignments:
        baseline = original[assignment.session_id]
        unscheduled += isinstance(assignment, UnscheduledAssignment)
        if not isinstance(baseline, ScheduledAssignment):
            continue
        unaffected += assignment.session_id not in affected and assignment != baseline
        if isinstance(assignment, ScheduledAssignment):
            starts += assignment.slot_id != baseline.slot_id
            room_changed = assignment.room_id != baseline.room_id
            fields += room_changed + (assignment.faculty_id != baseline.faculty_id)
            if assignment.session_id in affected and room_changed:
                shared_room_days += (assignment.room_id, days[assignment.slot_id]) in reserved_days
    disruption_cost = unscheduled * primary_weight + unaffected * secondary_weight + starts * start_weight + fields
    return disruption_cost * (len(affected) + 1) + shared_room_days


def optimize(
    campus: CampusDataset, problem: World, strategy: OptimizationStrategy, time_limit_seconds: int,
) -> OptimizationSolution:
    started = monotonic()
    deadline = started + time_limit_seconds
    search_deadline = deadline - min(0.05, time_limit_seconds * 0.05)
    if strategy not in SUPPORTED_STRATEGIES:
        raise ValueError("Unsupported optimization strategy")
    if problem.world_type != WorldType.PROBLEM or problem.scenario_id is None:
        raise ValueError("Optimization requires a Problem World")
    problem.validate_against_campus(campus)

    best = None
    verification = None
    objective = None
    last_status = SolverStatus.UNKNOWN

    def consider(result: SearchResult, *, global_search: bool) -> None:
        nonlocal best, verification, objective, last_status
        last_status = (
            SolverStatus.UNKNOWN
            if not global_search and result.status == SolverStatus.INFEASIBLE
            else result.status
        )
        if result.assignments is None:
            return
        checked = verify_assignments(campus, problem, result.assignments)
        if not checked.passed or checked.unscheduled_sessions == len(campus.sessions):
            raise ValueError("Solver returned an unusable candidate; independent verification rejected it")
        cost = _objective(campus, problem, result.assignments)
        if objective is None or cost <= objective:
            status = result.status
            if status == SolverStatus.OPTIMAL and not global_search and checked.unscheduled_sessions:
                status = SolverStatus.FEASIBLE
            best = SearchResult(status, result.assignments)
            verification, objective = checked, cost

    # Reserve time for an unrestricted search if the fixed baseline blocks recovery.
    stage_a_deadline = min(search_deadline, started + time_limit_seconds * 0.4)
    consider(_solve(
        campus, problem, stage_a_deadline, restricted=True, hint=problem.assignments,
    ), global_search=False)
    if (verification is None or verification.unscheduled_sessions) and monotonic() < search_deadline:
        consider(_solve(
            campus, problem, search_deadline, restricted=False,
            hint=best.assignments if best else problem.assignments,
        ), global_search=True)
        if last_status == SolverStatus.INFEASIBLE and best is not None:
            raise ValueError("Unrestricted solver contradicted a verified recovery")

    original_status = None
    if best is None and last_status == SolverStatus.UNKNOWN and time_limit_seconds > 0:
        # Verify surviving reservations even if CP-SAT returns after the search deadline.
        fallback = verify_assignments(campus, problem, problem.assignments)
        if fallback.passed and fallback.unscheduled_sessions < len(campus.sessions):
            original_status = last_status
            best = SearchResult(SolverStatus.HEURISTIC, problem.assignments)
            verification, objective = fallback, _objective(campus, problem, problem.assignments)

    optimized = None
    recovery = RecoveryStatus.UNAVAILABLE
    if best is not None:
        assignments = best.assignments
        if strategy != OptimizationStrategy.MINIMIZE_DISRUPTION:
            if strategy == OptimizationStrategy.MINIMIZE_WALKING:
                assignments, objective = minimize_walking_rooms(campus, problem, assignments, search_deadline, SOLVER_SEED)
            else:
                assignments = balance_rooms(campus, problem, assignments, search_deadline, SOLVER_SEED)
            checked = verify_assignments(campus, problem, assignments)
            if not checked.passed or checked.unresolved_session_ids != verification.unresolved_session_ids:
                raise ValueError("Room reassignment candidate failed independent verification")
            verification = checked
            # The room subproblem keeps recovered starts fixed so it cannot certify global optimality.
            if best.status == SolverStatus.OPTIMAL:
                best = SearchResult(SolverStatus.FEASIBLE, assignments)
        historical = tuple(f for f in problem.conflicts if f.category == ConflictCategory.DISRUPTION_IMPACT)
        active = detect_conflicts(campus, assignments, problem.resource_effects)
        metrics = compute_metrics(campus, assignments, active, problem.resource_effects, len(problem.affected_session_ids))
        if strategy == OptimizationStrategy.MINIMIZE_WALKING:
            metrics = metrics.model_copy(update={"estimated_walking_distance_m": objective})
        elif strategy == OptimizationStrategy.BALANCE_UTILIZATION:
            objective = metrics.resources.unused_seat_periods
        optimized = World(
            id=f"world-{uuid4().hex}", campus_id=campus.campus.id, scenario_id=problem.scenario_id,
            parent_world_id=problem.id, world_type=WorldType.OPTIMIZED, dataset_kind=problem.dataset_kind,
            events=problem.events, resource_effects=problem.resource_effects, assignments=assignments,
            affected_session_ids=problem.affected_session_ids, unresolved_session_ids=verification.unresolved_session_ids,
            conflicts=historical + active,
            metrics=metrics,
            created_at=datetime.now(UTC),
        )
        optimized.validate_parent(problem)
        recovery = RecoveryStatus.PARTIAL if verification.unscheduled_sessions else RecoveryStatus.COMPLETE

    elapsed = monotonic() - started
    if elapsed > time_limit_seconds:
        logger.warning("Optimization exceeded its %.3fs budget by %.3fs", time_limit_seconds, elapsed - time_limit_seconds)
    return OptimizationSolution(
        solution_id=f"solution-{uuid4().hex}", scenario_id=problem.scenario_id,
        problem_world_id=problem.id, strategy=strategy, solver_status=best.status if best else last_status,
        original_solver_status=original_status, recovery_status=recovery, runtime_seconds=elapsed,
        objective_value=objective, solver_seed=SOLVER_SEED, verification=verification,
        optimized_world=optimized,
    )
