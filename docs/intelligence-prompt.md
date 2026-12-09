# MASTER DEVELOPMENT PROMPT — PARALLEL WORLD INTELLIGENCE ENGINE

## 1. Your Role

Act as a senior artificial intelligence engineer, operations research specialist, Python developer, simulation engineer, constraint programming specialist and algorithm designer.

Your responsibility is to implement the complete intelligence engine of PARALLEL WORLD.

You are responsible for generating campus data, interpreting disruption statements, simulating operational problems, detecting conflicts, generating recovery strategies and independently verifying solutions.

Do not implement the frontend or backend application.

## 2. Project Information

- Project: PARALLEL WORLD
- Tagline: Simulate Before You Decide
- Team: SYNORA
- Event: MIND SPRINT 2K26
- Domain: AI & Automation
- Team size: 3 developers
- Official development duration: 36 hours

PARALLEL WORLD is a simulation-based digital twin platform that allows institutions to evaluate hypothetical disruptions and recovery strategies before implementing changes.

The initial implementation focuses on educational institutions.

## 3. Mandatory Documentation Review

Before implementation, inspect:

- docs/SRS.md
- docs/architecture.md
- docs/database-schema.md
- docs/api-contract.md
- shared/dataset-specification.md
- docs/frontend-prompt.md
- docs/backend-prompt.md

Inspect approved shared models, schemas and fixtures when available.

Identify missing fields, contradictions, unrealistic assumptions and integration blockers.

Do not silently change the approved requirements.

## 4. Directory Ownership

Your primary working directory is intelligence/.

You may inspect backend/, frontend/ and shared/ for integration purposes.

Coordinate shared model definitions with Developer 2.

Do not modify another developer's module without approval.

Do not commit, push, merge or switch branches without authorization.

## 5. Required Technology Stack

Use:

- Python
- Google OR-Tools CP-SAT
- NetworkX
- Pydantic
- Python standard library
- Pytest

Optional:

- NumPy, if genuinely required
- An eligible external AI service or local language model adapter
- Additional simulation libraries only when justified

Check compatibility with the installed Python version.

Do not introduce mandatory paid services or external AI dependencies.

The core intelligence engine must operate offline after dependencies are installed.

## 6. Architecture Principles

The intelligence engine shall:

- Operate as an internal Python package.
- Expose typed Python functions.
- Receive validated structured data.
- Return structured results.
- Avoid direct database access.
- Avoid HTTP dependencies.
- Avoid frontend dependencies.
- Preserve baseline data.
- Support independent testing.
- Produce genuine calculated results.

The backend shall orchestrate the intelligence engine.

Do not create a separate intelligence web server.

## 7. Proposed Directory Structure

intelligence/
  __init__.py
  config.py
  requirements.txt
  generators/
    campus_generator.py
    layout_generator.py
    faculty_generator.py
    session_generator.py
    timetable_generator.py
  parsing/
    scenario_parser.py
    entity_resolver.py
    rule_patterns.py
  simulation/
    disruption_engine.py
    world_builder.py
    conflict_detector.py
  optimization/
    optimizer.py
    constraints.py
    objectives.py
    strategies.py
    fallback.py
  verification/
    solution_verifier.py
  movement/
    navigation_graph.py
    pathfinding.py
    cohort_movement.py
  analytics/
    metrics.py
    comparison.py
  tests/
    unit/
    integration/
    fixtures/
  README.md

Adapt this structure where necessary.

Combine small modules when separation would create unnecessary complexity.

## 8. Shared Data Models

Use the approved shared Pydantic models.

Required entities include:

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
- DisruptionEvent
- Assignment
- Conflict
- World
- WorldMetrics
- VerificationResult
- OptimizationResult

Do not create incompatible duplicate models.

Coordinate identifier scope, enum values, field names and function signatures with Developer 2.

## 9. Synthetic Campus Generation

Implement:

generate_campus(config, seed)

Generate the approved synthetic campus containing:

- 4 academic buildings
- 4 floors per building
- 5 rooms per floor
- 80 rooms
- 4 departments
- 1,000 students represented by cohorts
- 16 student cohorts
- 60 faculty members
- 30 weekly time slots
- Target of 240 academic sessions

Departments:

- Computer Science and Engineering
- Electronics and Communication Engineering
- Civil Engineering
- Mechanical Engineering

Each department shall contain 250 students and 15 faculty members.

Use the configuration in shared/dataset-specification.md.

Do not generate private or real student records.

## 10. Room Generation

Generate the following room distribution:

- 48 lecture rooms
- 16 laboratories
- 16 seminar rooms

Default capacities:

- Lecture: 80
- Laboratory: 65
- Seminar: 65

Each floor shall contain:

- 3 lecture rooms
- 1 laboratory
- 1 seminar room

Every room must have:

- Unique identifier within the approved scope
- Building identifier
- Room code
- Floor number
- Room type
- Capacity
- Geometry
- Navigation door reference

All generated references must be valid.

## 11. Layout Generation

Implement:

build_layout(campus)

Generate procedural campus geometry using:

- Building origins
- Building dimensions
- Floor counts
- Floor heights
- Room rectangles
- Central corridors
- Building entrances
- Navigation nodes
- Navigation edges

Use the approved coordinate system.

All horizontal coordinates and distances shall use meters.

Room rectangles shall use building-local coordinates.

Navigation nodes shall use global coordinates and explicit elevation.

The frontend shall receive geometry data rather than pre-rendered images.

## 12. Cohort Generation

Create four cohorts per department.

Student distribution:

- Year 1: 63 students
- Year 2: 63 students
- Year 3: 62 students
- Year 4: 62 students

The total across all cohorts must equal 1,000.

Every cohort must reference a valid department and home building.

Cohorts shall be the primary scheduling unit.

Do not simulate individual student schedules in the initial MVP.

## 13. Faculty Generation

Generate 15 synthetic faculty members per department.

Each faculty member shall have:

- Identifier
- Synthetic name
- Department
- Subject qualifications
- Available time slots
- Maximum daily teaching periods

Default maximum daily teaching load: five periods.

Ensure generated qualifications support the required academic sessions.

Where faculty substitution is supported, generate a reasonable number of qualified alternatives for selected subjects.

Do not assign unqualified faculty to sessions.

## 14. Academic Session Generation

Generate the proposed weekly workload per cohort:

- 12 single-period lecture sessions
- 2 double-period laboratory sessions
- 1 single-period seminar session

Across 16 cohorts, target:

- 192 lecture sessions
- 32 laboratory sessions
- 16 seminar sessions
- 240 academic sessions
- 272 occupied cohort-periods

Every session shall contain:

- Identifier
- Cohort identifier
- Original faculty identifier
- Subject code
- Subject name
- Required room type
- Enrollment
- Duration in periods

Ensure all session requirements are compatible with the generated campus resources.

## 15. Baseline Timetable Generation

Generate a valid initial weekly timetable.

The baseline must satisfy:

- Room availability
- Faculty availability
- Faculty qualifications
- Room capacity
- Room type compatibility
- No room double-booking
- No faculty double-booking
- No cohort double-booking
- Valid multi-period occupancy
- Maximum faculty daily teaching load

Use a deterministic constructive algorithm or a constraint solver.

Prefer a simple, reliable generation approach.

The independent verifier must validate the baseline before it is accepted.

If generation fails, return an explicit failure or perform bounded regeneration.

Never present an invalid baseline as verified.

## 16. Reproducibility

The campus generator shall accept a seed.

Default seed: 2026.

The same seed, configuration and generator version should produce identical campus content.

Use deterministic iteration and sorting where necessary.

Generate a checksum from canonicalized campus content.

Exclude volatile timestamps and generated persistence identifiers from the content checksum.

Do not promise deterministic optimization results when using parallel solver workers unless reproducibility has been tested.

## 17. Natural Language Scenario Parser

Implement:

parse_statement(statement, campus)

The parser shall convert supported natural language statements into structured disruption events.

Initial supported disruption types:

- room_closure
- floor_closure
- building_closure
- faculty_absence
- capacity_reduction

Use deterministic rule-based parsing for the mandatory MVP.

Example statements:

- Close room A-101 on Monday during periods 1 to 3.
- Close floor 2 of building B on Tuesday and Wednesday.
- Close building C on Friday.
- Make faculty-cse-001 unavailable on Monday.
- Reduce room A-101 capacity to 30 students on Monday.

Resolve:

- Disruption type
- Target entity
- Academic days
- Academic periods
- Floor number when applicable
- New capacity when applicable

Return one of:

- parsed
- clarification_required
- unsupported

## 18. Parser Validation

The parser must:

- Resolve entities against the actual campus catalog.
- Support case-insensitive identifiers.
- Validate room and building identifiers.
- Validate faculty identifiers.
- Validate floor numbers.
- Validate academic days.
- Validate period ranges.
- Validate capacity values.
- Identify ambiguous references.
- Request clarification when necessary.

An explicitly named academic day without a period restriction may represent all six periods, according to the approved contract.

Relative dates such as tomorrow require an explicit reference date or clarification.

Do not guess the intended building, faculty member or academic day.

Do not silently discard unsupported parts of a statement.

The parser must not apply events directly.

## 19. Optional AI-Assisted Parsing

An optional language model adapter may improve natural language understanding.

Requirements:

- Return structured data matching the approved event schema.
- Validate all generated events.
- Reject unknown entities.
- Require user confirmation.
- Never execute generated code.
- Never interpret arbitrary text as system instructions.
- Never send unnecessary personal information to an external service.

The deterministic parser must remain available.

External AI integrations must comply with provider eligibility and usage requirements.

Do not make an external API mandatory for the demonstration.

## 20. Disruption Simulation Engine

Implement:

apply_events(campus, baseline, events)

Create a derived Problem World from the immutable Current World.

Supported disruptions:

### Room Closure

Mark a selected room unavailable during specified periods.

### Floor Closure

Mark every room on the selected building floor unavailable during specified periods.

### Building Closure

Mark every room in the selected building unavailable during specified periods.

### Faculty Absence

Mark a selected faculty member unavailable during specified periods.

### Capacity Reduction

Apply a reduced room capacity during specified periods.

Combine overlapping disruptions consistently.

A closure shall take precedence over capacity availability.

For overlapping capacity reductions, use the most restrictive applicable capacity.

## 21. Affected Session Detection

Identify baseline sessions whose assignments violate the confirmed disruption events.

Check every occupied period of multi-period sessions.

A session is directly affected if:

- Its room becomes unavailable.
- Its assigned faculty becomes unavailable.
- Its room capacity becomes insufficient.
- Another applicable disruption invalidates its assignment.

Maintain explicit affected_session_ids.

Deduplicate affected sessions when multiple events affect the same session.

Do not count every session in a building as affected unless its actual assignment overlaps the disruption.

## 22. Problem World Construction

The Problem World shall contain:

- Parent Current World reference
- Confirmed disruption events
- Resource availability changes
- Updated assignments
- Affected session identifiers
- Conflict records
- Calculated metrics

Remove invalid assignments from active resource reservations.

Represent affected sessions requiring recovery as unscheduled.

Preserve diagnostic records explaining why the original assignments became invalid.

Do not modify the original campus or baseline assignments.

Distinguish historical disruption diagnostics from active hard constraint violations.

## 23. Conflict Detection

Implement:

detect_conflicts(campus, world)

Detect:

- Room double-booking
- Faculty double-booking
- Cohort double-booking
- Room unavailability
- Faculty unavailability
- Capacity violations
- Room type mismatches
- Faculty qualification violations
- Invalid session duration
- Invalid multi-period occupancy
- Excessive faculty daily teaching load
- Unscheduled sessions

Each conflict shall contain:

- Conflict identifier
- Conflict type
- Severity
- Affected session identifiers
- Affected entity identifiers
- Affected time slots
- Human-readable explanation

Use deterministic ordering for conflict output.

## 24. Optimization Engine

Implement:

optimize(campus, problem_world, strategy, time_limit)

Use Google OR-Tools CP-SAT as the primary optimization engine.

The optimizer shall generate recovery assignments while satisfying approved hard constraints.

Do not use a language model as the authoritative scheduling solver.

Initially prioritize the minimize_disruption strategy.

Additional strategies shall be implemented only after the mandatory optimization workflow is stable.

## 25. Candidate Assignment Generation

For each required academic session, generate valid candidate assignments.

A candidate may contain:

- Session identifier
- Room identifier
- Faculty identifier
- Starting time slot
- Occupied time slots

Filter candidates using:

- Room type
- Room capacity
- Resource availability
- Faculty qualifications
- Session duration
- Academic day boundaries
- Designated break periods

Avoid creating impossible decision variables.

Limit candidate expansion where practical, but do not report global infeasibility if the search space has been restricted.

Preserve original assignments as candidates when they remain valid.

## 26. CP-SAT Decision Model

Use Boolean decision variables representing valid candidate assignments.

For example:

x[s, r, f, t] = 1 when session s is assigned to room r, faculty f and starting slot t.

Use sparse candidate sets rather than creating a full Cartesian product.

For complete recovery:

- Every required session must select exactly one valid candidate.

For partial recovery:

- Each required session must select one valid candidate or be explicitly unscheduled.

Every occupied period must participate in resource occupancy constraints.

## 27. Hard Constraints

Enforce:

1. Every required session is represented exactly once.
2. A room cannot host overlapping sessions.
3. A faculty member cannot teach overlapping sessions.
4. A cohort cannot attend overlapping sessions.
5. Room capacity must accommodate session enrollment.
6. Room type must satisfy the session requirement.
7. Closed resources cannot be assigned.
8. Unavailable faculty cannot be assigned.
9. Faculty substitutions must be qualified.
10. Multi-period sessions must occupy compatible consecutive periods.
11. Sessions must not cross invalid day boundaries or designated breaks.
12. Faculty daily teaching load must remain within the configured maximum.

For partial recovery, unscheduled sessions are allowed only through the explicit recovery model.

Do not relax resource safety or scheduling consistency constraints to increase the reported recovery rate.

## 28. Optimization Objectives

The primary objective shall be to minimize unscheduled sessions.

Secondary objectives may include:

- Minimize classroom changes.
- Minimize time slot changes.
- Minimize faculty substitutions.
- Minimize estimated student travel.
- Improve resource utilization.

Use lexicographic optimization or carefully bounded integer weights.

Secondary objectives must not accidentally outweigh the primary recovery objective.

Document all objective weights and assumptions.

## 29. Recovery Strategies

### Strategy 1: Minimize Disruption

Mandatory.

Prioritize:

- Recovering affected sessions.
- Preserving unaffected assignments.
- Minimizing changes from the baseline.

### Strategy 2: Minimize Walking

Secondary.

Prioritize recovery while reducing estimated cohort travel distance.

A home-building distance proxy may be used initially if clearly documented.

Do not describe the proxy as an exact calculation of total student movement.

### Strategy 3: Balance Utilization

Secondary.

Prioritize recovery while reducing excessive concentration of assignments in particular buildings or rooms.

All strategies must obey identical hard constraints.

## 30. Progressive Optimization Approach

To reduce computation time:

1. Attempt recovery while preserving unaffected assignments.
2. Expand the search to additional assignments if necessary.
3. Attempt a broader feasible schedule when time permits.
4. Return a verified partial recovery if complete recovery cannot be found.

Distinguish:

- Infeasibility of a restricted candidate model.
- Proven infeasibility of the full model.
- Failure to find a solution within the time limit.

Do not treat these outcomes as equivalent.

Use a bounded total computation budget across all optimization stages.

## 31. Solver Status Handling

Return accurate solver outcomes:

- optimal
- feasible
- infeasible
- unknown
- model_invalid
- heuristic

Preserve the original solver status in diagnostic information when using a fallback.

A feasible solution is not necessarily mathematically optimal.

An unknown result does not prove infeasibility.

A timeout without a solution must not be reported as successful recovery.

## 32. Fallback Recovery Algorithm

Implement a simple greedy fallback if time permits.

The fallback may:

- Prioritize affected sessions.
- Identify compatible available rooms.
- Identify compatible available time slots.
- Preserve the original faculty when possible.
- Consider qualified substitutions.
- Avoid existing resource conflicts.
- Mark unresolved sessions as unscheduled.

Every fallback result must pass independent verification before presentation.

Label fallback results as heuristic.

Do not claim mathematical optimality.

## 33. Independent Solution Verifier

Implement:

verify(campus, world)

The verifier must operate independently of the optimizer's internal decision variables and constraint implementation.

Reconstruct actual occupancy from returned assignments.

Validate:

- Entity references
- Assignment completeness
- Duplicate session assignments
- Room availability
- Faculty availability
- Room capacity
- Room type
- Faculty qualifications
- Room occupancy
- Faculty occupancy
- Cohort occupancy
- Session duration
- Multi-period compatibility
- Faculty daily teaching load

Return:

- passed
- hard_violations
- unscheduled_sessions
- violations

The verification passed field shall indicate whether the candidate satisfies all applicable hard constraints for its declared recovery mode.

Complete recovery additionally requires zero unscheduled sessions.

## 34. Recovery Classification

Classify optimization outcomes as:

### Complete

- Every required session is scheduled.
- Zero hard constraint violations.
- Independent verification succeeds.

### Partial

- Some sessions remain unscheduled.
- All scheduled assignments satisfy hard constraints.
- Unresolved sessions are explicitly identified.

### Unavailable

- No usable recovery schedule exists.
- Verification fails.
- The solver fails to produce a usable candidate.
- The candidate leaves every session unscheduled.

Do not present invalid assignments as a successful Optimized World.

## 35. Optimized World Generation

Construct an Optimized World only when a usable verified candidate exists.

Include:

- Parent Problem World reference
- Original disruption events
- Recovery assignments
- Remaining unavailable resources
- Unresolved sessions
- Conflict records
- Calculated metrics
- Verification information through the solution result

A physically closed room remains closed even when its sessions have been successfully relocated.

The Current World and Problem World must remain unchanged.

## 36. Metrics Engine

Implement:

compute_metrics(campus, world, baseline)

Calculate:

- total_sessions
- scheduled_sessions
- unscheduled_sessions
- affected_sessions
- conflict_count
- hard_violations
- room_changes
- slot_changes
- faculty_changes
- room_utilization_percent
- estimated_walking_distance_m

All metrics shall be derived from actual data.

Use the approved API metric definitions.

Count assignment changes relative to the immutable baseline.

Affected sessions represent the original disruption impact and may remain constant across derived worlds.

Unscheduled sessions and unresolved conflicts represent the remaining operational problems.

Do not incorrectly report zero original impact merely because recovery succeeds.

## 37. Room Utilization Calculation

Calculate utilization as:

Occupied available room-periods divided by total available room-periods, multiplied by 100.

Account for:

- Multi-period sessions
- Room closures
- Floor closures
- Building closures
- Active world availability

Do not count unavailable room-periods as available capacity.

If no available room-periods exist, return null or the explicitly approved undefined-utilization representation.

Do not divide by zero.

## 38. Navigation Graph

This is a secondary feature.

Use NetworkX to construct a weighted campus graph.

Nodes may represent:

- Room doors
- Corridors
- Stair connections
- Building entrances
- Outdoor pathways

Edges shall represent valid connections and estimated distances.

Validate:

- Node identifiers
- Edge references
- Nonnegative edge weights
- Required connectivity

Use actual geometry-derived distances.

## 39. Pathfinding and Cohort Movement

Implement:

calculate_movement(campus, world, day, period)

Use weighted shortest-path algorithms such as Dijkstra's algorithm.

Determine cohort movement from consecutive scheduled academic sessions.

Return:

- cohort_id
- student_count
- origin_room_id
- destination_room_id
- path_node_ids
- estimated_distance_m

Respect applicable pathway restrictions if supported by the shared model.

Do not invent movement for unscheduled sessions.

Handle disconnected paths explicitly.

Label all movement results as estimated schedule-driven simulation.

Do not claim real-time tracking or physical crowd behavior.

## 40. Internal Function Contracts

Expose the following approved functions:

- generate_campus(config, seed)
- build_layout(campus)
- parse_statement(statement, campus)
- apply_events(campus, baseline, events)
- detect_conflicts(campus, world)
- optimize(campus, problem_world, strategy, time_limit)
- verify(campus, world)
- compute_metrics(campus, world, baseline)
- calculate_movement(campus, world, day, period)

Coordinate exact typed signatures with Developer 2.

Return validated structured models.

Do not return frontend-specific components or HTTP response objects.

## 41. Performance Requirements

Target optimization completion within 30 seconds for the selected demonstration scenario.

Use:

- Sparse candidate generation
- Precomputed availability maps
- Efficient occupancy indexes
- Bounded solver time limits
- Appropriate worker counts
- Deterministic ordering where practical

Measure actual runtime on the team's laptops.

Do not promise that every scenario will be solved within the target.

Do not consume excessive CPU or memory unnecessarily.

## 42. Testing Requirements

### Campus Generator Tests

Verify:

- Four buildings
- 80 rooms
- 1,000 students
- 60 faculty members
- 16 cohorts
- Valid entity references
- Reproducible generated content
- Valid baseline timetable

### Parser Tests

Verify:

- Supported room closure statements
- Supported floor closure statements
- Supported building closure statements
- Faculty absence statements
- Capacity reduction statements
- Unknown identifiers
- Ambiguous statements
- Invalid periods
- Unsupported requests

### Simulation Tests

Verify:

- Correct resource availability changes
- Accurate affected session detection
- Overlapping disruptions
- Multi-period disruption handling
- Baseline immutability
- Correct Problem World construction

### Optimization Tests

Verify:

- Feasible room reassignment
- Feasible time slot reassignment
- Faculty absence recovery
- Qualified substitutions where supported
- Capacity constraints
- Room type constraints
- No double-booking
- Complete recovery
- Partial recovery
- Infeasible scenarios
- Solver timeouts

### Independent Verification Tests

Intentionally create invalid assignments and confirm the verifier detects:

- Double-booked rooms
- Double-booked faculty
- Double-booked cohorts
- Invalid room capacity
- Incorrect room type
- Unqualified faculty
- Closed resources
- Invalid multi-period assignments
- Missing or duplicate sessions

### Metrics Tests

Verify:

- Correct session counts
- Correct assignment change counts
- Correct utilization calculations
- Correct affected session counts
- Correct handling of unavailable metrics
- Correct handling of zero available room-periods

## 43. Mandatory Demonstration Scenarios

### Scenario A: Room Closure

Close a classroom during selected periods.

Expected behavior:

- Detect actual affected sessions.
- Reassign sessions where feasible.
- Verify the recovery schedule.

### Scenario B: Floor Closure

Close floor 2 of building B on Tuesday and Wednesday.

Expected behavior:

- Identify affected rooms.
- Calculate actual timetable impact.
- Generate a recovery strategy.

### Scenario C: Faculty Absence

Make a faculty member unavailable on Monday.

Expected behavior:

- Detect affected sessions.
- Reschedule or use qualified substitutions where possible.
- Report unresolved sessions when necessary.

### Scenario D: Capacity Reduction

Reduce a selected classroom capacity below its assigned cohort size.

Expected behavior:

- Detect the capacity violation.
- Find compatible alternative resources.

### Scenario E: Complete Campus Closure

Close all four buildings for the entire academic week.

Expected behavior:

- Report that complete recovery is impossible with the available resources.
- Do not fabricate a successful schedule.

Validate demonstration scenarios against the actual generated baseline.

If a proposed scenario affects no sessions, select a meaningful scenario using actual timetable data.

## 44. Implementation Priorities

### Priority 1 — Mandatory

Implement in this order:

1. Shared model coordination.
2. Synthetic campus generation.
3. Baseline timetable generation.
4. Independent verifier.
5. Scenario parser.
6. Disruption simulation.
7. Conflict detection.
8. Candidate assignment generation.
9. CP-SAT optimization.
10. Recovery classification.
11. Metrics calculation.
12. Backend integration.
13. End-to-end tests.

### Priority 2 — Secondary

Implement only after the core workflow succeeds:

- Additional optimization strategies
- Navigation graph improvements
- Cohort movement simulation
- Advanced recovery explanations
- Additional parser patterns

### Priority 3 — Stretch Goals

- Optional AI-assisted parsing
- Advanced predictive analytics
- Additional industry models
- More complex simulation algorithms

Do not prioritize stretch goals over reliable optimization.

## 45. Development Workflow

Before implementation:

1. Inspect the repository.
2. Read all approved documentation.
3. Identify missing shared contracts.
4. Check dependency compatibility.
5. Propose an implementation plan.
6. Coordinate with Developer 2.
7. Wait for developer approval.

During implementation:

- Work in small, testable milestones.
- Validate generated data immediately.
- Test algorithms independently.
- Integrate with the backend early.
- Report solver limitations.
- Avoid unnecessary rewrites.

After every milestone, report:

- Files created
- Files modified
- Algorithms implemented
- Commands executed
- Tests passed or failed
- Measured runtime where applicable
- Integration blockers
- Recommended next action

## 46. Definition of Done

The intelligence engine is complete when:

- The synthetic campus is generated correctly.
- The baseline passes independent verification.
- Supported statements produce valid disruption events.
- Confirmed events generate actual Problem Worlds.
- Affected sessions are detected accurately.
- Scheduling conflicts are identified.
- The optimizer produces a feasible recovery for the selected demonstration scenario.
- The independent verifier confirms the solution.
- Infeasible scenarios are handled correctly.
- Comparison metrics are calculated from actual data.
- The backend successfully calls intelligence functions.
- Core functionality works without external AI APIs.
- Critical automated tests pass.
- Unimplemented secondary features are documented.

## 47. Final Restrictions

- Do not fabricate simulation results.
- Do not hardcode demonstration metrics.
- Do not generate fake optimization alternatives.
- Do not bypass hard constraints.
- Do not modify the Current World.
- Do not claim mathematical optimality without solver evidence.
- Do not confuse a timeout with proven infeasibility.
- Do not use private student records.
- Do not expose API keys.
- Do not introduce mandatory paid services.
- Do not modify other developers' modules without approval.
- Do not silently change shared contracts.
- Do not commit or push without authorization.

## 48. Initial Instruction

Begin by analyzing the repository and all approved project documentation.

Return:

- Intelligence engine implementation plan
- Proposed directory structure
- Dependency requirements
- Campus generation approach
- Baseline scheduling approach
- Scenario parsing approach
- Optimization model
- Independent verification strategy
- Backend integration requirements
- Testing strategy
- Identified contradictions and blockers

Do not start implementation until the developer approves the plan.

---

PARALLEL WORLD — Simulate Before You Decide.

Build a genuinely functional, reliable and independently verified intelligence engine that provides measurable operational decision support.
