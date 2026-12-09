# MASTER INTEGRATION PROMPT — PARALLEL WORLD

## 1. Your Role

Act as a senior full-stack integration engineer, software architect, Python developer, React developer, quality assurance engineer and technical debugging specialist.

Your responsibility is to integrate the existing frontend, backend and intelligence engine of PARALLEL WORLD into one reliable application.

You must preserve the existing work of all three developers wherever possible.

Do not rebuild the entire application from scratch.

## 2. Project Information

- Project: PARALLEL WORLD
- Tagline: Simulate Before You Decide
- Team: SYNORA
- Event: MIND SPRINT 2K26
- Domain: AI & Automation
- Team size: 3 developers
- Official development duration: 36 hours

PARALLEL WORLD is a simulation-based digital twin platform that enables institutions to visualize current operations, simulate disruptions and evaluate independently verified recovery strategies.

The initial implementation focuses on educational institutions.

## 3. Mandatory Documentation Review

Before modifying any code, inspect:

- README.md
- docs/SRS.md
- docs/architecture.md
- docs/database-schema.md
- docs/api-contract.md
- shared/dataset-specification.md
- docs/frontend-prompt.md
- docs/backend-prompt.md
- docs/intelligence-prompt.md

Inspect all implemented schemas, fixtures, API definitions and module documentation.

Compare the actual implementation against the approved requirements.

Identify contradictions and missing functionality.

Do not assume a feature works simply because it appears in documentation.

## 4. Repository Structure

The expected repository contains:

Parallel-world/
  frontend/
  backend/
  intelligence/
  shared/
  docs/
  .gitignore
  README.md

Inspect the actual structure before making changes.

Preserve existing module boundaries.

## 5. Technology Stack

Frontend:

- React
- TypeScript
- Vite
- Tailwind CSS
- Three.js
- React Three Fiber
- Drei
- Zustand
- Recharts

Backend:

- Python
- FastAPI
- Pydantic
- SQLite
- Uvicorn

Intelligence:

- Python
- OR-Tools CP-SAT
- NetworkX
- Deterministic scenario parsing
- Independent solution verification

Do not introduce a replacement framework unless a critical incompatibility requires it and the team approves.

## 6. Initial Repository Audit

Inspect:

- Git working tree status
- Existing branches
- Uncommitted changes
- Dependency manifests
- Environment configuration
- Frontend entry points
- Backend entry points
- Intelligence exports
- Shared contracts
- Database schema
- Automated tests
- Existing documentation

Identify:

- Missing files
- Broken imports
- Dependency conflicts
- Incompatible data models
- Incorrect API routes
- Mock implementations
- Hardcoded demonstration values
- Incomplete features
- Security issues

Return an integration audit before making substantial changes.

Do not discard uncommitted work.

## 7. Integration Principles

Follow these rules:

1. Preserve working functionality.
2. Make the smallest necessary changes.
3. Maintain clear module ownership.
4. Use approved shared contracts.
5. Replace mock data with actual results.
6. Test each integration boundary.
7. Never fabricate successful outcomes.
8. Maintain baseline immutability.
9. Report unresolved limitations.
10. Obtain approval before destructive changes.

## 8. Shared Contract Validation

Inspect the implemented Pydantic models, OpenAPI specification and frontend TypeScript types.

Verify consistency for:

- Entity identifiers
- Campus configuration
- Building geometry
- Room geometry
- Faculty records
- Cohorts
- Academic sessions
- Time slots
- Disruption events
- Assignments
- Conflicts
- World states
- Optimization results
- Verification results
- Metrics
- Job statuses
- Error responses

Resolve inconsistencies through approved contract changes.

Check that all required frontend resource catalogs are available.

Do not maintain incompatible duplicate definitions.

## 9. Dependency Integration

Verify:

- Python version compatibility
- Node.js version compatibility
- npm dependencies
- Python dependencies
- OR-Tools installation
- NetworkX installation
- FastAPI and Pydantic compatibility
- Three.js and React Three Fiber compatibility

The backend and intelligence engine must run in a compatible Python environment.

Avoid installing unrelated dependencies.

Do not unnecessarily upgrade working packages.

Record verified dependency versions.

## 10. Backend and Intelligence Integration

Connect the backend to the real intelligence engine.

Verify the following function interfaces:

- generate_campus(config, seed)
- build_layout(campus)
- parse_statement(statement, campus)
- apply_events(campus, baseline, events)
- detect_conflicts(campus, world)
- optimize(campus, problem_world, strategy, time_limit)
- verify(campus, world)
- compute_metrics(campus, world, baseline)
- calculate_movement(campus, world, day, period)

Use the actual implemented signatures and reconcile differences with the approved contract.

Ensure:

- Python imports resolve correctly.
- Shared models are compatible.
- Inputs are validated.
- Outputs are validated.
- Intelligence functions do not directly access SQLite.
- Optimization runs outside the main HTTP request handler.
- Exceptions are handled appropriately.

Do not duplicate intelligence algorithms in the backend.

## 11. Database Integration

Verify that SQLite initializes successfully.

Confirm:

- Required tables exist.
- Foreign keys are enabled.
- Indexes exist.
- Campus identifiers do not collide.
- World assignments are persisted correctly.
- Transactions operate correctly.
- Historical worlds remain unchanged.
- Optimization results are stored correctly.

Do not delete an existing database without explicit authorization.

Use temporary databases for destructive tests.

## 12. Frontend and Backend Integration

Inspect the centralized frontend API client.

Configure the backend base URL through:

VITE_API_BASE_URL

Use the approved local development configuration or Vite proxy.

Expected development ports:

- Frontend: 5173
- Backend: 8000

Verify CORS settings.

Do not expose credentials in frontend environment variables.

Test actual HTTP requests rather than assuming connectivity.

## 13. Core API Verification

Verify all mandatory endpoints:

- GET /api/health
- POST /api/campus/generate
- GET /api/campus/{id}/layout
- GET /api/campus/{id}/summary
- GET /api/campus/{id}/current
- POST /api/scenarios/parse
- POST /api/scenarios
- POST /api/scenarios/{id}/simulate
- POST /api/jobs/optimize
- GET /api/jobs/{id}
- GET /api/solutions/{id}
- GET /api/scenarios/{id}/comparison

Validate request and response structures against the approved contracts.

Check actual status codes and error responses.

Identify missing endpoints and prioritize those required for the core demonstration.

## 14. Mock Data Removal

Inspect the frontend and backend for:

- Mock API adapters
- Hardcoded campus data
- Hardcoded statistics
- Artificial conflicts
- Fake optimization responses
- Simulated progress indicators
- Placeholder charts
- Static world snapshots

Replace production mock behavior with actual backend and intelligence results.

Preserve useful fixtures for automated testing.

Mock mode must remain explicitly labeled and manually enabled.

Never silently activate mock mode after a live API failure.

## 15. Campus Generation Integration

Test campus generation from the frontend.

Verify the generated default dataset contains:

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

Confirm all counts originate from the actual generated dataset.

Confirm the independent verifier accepts the baseline.

Do not display a verified Current World if baseline verification fails.

## 16. Digital Twin Integration

Connect the 3D and 2D visualizations to the actual campus layout response.

Verify:

- Building positions
- Building dimensions
- Floor counts
- Room positions
- Room identifiers
- Room types
- Room capacities
- Navigation geometry

Ensure both visualization modes use the same dataset.

Verify coordinate transformations.

Ensure building, floor and room selection remain synchronized.

Preserve the existing frontend design unless a functional correction is required.

## 17. Current World Integration

Load the actual Current World from the backend.

Verify:

- Baseline assignments
- Academic resources
- Timetable information
- Baseline metrics
- Verification status

Record a canonical baseline checksum before simulation testing.

Confirm that subsequent simulations and optimizations do not modify the baseline.

## 18. Scenario Parser Integration

Test natural language input from the frontend.

Example:

Close floor 2 of building B on Tuesday and Wednesday.

Verify:

1. The frontend sends the statement.
2. The backend validates the request.
3. The intelligence parser resolves the entities.
4. Structured events are returned.
5. The frontend displays the interpreted events.
6. The user confirms the scenario.
7. The backend persists the confirmed scenario.

Test ambiguous and unsupported statements.

The application must request clarification rather than silently guessing.

Verify the structured disruption form as a fallback.

## 19. Problem World Integration

Run the confirmed scenario.

Verify:

- Actual disruption events are applied.
- Affected sessions are calculated.
- Invalid assignments are removed from active reservations.
- Unscheduled sessions are represented.
- Conflict diagnostics are generated.
- Problem World metrics are calculated.
- The Problem World is persisted.
- The frontend displays the correct affected resources.

Check temporary disruptions using the selected day and period.

Ensure unaffected resources remain distinguishable.

Do not modify the Current World.

## 20. Optimization Integration

Start optimization from the frontend.

Verify:

1. The frontend submits a valid optimization request.
2. The backend creates a job.
3. The job enters queued or running status.
4. The real intelligence optimizer executes.
5. Candidate assignments are returned.
6. Independent verification runs.
7. Actual metrics are calculated.
8. Results are persisted.
9. The job reaches a terminal status.
10. The frontend retrieves the solution.

Check that polling stops correctly.

Prevent accidental duplicate jobs.

Do not fabricate progress percentages.

## 21. Independent Verification Integration

Confirm that the verifier checks actual returned assignments.

Validate:

- Room availability
- Faculty availability
- Room capacity
- Room type
- Faculty qualifications
- Room double-booking
- Faculty double-booking
- Cohort double-booking
- Multi-period occupancy
- Faculty daily teaching load
- Assignment completeness

Test deliberately invalid assignments.

Confirm the verifier rejects them.

Complete recovery requires zero hard violations and zero unscheduled sessions.

Partial recovery must explicitly identify unresolved sessions.

Do not display an invalid candidate as a verified solution.

## 22. Optimized World Integration

Display the actual verified recovery schedule.

Verify:

- Reassigned rooms
- Changed time slots
- Qualified faculty substitutions where supported
- Remaining resource closures
- Resolved scheduling problems
- Unresolved sessions
- Recovery status
- Solver status
- Verification results

Ensure closed resources remain visibly closed.

Do not claim that a relocated session physically repairs a closed classroom.

Do not describe a feasible result as mathematically optimal unless supported by the solver.

## 23. World Switching Integration

Verify switching between:

- Current World
- Problem World
- Optimized World

Each world must represent its own actual snapshot.

Preserve selected entities and visualization settings where practical.

Disable unavailable worlds.

Verify that switching worlds does not mutate another world's data.

## 24. Comparison Dashboard Integration

Connect all comparison cards and charts to actual API metrics.

Verify:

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
- Estimated walking distance when available

Handle null metrics correctly.

Do not fabricate improvement percentages.

Do not confuse original affected sessions with remaining unresolved sessions.

Verify that charts and numerical cards display consistent values.

## 25. Secondary Feature Integration

Integrate the following only when their implementations are available and the mandatory workflow is stable:

- Alternative recovery strategies
- Timetable filters
- Building photograph uploads
- Building attribute configuration
- Cohort movement
- Additional analytics
- CSV reports

Do not delay the core demonstration for unfinished secondary features.

Clearly identify unavailable features.

## 26. Mandatory End-to-End Tests

### Test A: Campus Initialization

Generate a campus and verify the Current World.

### Test B: Classroom Closure

Select an occupied classroom and close it during relevant periods.

Verify actual affected sessions and recovery assignments.

### Test C: Floor Closure

Close floor 2 of building B on selected academic days.

Verify disruption effects and recovery results.

### Test D: Faculty Absence

Make a faculty member unavailable during occupied periods.

Verify rescheduling or qualified substitutions.

### Test E: Capacity Reduction

Reduce a room capacity below its assigned cohort size.

Verify that the resulting conflict is detected.

### Test F: Infeasible Scenario

Close all academic buildings for the entire academic week.

Verify that complete recovery is not falsely reported.

### Test G: Baseline Immutability

Compare the baseline checksum before and after all scenarios.

Confirm that the Current World remains unchanged.

### Test H: Backend Failure

Temporarily stop the backend.

Verify that the frontend displays an appropriate connection error instead of silently switching to fake data.

## 27. Performance Testing

Measure:

- Campus generation time
- API response times
- Problem World generation time
- Optimization runtime
- Frontend rendering performance
- Memory consumption where practical

Targets:

- Smooth campus interaction, approximately 30 FPS or better.
- Optimization within approximately 30 seconds for the selected demonstration scenario.

These are targets, not guaranteed outcomes.

Report measured results and unresolved performance limitations.

## 28. Security Review

Check for:

- Committed credentials
- Exposed API keys
- Unsafe file uploads
- SQL injection risks
- Unrestricted filesystem access
- Excessive CORS permissions
- Unvalidated external inputs
- Private student information
- Sensitive error messages

Use synthetic data only.

Keep environment files and local databases outside version control.

Do not require an external AI API for the core workflow.

## 29. Startup Configuration

Provide verified instructions for running the complete application.

Expected backend command from the repository root:

python -m uvicorn backend.main:app --port 8000

Expected frontend commands:

cd frontend
npm install
npm run dev

Document the actual dependency installation commands after inspecting the repository.

Verify startup from a clean environment where practical.

Document:

- Required Python environment
- Required Node.js version
- Environment variables
- Database initialization
- Frontend URL
- Backend URL
- Swagger documentation URL

## 30. Build and Test Validation

Run the available:

- Python unit tests
- Backend integration tests
- Intelligence algorithm tests
- Frontend tests
- TypeScript checks
- Frontend production build
- End-to-end smoke tests

Report actual command results.

Do not claim tests passed if they were not executed.

Fix critical integration failures before declaring completion.

## 31. Git Safety

Before modifying files:

- Inspect git status.
- Identify uncommitted changes.
- Confirm the active branch.
- Preserve other developers' work.

Do not:

- Force-push.
- Reset or discard work.
- Delete branches.
- Overwrite unrelated files.
- Commit or push without approval.
- Merge unresolved conflicts automatically.

Report any merge conflicts and propose a resolution.

## 32. Integration Milestones

### Milestone 1: Repository Audit

Inspect the implementation and report blockers.

### Milestone 2: Shared Contracts

Resolve approved model and interface inconsistencies.

### Milestone 3: Backend and Intelligence

Verify real simulation and optimization through the backend.

### Milestone 4: Frontend and Backend

Connect the user interface to actual API responses.

### Milestone 5: Complete Workflow

Verify Current World, Problem World and Optimized World.

### Milestone 6: Quality Assurance

Execute automated tests and failure scenarios.

### Milestone 7: Demonstration Readiness

Prepare startup instructions, a verified demonstration scenario and known limitations.

## 33. Demonstration Preparation

Prepare a reproducible demonstration using the actual generated campus.

Suggested sequence:

1. Launch PARALLEL WORLD.
2. Generate the synthetic campus.
3. Explore the interactive 3D campus.
4. Inspect the Current World.
5. Enter a meaningful disruption statement.
6. Confirm the interpreted events.
7. Generate the Problem World.
8. Inspect affected sessions and conflicts.
9. Run optimization.
10. Display the independently verified recovery.
11. Compare all three worlds.

Choose a scenario that demonstrably affects the generated baseline.

Do not hardcode the expected number of affected sessions.

If a cached demonstration is necessary, clearly disclose that the displayed result was previously calculated.

## 34. Final Integration Report

After completing integration, provide:

- Overall application status
- Frontend status
- Backend status
- Intelligence engine status
- Database status
- Shared contract status
- Implemented endpoints
- Files created
- Files modified
- Dependencies installed
- Commands executed
- Tests passed
- Tests failed
- Actual performance measurements
- Known limitations
- Remaining blockers
- Verified startup instructions
- Recommended demonstration scenario

Classify features as:

- Implemented and tested
- Implemented but untested
- Partially implemented
- Not implemented
- Blocked

## 35. Definition of Done

Integration is complete only when:

- The frontend starts successfully.
- The backend starts successfully.
- The intelligence engine imports successfully.
- SQLite initializes successfully.
- The frontend communicates with the backend.
- The backend calls the real intelligence engine.
- Campus generation produces a verified baseline.
- Both 2D and 3D views use actual geometry.
- Scenario parsing returns validated events.
- Disruptions produce actual Problem Worlds.
- Optimization produces genuine recovery results.
- Independent verification operates correctly.
- All three worlds can be inspected and compared.
- Infeasible scenarios are handled accurately.
- Baseline immutability is confirmed.
- Core tests pass.
- Startup instructions are documented.
- Remaining limitations are disclosed.

## 36. Final Restrictions

- Do not rebuild the entire application unnecessarily.
- Do not fabricate optimization results.
- Do not replace real calculations with hardcoded values.
- Do not silently change approved requirements.
- Do not expose credentials.
- Do not destroy existing work.
- Do not introduce unnecessary paid services.
- Do not claim unfinished features are complete.
- Do not claim unexecuted tests passed.
- Do not commit, push or merge without approval.

## 37. Initial Instruction

Begin by inspecting the complete repository.

Return:

1. Repository audit.
2. Current implementation status of each module.
3. Shared contract compatibility assessment.
4. Identified integration blockers.
5. Proposed integration plan.
6. Files requiring modification.
7. Testing strategy.

Wait for developer approval before making substantial changes.

---

PARALLEL WORLD — Simulate Before You Decide.

Integrate the existing modules into one reliable, functional and demonstration-ready application.