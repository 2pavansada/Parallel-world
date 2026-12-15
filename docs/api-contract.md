# PARALLEL WORLD — API Contract

**Team:** SYNORA  
**Version:** 1.0  
**Status:** Proposed contract  
**Protocol:** REST API  
**Data format:** JSON  
**Backend:** FastAPI

## 1. Base Configuration

Backend base URL:

http://localhost:8000

API prefix:

/api

Frontend development URL:

http://localhost:5173

All request and response bodies shall use JSON unless explicitly specified otherwise.

The backend shall expose interactive API documentation at /docs and its OpenAPI specification at /openapi.json.

## 2. Contract Conventions

- JSON properties shall use snake_case.
- Entity identifiers shall use strings.
- Distances shall use meters.
- Durations shall use seconds unless otherwise specified.
- Dates and timestamps shall use ISO-8601.
- Academic days shall use lowercase weekday names.
- Period numbers shall range from 1 to 6.
- Floor numbers shall start at 1.
- Missing optional values shall use null.
- Collections shall use arrays.
- Percentages shall range from 0 to 100.
- All entity references must belong to the relevant campus.

All examples in this document are illustrative contract examples, not actual calculated results.

## 3. Common Enumerations

### World Type

- current
- problem
- optimized

### Room Type

- lecture
- lab
- seminar

### Disruption Type

- room_closure
- floor_closure
- building_closure
- faculty_absence
- capacity_reduction

### Assignment Status

- scheduled
- unscheduled

### Optimization Strategy

- minimize_disruption
- minimize_walking
- balance_utilization

### Job Status

- queued
- running
- completed
- failed

### Solver Status

- optimal
- feasible
- infeasible
- unknown
- model_invalid
- heuristic

### Recovery Status

- complete
- partial
- unavailable

## 4. Standard Error Response

All API errors shall follow this structure:

```json
{
  "error": {
    "code": "ENTITY_NOT_FOUND",
    "message": "The requested entity does not exist.",
    "details": {}
  }
}
```

HTTP status codes:

- 200: Successful request
- 201: Resource created
- 202: Background operation accepted
- 400: Invalid operation
- 404: Resource not found
- 409: State conflict
- 422: Input validation failure
- 500: Internal server error
- 503: Intelligence engine unavailable or optimization worker at capacity

FastAPI validation errors shall be converted into the common error format.

Solver infeasibility is a valid computational outcome and shall not automatically be treated as an HTTP error.

## 5. Shared Data Models

### 5.1 DisruptionEvent

```json
{
  "id": "event-001",
  "type": "floor_closure",
  "target_id": "building-b",
  "floor_number": 2,
  "days": ["tuesday", "wednesday"],
  "periods": [1, 2, 3, 4, 5, 6],
  "new_capacity": null
}
```

Target identifiers must refer to existing entities.

The floor_number field is required for floor closures.

The new_capacity field is required for capacity reduction events.

Confirmed windows require explicit, nonempty, unique days and periods. Events apply to every selected day and period combination. If events overlap, a closure takes precedence and the lowest active capacity limit applies to a room that remains open.

### 5.2 Assignment

```json
{
  "session_id": "session-001",
  "room_id": "room-a-101",
  "faculty_id": "faculty-001",
  "slot_id": "monday-1",
  "status": "scheduled"
}
```

For unscheduled assignments, room_id, faculty_id and slot_id shall be null.

The slot_id is the starting weekly slot. Use the session duration and campus slot times to determine occupied periods. Two-period labs may start at periods 1, 3 or 5 under the default schedule.

### 5.3 Conflict

```json
{
  "id": "conflict-001",
  "type": "resource_unavailable",
  "category": "disruption_impact",
  "severity": "high",
  "session_ids": ["session-001"],
  "entity_ids": ["room-a-101"],
  "slot_ids": ["monday-1"],
  "event_ids": ["event-001"],
  "message": "An assigned classroom is unavailable."
}
```

### 5.4 WorldMetrics

```json
{
  "total_sessions": 240,
  "scheduled_sessions": 226,
  "unscheduled_sessions": 14,
  "affected_sessions": 14,
  "conflict_count": 14,
  "hard_violations": 0,
  "room_changes": 0,
  "slot_changes": 0,
  "faculty_changes": 0,
  "room_utilization_percent": 10.5,
  "estimated_walking_distance_m": null
}
```

Metric definitions:

- Total sessions: Number of required weekly academic meetings.
- Scheduled sessions: Number of sessions with assignments.
- Unscheduled sessions: Number of sessions without assignments.
- Affected sessions: Number of baseline sessions directly impacted by disruption events.
- Conflict count: Number of active findings in the hard_violation and unscheduled categories. Historical disruption_impact findings retain the event and original affected session references.
- Hard violations: Number of detected violations of scheduling constraints, excluding separately reported unscheduled sessions.
- Room changes: Number of sessions scheduled in both worlds with a different room from the baseline.
- Slot changes: Number of scheduled sessions assigned to a different starting time slot.
- Faculty changes: Number of scheduled sessions assigned to a different faculty member.
- Room utilization: Distinct occupied available room-periods divided by total available room-periods, multiplied by 100. Return null when no room-period is available.
- Estimated walking distance: Cohort-size-weighted total estimated travel distance, when calculated.

Unavailable or unimplemented metrics shall be null rather than fabricated.

### 5.5 World

A world response shall contain:

- id
- campus_id
- scenario_id
- parent_world_id
- world_type
- dataset_kind
- events
- resource_effects
- assignments
- affected_session_ids
- unresolved_session_ids
- conflicts
- metrics
- created_at

All three world types shall use the same response structure.

Each resource effect identifies a room or faculty member, one weekly slot, availability, the effective capacity limit if applicable, and the contributing event IDs. Problem and Optimized Worlds retain the original affected session IDs. Unresolved session IDs identify the current unscheduled assignments.

## 6. Core API Endpoints

### API-01: Health Check

GET /api/health

Purpose: Verify backend connectivity.

Response: HTTP 200

```json
{
  "status": "ok",
  "service": "parallel-world",
  "version": "1.0.0"
}
```

### API-02: Generate Campus

POST /api/campus/generate

Request:

```json
{
  "name": "Parallel World Campus",
  "seed": 2026
}
```

The initial generator shall use the approved campus configuration defined in the shared dataset.

Response: HTTP 201

```json
{
  "campus_id": "campus-001",
  "current_world_id": "world-current-001",
  "seed": 2026,
  "baseline_verified": true
}
```

An invalid baseline shall not be presented as a successfully generated Current World.

### API-03: Get Campus Layout

GET /api/campus/{campus_id}/layout

Purpose: Supply common geometry data for both 2D and 3D visualization.

Response fields:

- campus_id
- coordinate_system
- buildings
- floors
- rooms
- navigation_graph

Example building:

```json
{
  "id": "building-a",
  "code": "A",
  "name": "CSE Block",
  "department_id": "dept-cse",
  "origin": {"x": 0, "y": 0},
  "width": 30,
  "depth": 20,
  "floors": 4,
  "floor_height": 3.5
}
```

Example room:

```json
{
  "id": "room-a-101",
  "building_id": "building-a",
  "room_code": "A-101",
  "floor_number": 1,
  "room_type": "lecture",
  "capacity": 80,
  "rect": {
    "x": 0,
    "y": 0,
    "width": 10,
    "depth": 8
  },
  "door_node_id": "node-a-101"
}
```

Coordinate conventions:

- Layout x and y represent horizontal campus coordinates.
- Building origins are global campus coordinates.
- Room rectangles use building-local coordinates.
- Floor elevation equals (floor_number - 1) multiplied by floor_height.
- Three.js maps layout x to scene x, layout y to scene z and elevation to scene y.
- Navigation nodes use global horizontal coordinates and explicit elevation.

### API-04: Get Campus Summary

GET /api/campus/{campus_id}/summary

Response:

```json
{
  "campus_id": "campus-001",
  "name": "Parallel World Campus",
  "building_count": 4,
  "room_count": 80,
  "student_count": 1000,
  "department_count": 4,
  "faculty_count": 60,
  "weekly_slots": 30,
  "synthetic_data": true
}
```

Counts shall be calculated from the stored campus dataset.

### API-05: Get Current World

GET /api/campus/{campus_id}/current

Returns the complete Current World using the shared World model.

The Current World shall contain the original validated assignments and baseline metrics.

This endpoint shall never modify the baseline.

### API-06: Parse Scenario

POST /api/scenarios/parse

Request:

```json
{
  "campus_id": "campus-001",
  "statement": "Close floor 2 of building B on Tuesday and Wednesday."
}
```

Response:

```json
{
  "status": "parsed",
  "events": [
    {
      "id": "event-001",
      "type": "floor_closure",
      "target_id": "building-b",
      "floor_number": 2,
      "days": ["tuesday", "wednesday"],
      "periods": [1, 2, 3, 4, 5, 6],
      "new_capacity": null
    }
  ],
  "clarification": null
}
```

Supported parser statuses:

- parsed
- clarification_required
- unsupported

The parser shall not apply disruptions directly.

The frontend must display the interpreted events and obtain confirmation.

### API-07: Confirm Scenario

POST /api/scenarios

Request:

```json
{
  "campus_id": "campus-001",
  "name": "Building B maintenance",
  "original_statement": "Close floor 2 of building B on Tuesday and Wednesday.",
  "events": [
    {
      "id": "event-001",
      "type": "floor_closure",
      "target_id": "building-b",
      "floor_number": 2,
      "days": ["tuesday", "wednesday"],
      "periods": [1, 2, 3, 4, 5, 6],
      "new_capacity": null
    }
  ]
}
```

Response: HTTP 201

```json
{
  "scenario_id": "scenario-001",
  "status": "confirmed"
}
```

Structured form inputs may use this endpoint without calling the natural language parser.

For structured input, original_statement may be omitted or null.

### API-08: Simulate Scenario

POST /api/scenarios/{scenario_id}/simulate

Purpose: Generate the Problem World.

Request body: Empty JSON object.

Response: HTTP 201

Returns the complete Problem World using the shared World model.

The response shall include:

- World identifier
- Confirmed disruption events
- Updated assignments
- Detected conflicts
- Affected sessions
- Calculated metrics

The simulation engine shall not modify the Current World.

Repeated simulation of the same immutable scenario should return the existing Problem World rather than create unnecessary duplicate worlds.

### API-09: Start Optimization

POST /api/jobs/optimize

Request:

```json
{
  "scenario_id": "scenario-001",
  "problem_world_id": "world-problem-001",
  "strategy": "minimize_disruption",
  "time_limit_seconds": 30
}
```

Response: HTTP 202

```json
{
  "job_id": "job-001",
  "status": "queued"
}
```

The backend shall validate that the Problem World belongs to the requested scenario.

The optimization process shall execute outside the main HTTP request handler.

The initial MVP may use an in-process worker with a thread-safe job registry.

### API-10: Get Job Status

GET /api/jobs/{job_id}

Response:

```json
{
  "job_id": "job-001",
  "status": "completed",
  "solution_id": "solution-001",
  "error": null
}
```

The frontend should poll approximately once per second while the job is queued or running.

Polling shall stop when the job completes or fails.

A completed job may contain an infeasible solver result.

A failed job represents an execution or infrastructure failure.

Job records may be lost if the local backend restarts. Persisted optimization results shall remain accessible.

### API-11: Get Optimization Solution

GET /api/solutions/{solution_id}

Response:

```json
{
  "solution_id": "solution-001",
  "scenario_id": "scenario-001",
  "problem_world_id": "world-problem-001",
  "strategy": "minimize_disruption",
  "solver_status": "feasible",
  "recovery_status": "complete",
  "runtime_seconds": 8.4,
  "objective_value": 14,
  "verification": {
    "passed": true,
    "hard_violations": 0,
    "unscheduled_sessions": 0,
    "unresolved_session_ids": [],
    "violations": []
  },
  "optimized_world": {
    "id": "world-optimized-001",
    "world_type": "optimized"
  }
}
```

The optimized_world property shall contain the complete shared World model in implementation.

If no usable schedule is available, optimized_world shall be null.

Verification shall be performed independently of the solver.

A complete recovery requires zero hard violations and zero unscheduled sessions.

A partial recovery requires a passing independent verification and a mix of scheduled and unresolved sessions. An all-unscheduled candidate, a failed verification, or an outcome with no candidate has recovery status unavailable and a null Optimized World. Verification is null when no candidate was evaluated.

### API-12: Compare Worlds

GET /api/scenarios/{scenario_id}/comparison

Optional query parameter:

solution_id

If omitted, the backend shall select the latest persisted solution for the scenario by creation time and ID, including unavailable outcomes. Use the selected solution's Problem World. With no persisted solution, the solution and optimized fields are null.

Response fields:

- scenario_id
- solution_id
- current_world_id
- problem_world_id
- optimized_world_id
- current_metrics
- problem_metrics
- optimized_metrics
- verification_status

The verification_status field carries the selected solution's recovery status, or null when no solution exists.

All metrics shall follow the shared WorldMetrics model.

Optimized metrics shall be null when no usable optimized world exists.

The frontend may calculate display percentages from these metrics but shall not invent simulation results.

## 7. Secondary API Endpoints

### API-13: Get World Timetable

GET /api/worlds/{world_id}/timetable

Optional filters:

- department_id
- faculty_id
- cohort_id
- room_id

Returns campus_id, world_id, the campus time_slots and filtered rows. Each row contains the session, assignment, department_id, cohort_name, assigned_faculty_name and room_code. The room and assigned faculty labels are null for unscheduled rows.

### API-14: Upload Building Photograph

POST /api/buildings/{building_id}/photo

Content type: multipart/form-data

Accepts validated reference images.

Returns:

- photo_id
- building_id
- photo_url

Image upload shall not automatically modify the campus geometry.

### API-15: Update Building Attributes

PUT /api/buildings/{building_id}/attributes

Accepts user-confirmed building attributes.

Geometry or inventory changes shall create a revised campus configuration rather than modify historical worlds.

Returns the revised campus identifier and baseline validation status.

### API-16: Get Movement Simulation

GET /api/worlds/{world_id}/movement

Required query parameters:

- day
- period

Returns:

- cohort_id
- student_count
- origin_room_id
- destination_room_id
- path_node_ids
- estimated_distance_m

Movement results represent simulated cohort movement.

### API-17: Export Report

GET /api/scenarios/{scenario_id}/report.csv

Optional query parameter:

solution_id

Returns a CSV file containing scenario details, world metrics and verification results.

## 8. Internal Intelligence Function Contracts

The intelligence module shall expose typed Python functions with the following responsibilities:

- generate_campus(config, seed): Return synthetic campus data and baseline assignments.
- build_layout(campus): Return building geometry and navigation graph.
- parse_statement(statement, campus): Return structured events or clarification.
- apply_events(campus, baseline, events): Return the derived Problem World.
- detect_conflicts(campus, world): Return conflict records.
- optimize(campus, problem_world, strategy, time_limit): Return a candidate solution and solver status.
- verify(campus, world): Return independent verification results.
- compute_metrics(campus, world, baseline): Return calculated metrics.
- calculate_movement(campus, world, day, period): Return estimated cohort paths.

The exact Pydantic input and output models shall be defined in the shared contract implementation.

Intelligence functions shall not directly access the database or HTTP layer.

## 9. Integration Rules

1. The frontend shall use only approved API endpoints.
2. The backend shall return documented response structures.
3. The intelligence module shall use shared typed models.
4. All developers shall use identical entity identifiers.
5. Both visualization modes shall use the same geometry data.
6. Mock fixtures shall match the approved contract.
7. Mock mode shall be clearly labeled.
8. Final demonstrations shall use real backend and intelligence results.
9. Breaking contract changes require team approval.
10. Missing optional functionality shall be reported explicitly.

## 10. Contract Validation

Before integration is considered complete:

- Validate request bodies using Pydantic.
- Validate response models.
- Test successful and unsuccessful requests.
- Verify frontend TypeScript compatibility.
- Test unknown identifiers.
- Test ambiguous scenario statements.
- Test optimization timeout behavior.
- Test infeasible scheduling scenarios.
- Verify baseline immutability.
- Verify consistency of comparison metrics.

## 11. Contract Source of Truth

The approved implementation shall use shared Pydantic models and generated OpenAPI as the authoritative machine-readable contract.

The Markdown specification documents the intended behavior.

Any differences between this draft and the implemented OpenAPI contract must be reviewed and resolved by the team.

---

**PARALLEL WORLD — Simulate Before You Decide.**

## Implemented workflow

The running backend and the generated [OpenAPI artifact](../shared/api-contract.json) are authoritative for payloads and paths. Older proposed examples in this document may differ from the generated contract.

1. Use `GET /api/builder/campuses` to list campuses, or `POST /api/campus/generate` with the demo seed.
2. Use `POST /api/scenarios/parse`, confirm the reviewed events with `POST /api/scenarios`, then simulate with `POST /api/scenarios/{scenario_id}/simulate`.
3. Submit `POST /api/jobs/optimize`. Poll `GET /api/jobs/{job_id}` and retrieve the completed result from `GET /api/solutions/{solution_id}`.
4. Retrieve a selected world through its timetable or movement route. For reporting, list `GET /api/campus/{campus_id}/reports/history` and retrieve `GET /api/campus/{campus_id}/reports/snapshot` with the applicable scenario and solution IDs.

`GET /api/campus/{campus_id}/reports/decisions/{scenario_id}/{solution_id}` derives a decision explanation for one saved run. The response includes event evidence, per-session bookings and checks, locally evaluated room options, comparable outcome measures and saved verification. Mismatched campus, scenario or solution IDs return 404. This read-only route starts no jobs.

A missing job after restart or history eviction does not prove a solver failure. Check saved report history before running the job again. Campus scoping in the API is a data-integrity control for the local workspace.
