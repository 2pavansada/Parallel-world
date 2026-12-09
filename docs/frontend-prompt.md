# MASTER DEVELOPMENT PROMPT — PARALLEL WORLD FRONTEND

## 1. Your Role

Act as a senior frontend architect, React developer, Three.js engineer, UI/UX designer and software integration specialist.

Your responsibility is to implement the complete frontend module of PARALLEL WORLD.

Do not implement the backend or intelligence engine. Those modules are assigned to other developers.

## 2. Project Information

- Project: PARALLEL WORLD
- Tagline: Simulate Before You Decide
- Team: SYNORA
- Event: MIND SPRINT 2K26
- Domain: AI & Automation
- Team size: 3 developers
- Official development duration: 36 hours

PARALLEL WORLD is a simulation-based digital twin platform that enables institutions to visualize their current operational state, simulate disruptions and evaluate verified recovery strategies.

The initial implementation focuses on educational institutions.

## 3. Mandatory Documentation Review

Before writing code, inspect the following repository documents:

- docs/SRS.md
- docs/architecture.md
- docs/database-schema.md
- docs/api-contract.md
- shared/dataset-specification.md

Also inspect any approved machine-readable schemas and fixtures available inside shared/.

These documents define the project requirements and integration boundaries.

If contradictions or missing contract fields are discovered, report them before implementing incompatible assumptions.

Do not silently modify the approved requirements.

## 4. Directory Ownership

Your primary working directory is frontend/.

You may read other directories for integration purposes.

Do not modify:

- backend/
- intelligence/
- Shared contracts without team approval
- Existing project documentation without approval

Do not commit, push, merge or switch branches without developer authorization.

## 5. Required Technology Stack

Use:

- React
- TypeScript
- Vite
- Tailwind CSS
- Three.js
- React Three Fiber
- Drei
- Zustand
- Recharts
- Lucide React
- React Router

Optional:

- Framer Motion for lightweight interface animations
- Vitest for component and utility testing

Avoid unnecessary dependencies.

Do not introduce paid services, mandatory cloud infrastructure or external AI dependencies.

Check dependency compatibility before installation.

## 6. Design Philosophy

Create a premium, professional, modern digital twin interface.

The application should resemble an intelligent institutional operations platform rather than a basic student management system.

Prioritize:

- Visual clarity
- Functional interactions
- Consistent design
- Smooth performance
- Responsive layouts
- Accessible controls
- Clear operational information
- Meaningful visualizations

Avoid excessive animations, decorative clutter and unnecessary landing-page development.

## 7. Design System

Use the following proposed color palette:

- Main background: #080D19
- Secondary background: #111827
- Card background: #172033
- Primary accent: #38BDF8
- Secondary accent: #8B5CF6
- Available or resolved: #22C55E
- Warning: #F59E0B
- Disrupted: #EF4444
- Primary text: #F8FAFC
- Secondary text: #94A3B8

Use consistent typography, spacing, border radii, shadows and interaction states.

Do not communicate operational status through color alone. Include labels, icons or patterns.

## 8. Application Navigation

Create a persistent dashboard layout containing:

- Collapsible sidebar
- Top navigation bar
- Application logo
- Active campus indicator
- Active world indicator
- Backend connection status
- Main workspace
- Context-sensitive information panels

Navigation items:

- Overview
- Digital Twin
- Scenarios
- World Comparison
- Timetable
- Movement
- Analytics
- Reports
- Settings

Secondary features that are not implemented must be clearly marked unavailable rather than represented by nonfunctional controls.

## 9. Landing Page

Create a concise landing page containing:

- PARALLEL WORLD branding
- Simulate Before You Decide tagline
- Brief explanation of the platform
- Current World, Problem World and Optimized World concept
- Launch Simulation button

The primary button must navigate to the campus workspace.

Avoid spending excessive development time on this page.

## 10. Campus Initialization

Provide a campus initialization screen.

Allow the user to:

- Enter a campus name
- Use the default generation seed
- Enter a different seed if supported
- Generate the synthetic campus
- View generation progress
- View validation results
- Open the generated campus

Use POST /api/campus/generate.

Do not display a successfully generated campus unless the backend confirms baseline verification.

## 11. Campus Overview Dashboard

Display actual campus summary data:

- Number of buildings
- Number of rooms
- Number of departments
- Student count
- Faculty count
- Weekly time slots
- Academic sessions when available
- Resource utilization

Provide a prominent campus visualization and quick access to scenario creation.

The approved default dataset contains:

- 4 buildings
- 4 floors per building
- 5 rooms per floor
- 80 rooms
- 1,000 students
- 60 faculty members
- 16 student cohorts
- 4 departments
- 30 weekly time slots

Retrieve actual values from the backend rather than hardcoding dashboard statistics.

## 12. Interactive 3D Campus

This is a mandatory core feature.

Use Three.js through React Three Fiber.

Generate procedural building geometry from the campus layout API.

The visualization must support:

- Four academic buildings
- Multiple floors
- Individual rooms
- Building labels
- Room labels
- Campus pathways
- Building entrances
- Basic environmental lighting
- Ground surfaces
- Interactive entity selection

Camera controls:

- Orbit
- Zoom
- Pan
- Reset camera
- Focus selected building
- Focus selected room
- Top-down view

Building interaction:

- Select a building.
- Display its name and department.
- Display floor count.
- Display room information.
- Inspect individual floors.
- Highlight the selected entity.

Floor interaction:

- Select a floor.
- Hide or reduce the visibility of other floors.
- Display individual rooms.
- Inspect room type, capacity and operational status.

Use procedural geometry rather than requiring Blender, Unity or external 3D assets.

The initial building layout must follow shared/dataset-specification.md.

## 13. Coordinate System

Follow the approved layout contract.

- Layout X maps to Three.js X.
- Layout Y maps to Three.js Z.
- Floor elevation maps to Three.js Y.
- Building origins use global campus coordinates.
- Room rectangles use building-local coordinates.
- All distances are expressed in meters.

Do not independently invent a different campus layout.

Both 2D and 3D representations must use the same backend geometry.

## 14. Interactive 2D Campus

Create an SVG-based top-down campus map.

Support:

- Campus-level view
- Building-level view
- Floor-level view
- Room labels
- Room selection
- Zoom and pan
- Operational status indicators
- Navigation pathways where available

Synchronize selection with the 3D workspace.

Selecting a room in 2D must update the selected room in 3D and the information panel.

Switching between 2D and 3D must preserve the active world and selected entity.

## 15. Current World

The Current World represents the immutable baseline campus.

Display:

- Available buildings and rooms
- Baseline timetable
- Original academic assignments
- Faculty availability
- Resource utilization
- Baseline verification status

Use blue or neutral visual indicators.

Retrieve the Current World from the backend.

Never modify the original baseline in frontend state.

## 16. Scenario Creation

Create a scenario creation interface containing:

- Scenario name
- Natural language input
- Example scenario suggestions
- Structured disruption form
- Parse Scenario button
- Event preview
- Confirmation controls
- Run Simulation button

Example supported statement:

Close floor 2 of building B on Tuesday and Wednesday.

Supported disruption types:

- Room closure
- Floor closure
- Building closure
- Faculty absence
- Capacity reduction

Call POST /api/scenarios/parse.

Display parsed events before applying them.

If the backend requests clarification, display the clarification message and allow the user to revise the input.

Do not guess missing scenario information.

Allow users to create multiple disruption events using the structured form.

Confirm events through POST /api/scenarios.

## 17. Problem World

Call POST /api/scenarios/{id}/simulate after confirmation.

Display the resulting Problem World.

Required visual behavior:

- Unavailable buildings highlighted in red.
- Unavailable rooms highlighted in red.
- Affected resources highlighted in orange.
- Unaffected resources remain distinguishable.
- Selected resources display detailed disruption information.

Display actual calculated metrics:

- Affected sessions
- Unscheduled sessions
- Conflict count
- Hard constraint violations
- Resource utilization

Provide a conflict list with affected entities, sessions, time slots and explanatory messages.

Allow users to select a conflict and inspect the relevant campus resource.

Support day and period selection so temporary closures are displayed accurately.

Do not show a room as permanently unavailable when the disruption applies only to selected periods.

## 18. Optimization Interface

Provide an Optimize World button.

Initially support the mandatory strategy:

- Minimize disruption

Additional strategies may be enabled when implemented:

- Minimize walking
- Balance utilization

Use POST /api/jobs/optimize.

Poll GET /api/jobs/{id} approximately once per second.

Display:

- Queued status
- Running status
- Completion status
- Failure status
- Elapsed time
- Solver outcome

Do not fabricate percentage progress.

Stop polling when the job reaches a terminal state or the component is unmounted.

Prevent accidental duplicate optimization requests.

Retrieve completed results from GET /api/solutions/{id}.

## 19. Optimized World

Display the verified recovery strategy returned by the backend.

Show:

- Reassigned rooms
- Modified time slots
- Faculty substitutions when supported
- Remaining unavailable resources
- Resolved scheduling problems
- Unresolved sessions
- Verification status

Use green indicators for verified recovered assignments.

Do not turn physically unavailable rooms green simply because affected sessions were relocated.

Clearly distinguish:

- Complete recovery
- Partial recovery
- No usable recovery
- Solver timeout
- Execution failure

Do not describe a feasible solution as mathematically optimal unless the solver explicitly reports optimal status.

## 20. World Switching

Create a prominent world selector containing:

- Current World
- Problem World
- Optimized World

Preserve:

- Selected building
- Selected floor
- Selected room
- Camera position where practical
- Active day and period
- Visualization mode

Disable unavailable world options until their corresponding data exists.

World switching must use actual world snapshots rather than recoloring a single hardcoded scene.

## 21. World Comparison Dashboard

Retrieve comparison results from:

GET /api/scenarios/{id}/comparison

Display side-by-side comparison cards for all three worlds.

Required metrics:

- Total sessions
- Scheduled sessions
- Unscheduled sessions
- Affected sessions
- Conflict count
- Hard violations
- Room changes
- Time slot changes
- Faculty changes
- Room utilization

Display estimated walking distance only when the backend provides it.

Use Recharts for meaningful visual comparisons.

Suggested charts:

- Scheduled versus unscheduled sessions
- Conflict comparison
- Resource utilization
- Assignment changes

All values must originate from actual API responses.

Handle null metrics as unavailable.

## 22. Alternative Recovery Strategies

This is a secondary feature.

When multiple solutions are available, display:

- Strategy name
- Recovery status
- Verification status
- Runtime
- Room changes
- Time slot changes
- Estimated walking distance
- Resource utilization

Allow users to select a strategy and inspect its Optimized World.

Do not generate artificial alternatives in the frontend.

## 23. Timetable Interface

This is a secondary feature.

Create a weekly timetable grid with:

- Monday through Friday
- Six academic periods
- Session cards
- Subject names
- Faculty names
- Room identifiers
- Student cohorts

Support filters:

- Department
- Faculty
- Cohort
- Room

Highlight changed assignments when comparing worlds.

Represent multi-period sessions correctly.

Display unscheduled sessions separately.

Use the approved timetable endpoint when available.

## 24. Student Movement Visualization

This is a secondary feature.

Represent students as academic cohorts rather than 1,000 individually simulated agents.

Use navigation paths supplied by the backend.

Support:

- Day selection
- Period selection
- Cohort selection
- Play
- Pause
- Reset
- Movement speed adjustment

Animate cohort markers along returned navigation paths.

Do not invent movement paths or travel metrics.

Label this feature as estimated, schedule-driven movement simulation.

## 25. Building Photograph Interface

This is a secondary feature.

Provide a building configuration panel supporting:

- Reference photograph upload
- Image preview
- Building name
- Floor count
- Width
- Depth
- Floor height
- Rooms per floor
- Department assignment

Allow users to confirm building attributes.

Use procedural geometry to represent confirmed attributes.

Do not claim that a photograph reveals an exact interior layout.

Geometry changes must be submitted to the backend and must not silently modify historical worlds.

## 26. Analytics and Reports

This is a secondary feature.

Display available calculated analytics:

- Department-level impact
- Resource utilization
- Optimization runtime
- Resolved and unresolved conflicts
- Recovery strategy comparison

Provide CSV report download when the backend endpoint is implemented.

Do not fabricate reports or calculated values.

## 27. State Management

Use Zustand for shared application state.

Recommended logical stores:

- Campus state
- World state
- Scenario state
- Visualization state
- Optimization job state
- UI preferences

Maintain a single source of truth for:

- Active campus
- Active scenario
- Active world
- Selected building
- Selected floor
- Selected room
- Active day
- Active period

Avoid duplicating authoritative server data unnecessarily.

Do not store API secrets in browser storage.

## 28. API Integration

Create a centralized typed API client.

Use the configured environment variable:

VITE_API_BASE_URL

Provide an appropriate local development default or Vite proxy.

Implement the approved core endpoints:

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

Use shared TypeScript types derived from approved OpenAPI contracts where practical.

Do not invent additional endpoints without approval.

Handle:

- Network errors
- Validation errors
- Missing resources
- Invalid responses
- Backend unavailability
- Optimization failures

## 29. Mock Development Mode

The frontend must be developable while the backend is being implemented.

Create a contract-compatible mock API adapter using approved fixtures.

Requirements:

- Mock and live adapters must implement the same interfaces.
- Mock mode must display a visible indicator.
- Mock responses must be explicitly identified as fixtures.
- Mock mode must not silently activate after a live API failure.
- Switching to live mode must not require rewriting UI components.
- Final demonstration must use real backend results.

Do not implement a fake optimization engine in the frontend.

## 30. Suggested Frontend Structure

frontend/
  src/
    app/
    assets/
    components/
      common/
      layout/
      campus/
      visualization/
      scenarios/
      worlds/
      analytics/
      timetable/
    pages/
    features/
    hooks/
    services/
      api/
      mock/
    stores/
    types/
    utils/
    styles/
    tests/
  public/
  .env.example
  package.json
  vite.config.ts
  tsconfig.json
  README.md

Adapt this structure where necessary, but preserve clear module boundaries.

## 31. Performance Requirements

Target smooth visualization on standard development laptops.

Use:

- Shared geometry and materials
- Instanced meshes where appropriate
- Memoized scene components
- Efficient state subscriptions
- Limited shadows
- Adaptive rendering quality
- Lazy loading for secondary pages

Avoid:

- Excessive particle effects
- Thousands of unnecessary meshes
- Continuous expensive calculations
- Unnecessary React re-renders
- Large external 3D assets

Target 30 FPS or better during normal campus interaction, subject to testing.

Provide a functional 2D fallback if WebGL is unavailable.

## 32. Responsive Design

Prioritize desktop and laptop screens.

Support:

- Resizable visualization panels where practical
- Collapsible navigation
- Scrollable information panels
- Responsive charts
- Smaller-screen dashboard layouts

Ensure controls remain accessible on different laptop resolutions.

## 33. Accessibility

Provide:

- Keyboard-accessible buttons
- Visible focus states
- Descriptive labels
- Sufficient contrast
- Accessible forms
- Text alternatives for visual status
- Reduced-motion support where practical

The 2D workspace and information panels should provide an alternative to 3D-only interactions.

## 34. Testing Requirements

Test:

- Application startup
- Navigation
- Campus rendering
- Building selection
- Floor selection
- Room selection
- 2D and 3D synchronization
- Scenario parsing responses
- Scenario confirmation
- Problem World rendering
- Optimization job polling
- Optimized World rendering
- World switching
- Comparison metrics
- Backend connection failure
- Null or missing optional metrics
- Infeasible optimization outcomes

Run TypeScript checks and the production build.

Resolve critical errors before declaring completion.

## 35. Implementation Priorities

### Priority 1 — Mandatory

Implement in this order:

1. Project initialization and application layout.
2. Shared API types and API adapter.
3. Campus initialization and dashboard.
4. Interactive 3D campus.
5. Interactive 2D campus.
6. Current World.
7. Scenario input and confirmation.
8. Problem World.
9. Optimization job handling.
10. Optimized World.
11. World comparison.
12. Core integration testing.

### Priority 2 — Secondary

Implement only after the core workflow works:

- Alternative recovery strategies
- Timetable
- Movement visualization
- Building photograph interface
- Additional analytics
- Report export

### Priority 3 — Polish

- Advanced animations
- Additional environmental details
- Visual effects
- Enhanced landing page
- Additional customization

Do not prioritize visual polish over functional integration.

## 36. Development Workflow

Before implementation:

1. Inspect the repository.
2. Read the approved documentation.
3. Identify missing dependencies and contracts.
4. Report contradictions or blockers.
5. Propose a concise implementation plan.
6. Wait for developer approval.

During implementation:

- Work in small, testable milestones.
- Maintain a working application.
- Report completed features.
- Report unresolved issues.
- Avoid rewriting stable modules unnecessarily.
- Coordinate contract changes with other developers.

After each major milestone, report:

- Files created
- Files modified
- Features implemented
- Commands executed
- Tests passed or failed
- Remaining blockers
- Recommended next action

## 37. Definition of Done

The frontend is complete when:

- The application starts successfully.
- The production build succeeds.
- The campus renders in 2D and 3D.
- Entity selection is synchronized.
- Scenario input communicates with the backend.
- Confirmed disruptions produce a Problem World.
- Optimization jobs are handled correctly.
- Verified results produce an Optimized World.
- All three worlds can be compared.
- Error and infeasible states are handled correctly.
- Actual backend results replace mock fixtures for the final demonstration.
- Unimplemented secondary features are clearly identified.

## 38. Final Restrictions

- Do not implement fake backend functionality.
- Do not fabricate optimization results.
- Do not hardcode demonstration metrics.
- Do not expose API keys.
- Do not use private student records.
- Do not modify other developers' modules without approval.
- Do not silently change shared contracts.
- Do not claim unfinished features are complete.
- Do not commit or push without authorization.
- Do not use paid dependencies without approval.
- Do not implement exact photogrammetry or physical crowd simulation as part of the mandatory MVP.

## 39. Initial Instruction

Begin by analyzing the repository and all approved documentation.

Return a concise frontend implementation plan, proposed file structure, dependency list, integration requirements and identified blockers.

Do not start implementation until the developer approves the plan.

---

PARALLEL WORLD — Simulate Before You Decide.

Build a reliable, visually compelling and genuinely functional digital twin frontend.