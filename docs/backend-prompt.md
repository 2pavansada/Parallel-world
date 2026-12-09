# MASTER DEVELOPMENT PROMPT — PARALLEL WORLD BACKEND

## 1. Your Role

Act as a senior Python backend architect, FastAPI developer, database engineer, API integration specialist and software testing engineer.

Your responsibility is to implement the complete backend module of PARALLEL WORLD.

The frontend and intelligence engine are assigned to separate developers.

Your backend must connect these modules through reliable, validated and documented interfaces.

## 2. Project Information

- Project: PARALLEL WORLD
- Tagline: Simulate Before You Decide
- Team: SYNORA
- Event: MIND SPRINT 2K26
- Domain: AI & Automation
- Team size: 3 developers
- Official development duration: 36 hours

PARALLEL WORLD is a simulation-based digital twin platform that allows institutions to visualize their current operational state, simulate disruptions and evaluate verified recovery strategies.

The initial implementation focuses on educational institutions.

## 3. Mandatory Documentation Review

Before writing code, inspect:

- docs/SRS.md
- docs/architecture.md
- docs/database-schema.md
- docs/api-contract.md
- shared/dataset-specification.md
- docs/frontend-prompt.md

Inspect approved machine-readable contracts and fixtures inside shared/ when available.

Treat these documents as the project requirements.

Identify contradictions, incomplete contracts and integration dependencies before implementation.

Do not silently change approved requirements.

## 4. Directory Ownership

Your primary working directory is backend/.

You may inspect frontend/, intelligence/ and shared/ for integration purposes.

Developer 2 shall coordinate the initial shared Pydantic models and OpenAPI contract with Developers 1 and 3.

Do not independently modify another developer's module.

Do not modify shared contracts without team approval.

Do not commit, push, merge or switch branches without authorization.

## 5. Required Technology Stack

Use:

- Python
- FastAPI
- Uvicorn
- Pydantic
- SQLite
- Python standard library
- Pytest
- HTTPX for API testing

Optional dependencies:

- python-dotenv
- python-multipart for photograph uploads

Use Python's sqlite3 module unless the team approves an ORM.

Verify compatibility with the installed Python version before selecting dependencies.

Do not introduce unnecessary infrastructure such as Redis, Celery, Kubernetes or separate microservices.

The core application must operate locally without paid services.

## 6. Architecture Principles

Implement:

- Separation of responsibilities
- Typed interfaces
- Contract-first development
- Centralized validation
- Transactional persistence
- Immutable baseline data
- Independent verification
- Consistent error handling
- Testable services

The backend shall orchestrate intelligence functions rather than duplicate their algorithms.

## 7. Proposed Backend Directory Structure

backend/
  __init__.py
  main.py
  config.py
  requirements.txt
  .env.example
  api/
    __init__.py
    routes/
      health.py
      campus.py
      scenarios.py
      jobs.py
      solutions.py
      worlds.py
      buildings.py
      reports.py
  services/
    campus_service.py
    scenario_service.py
    simulation_service.py
    optimization_service.py
    comparison_service.py
    job_service.py
  repositories/
    campus_repository.py
    world_repository.py
    scenario_repository.py
    solution_repository.py
  database/
    connection.py
    schema.sql
    initialize.py
  integrations/
    intelligence_adapter.py
  schemas/
    requests.py
    responses.py
    errors.py
  core/
    exceptions.py
    error_handlers.py
    logging.py
  data/
  tests/
    unit/
    integration/
  README.md

Adapt the proposed structure where necessary.

Avoid creating excessive abstractions for the small MVP.

## 8. Application Initialization

Create a FastAPI application with:

- Application name
- Version information
- API route registration
- Database initialization
- Environment configuration
- CORS configuration
- Centralized exception handling
- Structured logging
- Application lifespan management

The backend shall start from the repository root using:

python -m uvicorn backend.main:app --port 8000

Expose:

- Swagger UI at /docs
- ReDoc at /redoc
- OpenAPI specification at /openapi.json

## 9. Environment Configuration

Support configurable settings for:

- Application environment
- Database path
- Allowed frontend origins
- Logging level
- Optimization time limit
- Optional eligible AI integration settings

Provide a backend/.env.example file containing placeholder values only.

Do not include real credentials.

Use a restricted CORS configuration for local development.

Allow the configured frontend origin, normally http://localhost:5173.

## 10. Database Implementation

Use SQLite as the initial database.

Default database location:

backend/data/campus.db

Implement the 12 approved tables:

1. campuses
2. departments
3. buildings
4. rooms
5. faculty
6. cohorts
7. sessions
8. time_slots
9. scenarios
10. worlds
11. assignments
12. optimization_results

Follow docs/database-schema.md.

Implement:

- Primary keys
- Foreign keys
- Unique constraints
- Required indexes
- Validated JSON fields
- Parameterized queries
- Transaction management
- Database initialization

Enable foreign key enforcement for every database connection.

Ensure repeated application startup does not destroy existing data.

Do not commit the database file to GitHub.

## 11. Database Integrity

Enforce the following:

- Referenced entities belong to the same campus.
- Every completed world contains one assignment record per required session.
- Unscheduled assignments do not reserve resources.
- Scheduled assignments reference valid resources.
- Derived worlds reference their parent worlds.
- The Current World remains immutable.
- Historical worlds cannot be silently overwritten.
- Room inventory changes require a revised campus configuration.
- Failed optimization attempts remain distinguishable from successful solutions.

Use application-level validation where SQLite constraints alone are insufficient.

Use transactions when creating campuses, worlds and optimization results.

Use campus-scoped identifiers or globally unique persisted identifiers to prevent collisions when multiple campuses are generated.

Coordinate this identifier convention with the shared contract owners.

## 12. Shared Contract Implementation

Coordinate the creation of authoritative shared Pydantic models before implementing API-dependent features.

Required model categories:

- Campus
- Department
- Building
- Room
- Faculty
- Cohort
- Session
- TimeSlot
- NavigationNode
- NavigationEdge
- CampusLayout
- DisruptionEvent
- Assignment
- Conflict
- WorldMetrics
- World
- VerificationResult
- OptimizationResult
- JobStatus
- ErrorResponse

Use snake_case JSON properties.

Use consistent enumerations across all modules.

Generate the OpenAPI contract from validated FastAPI models.

Coordinate TypeScript type generation with Developer 1.

Do not maintain incompatible duplicate model definitions.

Resolve the following before freezing contracts:

- Campus-scoped identifier rules
- Resource catalog data needed by frontend selectors
- Explicit affected_session_ids in world responses
- Complete navigation graph structure
- Verification and recovery status semantics
- Multi-period session occupancy rules

## 13. Intelligence Integration

Create a dedicated intelligence adapter.

The adapter shall communicate with the intelligence module through typed Python function calls.

Expected functions:

- generate_campus(config, seed)
- build_layout(campus)
- parse_statement(statement, campus)
- apply_events(campus, baseline, events)
- detect_conflicts(campus, world)
- optimize(campus, problem_world, strategy, time_limit)
- verify(campus, world)
- compute_metrics(campus, world, baseline)
- calculate_movement(campus, world, day, period)

Coordinate exact signatures with Developer 3.

The backend shall provide validated inputs and receive typed outputs.

The intelligence module shall not directly access SQLite or HTTP requests.

Do not implement a second optimizer inside the backend.

## 14. Health Check API

Implement:

GET /api/health

Return:

- status
- service
- version

Use this endpoint for frontend connectivity checks.

The endpoint should respond quickly without running expensive computations.

## 15. Campus Generation API

Implement:

POST /api/campus/generate

Accept:

- name
- seed

Use the approved dataset configuration:

- 4 academic buildings
- 4 floors per building
- 5 rooms per floor
- 80 rooms
- 1,000 students
- 60 faculty members
- 16 student cohorts
- 4 departments
- 30 weekly time slots
- Target of 240 academic sessions

Call the intelligence campus generator.

Independently verify the baseline before storing it as a valid Current World.

Persist the campus and baseline transactionally.

Return:

- campus_id
- current_world_id
- seed
- baseline_verified

Do not return successful baseline verification for an invalid timetable.

## 16. Campus Layout API

Implement:

GET /api/campus/{campus_id}/layout

Return:

- campus_id
- coordinate_system
- buildings
- rooms
- navigation_graph

Follow the approved coordinate conventions.

Building origins shall use global campus coordinates.

Room rectangles shall use building-local coordinates.

All distances shall use meters.

The frontend must receive sufficient geometry to render both 2D and 3D visualizations from the same dataset.

## 17. Campus Summary API

Implement:

GET /api/campus/{campus_id}/summary

Return actual calculated counts:

- campus_id
- name
- building_count
- room_count
- student_count
- department_count
- faculty_count
- weekly_slots
- synthetic_data

Do not hardcode these values.

Calculate them from persisted campus data.

## 18. Current World API

Implement:

GET /api/campus/{campus_id}/current

Return the complete Current World.

Include:

- World identifiers
- Baseline assignments
- Conflict records
- Baseline metrics
- Creation timestamp

This endpoint must not modify the baseline.

## 19. Scenario Parsing API

Implement:

POST /api/scenarios/parse

Accept:

- campus_id
- statement

Call the intelligence scenario parser.

Return:

- status
- events
- clarification

Supported statuses:

- parsed
- clarification_required
- unsupported

Supported disruptions:

- room_closure
- floor_closure
- building_closure
- faculty_absence
- capacity_reduction

Validate referenced campus entities.

Do not automatically apply parsed events.

Do not guess missing target identifiers, days or periods.

## 20. Scenario Confirmation API

Implement:

POST /api/scenarios

Accept:

- campus_id
- name
- original_statement
- events

Validate:

- Campus existence
- Event type
- Target entity
- Floor number
- Academic days
- Period numbers
- Capacity values
- Campus ownership

Store the confirmed scenario.

Return:

- scenario_id
- status

The structured form must be supported even when natural language parsing is unavailable.

Confirmed scenarios shall be immutable or explicitly versioned.

## 21. Simulation API

Implement:

POST /api/scenarios/{scenario_id}/simulate

Workflow:

1. Retrieve the confirmed scenario.
2. Retrieve the immutable baseline.
3. Call the intelligence simulation engine.
4. Apply disruption events to a derived world.
5. Detect conflicts.
6. Calculate affected sessions.
7. Calculate world metrics.
8. Persist the Problem World.
9. Return the complete World response.

Never modify the Current World.

Repeated requests for the same confirmed scenario should reuse the existing Problem World.

Prevent duplicate world creation during concurrent requests.

## 22. Optimization Job API

Implement:

POST /api/jobs/optimize

Accept:

- scenario_id
- problem_world_id
- strategy
- time_limit_seconds

Supported mandatory strategy:

- minimize_disruption

Secondary strategies:

- minimize_walking
- balance_utilization

Validate strategy availability and world ownership.

Return HTTP 202 containing:

- job_id
- status

Run CPU-intensive optimization outside the main asynchronous request handler.

Use a bounded in-process worker executor for the initial MVP.

Use a thread-safe job registry.

Initially limit concurrent optimization jobs to avoid excessive CPU and memory consumption.

Apply a bounded solver time limit.

Do not promise that cancelling a Python thread will terminate an active solver.

## 23. Job Status API

Implement:

GET /api/jobs/{job_id}

Supported states:

- queued
- running
- completed
- failed

Return:

- job_id
- status
- solution_id
- error

A computationally infeasible result is a completed job, not an infrastructure failure.

A failed job represents an unexpected execution error.

Job state transitions must be consistent.

Do not fabricate progress percentages.

Persist completed optimization results before marking the job completed.

Document that in-memory job status may be lost after backend restart.

## 24. Optimization Service

The optimization service shall:

1. Retrieve campus and Problem World data.
2. Validate the optimization request.
3. Call the intelligence optimizer.
4. Receive candidate assignments and solver status.
5. Call the independent verifier.
6. Calculate actual metrics.
7. Determine recovery status.
8. Persist usable Optimized Worlds.
9. Persist the optimization outcome.
10. Update job status.

Do not store an invalid candidate as a verified Optimized World.

Complete recovery requires:

- Zero hard constraint violations.
- Zero unscheduled sessions.

Partial recovery requires explicit identification of unresolved sessions and must not contain hidden hard violations.

An unavailable recovery result must not contain a fabricated schedule.

## 25. Solution API

Implement:

GET /api/solutions/{solution_id}

Return:

- solution_id
- scenario_id
- problem_world_id
- strategy
- solver_status
- recovery_status
- runtime_seconds
- objective_value
- verification
- optimized_world

Return the complete Optimized World when a usable schedule exists.

Return null for optimized_world when no usable schedule exists.

Distinguish:

- optimal
- feasible
- infeasible
- unknown
- model_invalid
- heuristic

Do not describe a feasible solution as mathematically optimal.

## 26. Comparison API

Implement:

GET /api/scenarios/{scenario_id}/comparison

Support an optional solution_id query parameter.

Return:

- scenario_id
- solution_id
- current_world_id
- problem_world_id
- optimized_world_id
- current_metrics
- problem_metrics
- optimized_metrics
- verification_status

Use actual stored or recalculated metrics.

Required metrics:

- Total sessions
- Scheduled sessions
- Unscheduled sessions
- Affected sessions
- Conflict count
- Hard violations
- Room changes
- Slot changes
- Faculty changes
- Room utilization

Return null for unavailable optional metrics.

Ensure the selected solution belongs to the requested scenario.

## 27. Secondary Timetable API

Implement after the core workflow is stable:

GET /api/worlds/{world_id}/timetable

Support filters:

- department_id
- faculty_id
- cohort_id
- room_id

Return assignments with relevant session and resource details.

Represent multi-period sessions accurately.

Include unscheduled sessions where relevant.

## 28. Secondary Building Photograph API

Implement only after core integration succeeds:

POST /api/buildings/{building_id}/photo

Accept multipart/form-data.

Validate:

- Building existence
- File size
- Actual image format
- Supported file types

Use generated safe filenames.

Store files inside a controlled upload directory.

Prevent path traversal.

Return:

- photo_id
- building_id
- photo_url

Do not automatically modify building geometry after an upload.

Do not claim exact reconstruction from photographs.

## 29. Secondary Building Configuration API

Implement:

PUT /api/buildings/{building_id}/attributes

Accept validated, user-confirmed building attributes.

Changes affecting geometry or room inventory shall create a revised campus configuration.

Regenerate and validate the baseline where necessary.

Preserve historical campus data and world states.

Return the revised campus identifier and validation status.

## 30. Secondary Movement API

Implement:

GET /api/worlds/{world_id}/movement

Accept:

- day
- period

Call the intelligence pathfinding and movement functions.

Return:

- cohort_id
- student_count
- origin_room_id
- destination_room_id
- path_node_ids
- estimated_distance_m

Do not invent movement paths.

Label results as estimated cohort movement.

## 31. Secondary Report API

Implement:

GET /api/scenarios/{scenario_id}/report.csv

Support an optional solution_id parameter.

Generate CSV reports containing:

- Campus information
- Scenario details
- Disruption events
- World comparison metrics
- Solver outcome
- Verification status
- Unresolved sessions
- Dataset seed

Escape spreadsheet-formula prefixes in user-controlled CSV fields.

Do not include credentials or unnecessary personal information.

## 32. Standard Error Handling

All API errors shall follow the approved structure:

{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable message",
    "details": {}
  }
}

Support appropriate HTTP status codes:

- 400: Invalid operation
- 404: Resource not found
- 409: State conflict
- 422: Validation failure
- 500: Internal server error

Convert FastAPI validation errors into the common error structure.

Do not expose stack traces or internal secrets in API responses.

## 33. Security Requirements

Implement:

- Parameterized SQL queries
- Input validation
- Restricted CORS
- Safe file handling
- Controlled upload directories
- Environment-based configuration
- Consistent error handling
- Dependency compatibility checks

Do not:

- Commit API keys.
- Store secrets in frontend-accessible responses.
- Collect private student records.
- Execute arbitrary user input.
- Trust unvalidated intelligence outputs.
- Expose unrestricted filesystem access.

The initial application is a local prototype, not a production-ready authenticated service.

## 34. Mock Intelligence Adapter

The backend must be developable while Developer 3 implements the intelligence engine.

Create a clearly identified test adapter using approved fixtures.

Requirements:

- Mock and real adapters use identical typed interfaces.
- Mock results are explicitly labeled.
- Mock mode is manually enabled.
- Live failures must not silently activate mock mode.
- Test fixtures must not be presented as actual solver results.
- Final integration must use the real intelligence engine.

Do not create a fake production optimizer.

## 35. Testing Requirements

Use Pytest and FastAPI TestClient or HTTPX.

### Unit Tests

Test:

- Database initialization
- Foreign key enforcement
- Repository operations
- Input validation
- Event validation
- Error response formatting
- Job state transitions
- Recovery status classification

### Integration Tests

Test:

- Health endpoint
- Campus generation
- Baseline validation
- Campus layout retrieval
- Campus summary retrieval
- Current World retrieval
- Scenario parsing
- Scenario confirmation
- Problem World generation
- Optimization job submission
- Job polling
- Solution retrieval
- World comparison

### Failure Tests

Test:

- Unknown campus identifiers
- Unknown scenario identifiers
- Invalid disruption events
- Invalid room capacities
- Invalid periods
- Cross-campus references
- Ambiguous statements
- Infeasible optimization
- Solver timeout
- Failed verification
- Duplicate simulation requests
- Database transaction rollback

Use temporary test databases.

Do not modify the demonstration database during automated tests.

## 36. Integration Testing

Verify the complete workflow:

Generate Campus
→ Load Current World
→ Parse Scenario
→ Confirm Scenario
→ Simulate Disruption
→ Generate Problem World
→ Start Optimization
→ Poll Job Status
→ Retrieve Verified Solution
→ Compare Worlds

Confirm that frontend responses conform to the approved OpenAPI contract.

Confirm that intelligence functions receive valid inputs.

Confirm that the baseline remains unchanged after every simulation and optimization.

## 37. Implementation Priorities

### Priority 1 — Mandatory

Implement in this order:

1. FastAPI initialization.
2. Shared contract coordination.
3. Health endpoint.
4. SQLite schema and repositories.
5. Intelligence adapter.
6. Campus generation and retrieval.
7. Current World management.
8. Scenario parsing and confirmation.
9. Problem World simulation.
10. Optimization job management.
11. Solution persistence and verification integration.
12. World comparison.
13. End-to-end testing.

### Priority 2 — Secondary

Implement only after core integration:

- Alternative optimization strategies
- Timetable filters
- Photograph uploads
- Building configuration
- Movement API
- CSV report export

### Priority 3 — Future

Do not prioritize:

- Enterprise authentication
- Cloud deployment
- Distributed job queues
- Advanced caching
- Real-time IoT integration
- Multi-industry support

## 38. Development Workflow

Before implementation:

1. Inspect the repository.
2. Read all project specifications.
3. Identify contradictions.
4. Check Python and dependency compatibility.
5. Coordinate shared contracts.
6. Propose an implementation plan.
7. Wait for developer approval.

During implementation:

- Work in small milestones.
- Maintain a working backend.
- Test each completed feature.
- Avoid unnecessary rewrites.
- Coordinate API changes.
- Report integration blockers immediately.

After each milestone, report:

- Files created
- Files modified
- Dependencies installed
- Endpoints implemented
- Commands executed
- Tests passed or failed
- Remaining blockers
- Recommended next action

## 39. Definition of Done

The backend is complete when:

- FastAPI starts successfully.
- SQLite initializes correctly.
- All mandatory endpoints operate.
- OpenAPI documentation is available.
- Request and response validation works.
- Campus data is persisted correctly.
- The Current World remains immutable.
- Disruptions produce actual Problem Worlds.
- Optimization jobs call the real intelligence engine.
- Candidate solutions are independently verified.
- Verified results are persisted.
- Infeasible scenarios are handled accurately.
- Comparison metrics originate from actual results.
- Core integration tests pass.
- The frontend communicates successfully with the backend.
- Unimplemented secondary features are documented.

## 40. Final Restrictions

- Do not fabricate API responses.
- Do not hardcode demonstration metrics.
- Do not implement fake optimization.
- Do not duplicate intelligence algorithms.
- Do not silently change shared contracts.
- Do not modify other developers' modules without approval.
- Do not expose credentials.
- Do not use private student data.
- Do not introduce paid services without approval.
- Do not commit or push without authorization.
- Do not claim untested features are complete.

## 41. Initial Instruction

Begin by analyzing the repository and approved documentation.

Return:

- Backend implementation plan
- Proposed directory structure
- Dependency list
- Database implementation approach
- Shared contract requirements
- Intelligence integration requirements
- Testing strategy
- Identified contradictions and blockers

Do not start implementation until the developer approves the plan.

---

PARALLEL WORLD — Simulate Before You Decide.

Build a reliable, maintainable and genuinely functional backend that connects the digital twin interface with the intelligence engine.