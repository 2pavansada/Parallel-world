# SOFTWARE REQUIREMENTS SPECIFICATION

# PARALLEL WORLD
### Simulate Before You Decide

| Project information | Details |
|---|---|
| Project name | PARALLEL WORLD |
| Team name | SYNORA |
| Event | MIND SPRINT 2K26 |
| Domain | AI & Automation |
| Team size | 3 developers |
| Development duration | 36 hours |
| Version | 1.0 |
| Status | Draft — Pending team approval |

---

## 1. Introduction

### 1.1 Purpose

PARALLEL WORLD is an intelligent, simulation-based digital twin platform designed to help organizations evaluate operational disruptions, explore alternative solutions and make informed decisions before implementing changes in the real world.

The initial implementation focuses on educational institutions, particularly college campuses.

### 1.2 Project Vision

Enable organizations to visualize the present, simulate possible problems and evaluate alternative futures within a unified digital environment.

### 1.3 Intended Audience

- Educational institution administrators
- Heads of departments
- Timetable coordinators
- Facility managers
- Project developers
- Hackathon evaluators

---

## 2. Problem Statement

Educational institutions face unexpected operational disruptions such as classroom unavailability, faculty absences, infrastructure maintenance, laboratory closures and changes in student enrollment.

Traditional resource management and timetable systems often require administrators to manually identify conflicts, evaluate alternatives and reorganize schedules.

This process can result in:

- Scheduling conflicts
- Inefficient resource utilization
- Unnecessary classroom changes
- Interrupted academic activities
- Increased administrative workload
- Excessive student movement
- Delayed decision-making

Institutions need an intelligent platform that enables administrators to simulate disruptions, identify their consequences and evaluate feasible recovery strategies before implementing them.

---

## 3. Proposed Solution

PARALLEL WORLD provides an interactive digital representation of an institution where administrators can introduce hypothetical disruptions and evaluate their consequences.

The platform combines:

- Interactive 2D and 3D visualization
- Natural language scenario processing
- Operational simulation
- Constraint-based optimization
- Independent solution verification
- Comparative analytics

The system presents three primary digital worlds.

### 3.1 Current World

Represents the original operational state of the institution, including buildings, classrooms, faculty, students and academic schedules.

### 3.2 Problem World

Represents the institution after applying a hypothetical disruption.

It highlights unavailable resources, affected sessions and operational conflicts.

### 3.3 Optimized World

Represents a proposed recovery strategy generated through constraint-based optimization.

It displays resource reallocations, timetable changes, remaining unresolved problems and measurable improvements.

The Current World must remain unchanged during simulations.

---

## 4. Project Objectives

1. Create an interactive simulation-based campus digital twin.
2. Allow administrators to introduce hypothetical operational disruptions.
3. Automatically identify affected resources and academic sessions.
4. Detect scheduling and resource allocation conflicts.
5. Generate feasible recovery strategies.
6. Independently verify optimization results.
7. Compare operational conditions before and after optimization.
8. Reduce manual decision-making effort.
9. Improve resource allocation efficiency.
10. Establish an extensible foundation for future industry applications.

---

## 5. Project Scope

### 5.1 Initial Campus Specification

The initial prototype shall use a synthetic college campus.

| Entity | Quantity |
|---|---:|
| Academic buildings | 4 |
| Floors per building | 4 |
| Rooms per floor | 5 |
| Total rooms | 80 |
| Students | 1,000 |
| Departments | 4 |
| Students per department | 250 |
| Faculty members | Approximately 60 |
| Academic days per week | 5 |
| Periods per day | 6 |

### Departments

- Computer Science and Engineering
- Electronics and Communication Engineering
- Civil Engineering
- Mechanical Engineering

Rooms may include classrooms, laboratories and seminar rooms with different capacities and resource requirements.

All generated campus information shall be identified as simulated data.

### 5.2 Supported Disruptions

The system shall initially support:

- Classroom closure
- Floor closure
- Building closure
- Faculty unavailability
- Classroom capacity reduction

Enrollment changes and additional disruption types may be implemented after the core system is stable.

### 5.3 Out of Scope for the Initial MVP

- Real-time IoT integration
- Exact photographic 3D reconstruction
- Physical crowd simulation
- Real-time student tracking
- Enterprise authentication
- Multi-user collaboration
- Production cloud deployment
- Full multi-industry implementation

---

## 6. User Roles

### 6.1 Administrator

The administrator is the primary user of the prototype.

Responsibilities include:

- Viewing the digital campus
- Exploring buildings and rooms
- Creating disruption scenarios
- Running simulations
- Requesting optimization
- Comparing recovery strategies
- Reviewing operational analytics
- Exporting reports when available

### 6.2 Future User Roles

- Faculty
- Students
- Department coordinators
- Facility managers

Separate authentication and permissions for these roles are outside the initial MVP.

---

## 7. Functional Requirements

### FR-01: Campus Generation

Priority: Mandatory

The system shall:

- Generate a synthetic campus containing four academic buildings and 80 rooms.
- Assign unique identifiers to campus entities.
- Generate departments, faculty, student cohorts and academic sessions.
- Generate room capacities and room types.
- Generate a valid baseline timetable.
- Support reproducible campus generation using a fixed seed.
- Validate the baseline before presenting it as the Current World.

### FR-02: Interactive 3D Visualization

Priority: Mandatory

The system shall:

- Render buildings, floors, rooms and campus pathways.
- Support camera rotation, zooming and panning.
- Allow building and room selection.
- Allow floor-level inspection.
- Display room identifiers and relevant information.
- Visually distinguish available, unavailable and affected resources.
- Update the visualization when the active world changes.

### FR-03: Interactive 2D Visualization

Priority: Mandatory

The system shall:

- Display a top-down campus layout.
- Display building and floor layouts.
- Allow room selection.
- Synchronize selected entities with the 3D visualization.
- Use the same underlying campus layout data as the 3D visualization.

### FR-04: Current World Management

Priority: Mandatory

The system shall:

- Display the original campus state.
- Display the baseline resource allocation.
- Display baseline timetable information.
- Preserve the original state when disruptions are simulated.
- Allow users to return to the Current World.

### FR-05: Natural Language Scenario Input

Priority: Mandatory

The system shall:

- Accept supported natural language disruption statements.
- Identify disruption types.
- Resolve affected buildings, rooms or faculty.
- Identify relevant days and periods.
- Convert recognized statements into structured disruption events.
- Display interpreted events for user confirmation.
- Request clarification when information is missing or ambiguous.
- Provide a structured form as a fallback.

Example:

"Close floor 2 of building B on Tuesday and Wednesday."

The initial implementation may use deterministic rule-based parsing.

An optional AI language model adapter may improve language understanding but shall not be required for core functionality.

### FR-06: Disruption Simulation

Priority: Mandatory

The system shall:

- Apply confirmed disruption events to a copy of the baseline state.
- Mark affected resources as unavailable.
- Identify affected academic sessions.
- Detect scheduling conflicts.
- Calculate disruption impact.
- Generate the Problem World.
- Preserve the Current World.

### FR-07: Conflict Detection

Priority: Mandatory

The system shall detect:

- Classroom scheduling conflicts
- Faculty scheduling conflicts
- Student cohort scheduling conflicts
- Room capacity violations
- Room type mismatches
- Resource availability violations
- Unscheduled academic sessions
- Invalid multi-period session assignments

Conflict results shall include affected entities and relevant scheduling information.

### FR-08: Problem World Visualization

Priority: Mandatory

The system shall:

- Highlight unavailable rooms and buildings.
- Display affected sessions.
- Display detected conflicts.
- Present disruption impact metrics.
- Allow users to inspect affected resources.
- Clearly distinguish the Problem World from the Current World.

### FR-09: Constraint-Based Optimization

Priority: Mandatory

The system shall generate recovery strategies using available institutional resources.

The optimizer shall consider:

- Classroom availability
- Classroom capacity
- Required room type
- Faculty availability
- Faculty qualifications where substitution is supported
- Student cohort availability
- Academic time slots
- Session duration
- Existing timetable assignments

The optimizer shall attempt to minimize:

- Unscheduled sessions
- Unnecessary room changes
- Unnecessary timetable changes
- Estimated student travel requirements, where supported

The system shall not invent resources or claim that an infeasible schedule has been successfully resolved.

If complete recovery is impossible, the system shall report unresolved sessions.

### FR-10: Independent Solution Verification

Priority: Mandatory

The system shall independently verify every generated solution.

Verification shall check:

- Resource availability
- Room capacity
- Room type compatibility
- Faculty availability
- Faculty qualifications for substitutions
- Room double-booking
- Faculty double-booking
- Cohort double-booking
- Session completeness
- Multi-period occupancy

Only complete schedules satisfying all hard constraints may be presented as fully feasible solutions.

Partial recovery results shall be clearly labeled.

### FR-11: Optimized World Visualization

Priority: Mandatory

The system shall:

- Display proposed resource reallocations.
- Highlight modified classroom assignments.
- Display proposed timetable changes.
- Display verification results.
- Display unresolved sessions, if any.
- Allow comparison with the Current and Problem Worlds.

### FR-12: World Comparison

Priority: Mandatory

The system shall compare:

- Current World
- Problem World
- Optimized World

Comparison metrics shall include:

- Affected academic sessions
- Unscheduled sessions
- Scheduling conflicts
- Hard constraint violations
- Room assignment changes
- Time slot changes
- Resource utilization

All displayed metrics shall be calculated from actual simulation or optimization results.

### FR-13: Alternative Recovery Strategies

Priority: Secondary

The system should generate multiple recovery strategies based on different optimization objectives.

Proposed strategies:

1. Minimize operational disruption.
2. Minimize estimated student walking distance.
3. Balance resource utilization.

Each strategy shall be independently verified.

The system shall display trade-offs without claiming that every strategy is mathematically optimal.

### FR-14: Timetable Visualization

Priority: Secondary

The system should provide:

- Weekly timetable views
- Department filters
- Student cohort filters
- Faculty filters
- Classroom filters
- Highlighting of modified sessions
- Comparison between original and optimized schedules

### FR-15: Building Photograph Upload

Priority: Secondary

The system should:

- Accept permitted building reference photographs.
- Display uploaded photographs.
- Allow users to confirm building attributes.
- Generate procedural geometry from confirmed attributes.
- Clearly label estimated and user-confirmed information.

Supported attributes may include:

- Number of floors
- Building footprint
- Floor height
- Rooms per floor
- Department assignment
- Building appearance

Photographs shall not be presented as sufficient evidence of an exact interior layout.

Any modification affecting room inventory shall trigger timetable and campus data revalidation.

### FR-16: Student Movement Simulation

Priority: Secondary

The system should:

- Represent students using academic cohorts.
- Determine movement based on scheduled academic sessions.
- Calculate paths using the campus navigation graph.
- Animate cohort movement between rooms and buildings.
- Estimate travel distances.
- Compare movement requirements between worlds.

Movement shall be labeled as schedule-driven simulation rather than real-time tracking or physical crowd simulation.

### FR-17: Analytics Dashboard

Priority: Secondary

The system should display:

- Classroom utilization
- Building utilization
- Department-level disruption impact
- Affected academic sessions
- Resolved and unresolved conflicts
- Estimated travel distance
- Optimization runtime
- Recovery strategy comparisons

### FR-18: Reports and Export

Priority: Secondary

The system should allow users to export simulation and optimization results.

Initial export formats may include:

- CSV
- Printable HTML

Reports should contain the scenario, generated results, verification status, campus seed and simulation assumptions.

### FR-19: AI-Assisted Building Attribute Extraction

Priority: Future or Stretch Goal

The system may use an eligible AI vision service or local model to suggest visible building attributes.

All suggested attributes shall require user confirmation.

The system shall remain operational without this feature.

### FR-20: Multi-Industry Expansion

Priority: Future

The architecture should support future adaptation to:

- Hospitals
- Manufacturing facilities
- Warehouses
- Airports
- Corporate offices
- Smart cities

Each industry shall require its own data models, operational rules and optimization constraints.

---

## 8. Non-Functional Requirements

### NFR-01: Performance

- Target at least 30 FPS during normal campus visualization.
- Target optimization completion within 30 seconds for the selected demonstration scenario.
- Display progress or loading feedback during longer operations.
- Handle timeouts without crashing.

Performance targets must be tested on the team's actual laptops.

### NFR-02: Reliability

- Preserve the baseline during simulations.
- Validate scenario inputs.
- Verify generated solutions independently.
- Handle infeasible scenarios gracefully.
- Prevent inconsistent world states.

### NFR-03: Usability

- Provide a clear and intuitive interface.
- Make the three worlds visually distinguishable.
- Provide understandable error messages.
- Provide readable labels and legends.
- Minimize unnecessary user interaction.

### NFR-04: Security and Privacy

- Do not expose API keys in frontend code.
- Do not commit credentials to GitHub.
- Validate uploaded file types and sizes.
- Validate API request data.
- Use synthetic student and faculty information.
- Avoid collecting unnecessary personal information.

### NFR-05: Maintainability

- Maintain separate frontend, backend and intelligence modules.
- Use consistent naming conventions.
- Document public interfaces.
- Maintain shared API contracts.
- Include tests for critical functionality.

### NFR-06: Extensibility

- Support additional disruption types.
- Support additional optimization strategies.
- Support future campus data imports.
- Allow future industry-specific modules.

### NFR-07: Offline Availability

The core demonstration shall operate locally without requiring external AI APIs or internet connectivity after dependencies have been installed.

### NFR-08: Transparency

The system shall distinguish:

- Synthetic data
- User-confirmed information
- Estimated values
- Simulated outcomes
- Verified feasible solutions
- Partial recovery results
- Mathematically optimal solutions

---

## 9. System Modules

### 9.1 Frontend Module

Responsibilities:

- Application interface
- Dashboard
- Interactive 3D campus
- Interactive 2D campus
- Scenario input
- World visualization
- Comparison views
- Timetable visualization
- Analytics
- User interaction

### 9.2 Backend Module

Responsibilities:

- REST API management
- Request validation
- Database operations
- Campus data management
- Scenario management
- Simulation orchestration
- Optimization orchestration
- Result management
- Error handling

### 9.3 Intelligence Module

Responsibilities:

- Synthetic campus generation
- Scenario parsing
- Disruption simulation
- Conflict detection
- Constraint-based optimization
- Independent solution verification
- Graph-based pathfinding
- Metrics calculation

### 9.4 Shared Module

Responsibilities:

- Common data structures
- API contracts
- JSON schemas
- Sample datasets
- Test fixtures
- Shared entity definitions

### 9.5 Documentation Module

Responsibilities:

- Software requirements specification
- System architecture
- Implementation plan
- Database documentation
- API documentation
- Developer instructions
- Testing documentation

---

## 10. Proposed Technology Stack

### Frontend

- React
- TypeScript
- Vite
- Tailwind CSS
- Three.js
- React Three Fiber
- Drei
- Zustand
- Recharts

### Backend

- Python
- FastAPI
- Pydantic
- SQLite

### Intelligence

- Google OR-Tools
- NetworkX
- Rule-based scenario processing
- Optional eligible AI integrations

### Development Tools

- Git
- GitHub
- Google Antigravity
- OpenAI Codex

Final dependency versions shall be selected after compatibility testing.

---

## 11. System Workflow

1. Generate or load the synthetic campus.
2. Validate the baseline timetable.
3. Display the Current World.
4. Receive a disruption statement.
5. Parse the statement into structured events.
6. Obtain user confirmation.
7. Apply the disruption to a copy of the baseline.
8. Detect affected sessions and conflicts.
9. Display the Problem World.
10. Run constraint-based optimization.
11. Independently verify the generated result.
12. Display the Optimized World or partial recovery result.
13. Compare world metrics.
14. Display alternative strategies when available.
15. Export results when supported.

---

## 12. Optimization Rules

### 12.1 Hard Constraints

A fully feasible optimized timetable must satisfy all of the following:

- No room double-booking.
- No faculty double-booking.
- No cohort double-booking.
- No use of unavailable rooms.
- No assignment to unavailable faculty.
- No room capacity violations.
- No incompatible room types.
- No unqualified faculty substitutions.
- No invalid session durations.
- Every required academic session is scheduled exactly once.

### 12.2 Soft Constraints

The system should attempt to:

- Preserve original timetable assignments.
- Minimize classroom changes.
- Minimize time slot changes.
- Reduce estimated student walking distance.
- Improve resource utilization.
- Reduce disruption to academic activities.

### 12.3 Infeasible Scenarios

If no complete feasible solution is found, the system shall:

- Report the solver outcome accurately.
- Identify unresolved sessions where possible.
- Display partial recovery strategies when available.
- Explain relevant resource limitations.
- Avoid presenting unresolved schedules as fully optimized.

---

## 13. User Interface Requirements

### Primary Screens

1. Landing page
2. Campus dashboard
3. Interactive campus workspace
4. Scenario creation panel
5. Current World view
6. Problem World view
7. Optimized World view
8. Comparison dashboard

### Secondary Screens

1. Building configuration
2. Timetable management
3. Movement simulation
4. Analytics
5. Reports

### Visual Design

The proposed interface shall use a modern dark-themed dashboard.

Suggested colors:

- Background: #080D19
- Surface: #111827
- Primary accent: #38BDF8
- Secondary accent: #8B5CF6
- Available or resolved: #22C55E
- Warning: #F59E0B
- Disrupted: #EF4444
- Primary text: #F8FAFC

Color indicators shall be accompanied by labels or icons.

---

## 14. Acceptance Criteria

The core MVP shall be considered successful when:

| ID | Acceptance criterion |
|---|---|
| AC-01 | The system generates 4 buildings, 80 rooms and 1,000 synthetic students. |
| AC-02 | The baseline timetable passes independent validation. |
| AC-03 | The campus is interactively visible in 2D and 3D. |
| AC-04 | Entity selection is synchronized between both views. |
| AC-05 | Supported scenario statements produce correct structured events. |
| AC-06 | Ambiguous statements request clarification. |
| AC-07 | At least three disruption types operate correctly. |
| AC-08 | Affected sessions and conflicts match expected test results. |
| AC-09 | The original Current World remains unchanged. |
| AC-10 | The optimizer generates a fully feasible solution for the selected demo scenario. |
| AC-11 | The independent verifier confirms zero hard violations for that solution. |
| AC-12 | Infeasible scenarios are reported accurately. |
| AC-13 | Current, Problem and Optimized Worlds can be compared. |
| AC-14 | Comparison metrics are calculated from actual results. |
| AC-15 | The core demonstration works without external AI APIs. |
| AC-16 | Simulated information is clearly identified. |

---

## 15. Development Constraints

- Three developers.
- A 36-hour official hackathon window.
- Standard development laptops.
- Zero additional software expenditure.
- Limited coding-agent usage allowances.
- Parallel development with continuous integration.
- One common GitHub repository.
- Shared and approved API contracts.
- Adequate sleep, meals and rest.
- Compliance with hackathon advance-work rules.

Secondary features shall be deferred if they threaten core MVP completion.

---

## 16. Future Enhancements

- Advanced AI scenario understanding
- AI-assisted building analysis
- Photogrammetry-based reconstruction
- Real campus data integration
- Real-time IoT connectivity
- Advanced crowd simulation
- Multi-industry digital twins
- Multi-user collaboration
- Role-based authentication
- Cloud deployment
- Predictive operational analytics

---

## 17. Conclusion

PARALLEL WORLD aims to transform operational decision-making by allowing institutions to visualize disruptions, evaluate their consequences and explore verified recovery strategies before implementing changes.

The initial college campus prototype establishes a practical foundation for intelligent simulation and resource optimization across multiple industries.

**PARALLEL WORLD — Simulate Before You Decide.**

---

End of Software Requirements Specification.

Version: 1.0

Prepared for Team SYNORA.

Status: Pending team review and approval.