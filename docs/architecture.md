# PARALLEL WORLD — System Architecture

**Team:** SYNORA  
**Version:** 1.0  
**Status:** Proposed architecture

## 1. Architecture Overview

PARALLEL WORLD follows a modular layered architecture consisting of:

- Presentation layer
- Backend application layer
- Intelligence layer
- Data persistence layer
- Shared contract layer

The frontend and backend operate as separate applications. The intelligence engine operates as an internal Python package called by the backend rather than an independent microservice.

## 2. Architecture Principles

- Separation of responsibilities
- Independent module development
- Contract-first integration
- Single source of truth for data
- Reusable intelligence functions
- Independent solution verification
- Offline core functionality
- Immutable baseline world
- Continuous integration

## 3. Frontend Architecture

Technology stack:

- React
- TypeScript
- Vite
- Tailwind CSS
- Three.js
- React Three Fiber
- Drei
- Zustand
- Recharts

Responsibilities:

- Render application screens.
- Generate interactive 3D geometry from layout data.
- Render synchronized 2D campus maps.
- Manage user interactions.
- Submit disruption scenarios.
- Display simulation and optimization results.
- Compare world states.
- Display analytics.

The frontend shall communicate with the backend exclusively through documented API interfaces.

The frontend shall not independently calculate authoritative optimization results.

## 4. Backend Architecture

Technology stack:

- Python
- FastAPI
- Pydantic
- SQLite

The backend shall contain the following logical layers:

### API Routes

Receive HTTP requests and return validated responses.

### Services

Coordinate campus generation, scenario processing, simulation, optimization and result management.

### Repositories

Manage database reads and writes.

### Schemas

Define and validate API request and response structures.

### Job Management

Manage longer optimization operations and expose their execution status when required.

## 5. Intelligence Architecture

The intelligence module shall contain:

### Campus Generator

Generates reproducible synthetic campus datasets and baseline academic schedules.

### Layout Generator

Generates building geometry definitions, room coordinates and navigation graphs.

### Scenario Parser

Converts supported natural language statements into structured disruption events.

### Simulation Engine

Applies disruption events to a copy of the baseline world.

### Conflict Detector

Identifies scheduling conflicts, unavailable resources and constraint violations.

### Optimization Engine

Uses OR-Tools CP-SAT to generate feasible recovery strategies.

### Independent Verifier

Validates generated assignments without relying on the optimizer's internal constraint implementation.

### Pathfinding Engine

Uses NetworkX to calculate estimated movement paths and distances.

### Metrics Engine

Calculates comparison metrics from actual world states and optimization results.

The intelligence module shall not directly access HTTP requests, frontend components or the database.

## 6. Database Architecture

SQLite shall store:

- Campus definitions
- Buildings
- Rooms
- Departments
- Faculty
- Student cohorts
- Academic sessions
- Timetable assignments
- Disruption scenarios
- World states
- Optimization results

The final database schema shall be defined separately.

Database operations shall be managed through backend repositories.

## 7. Shared Contract Architecture

The shared directory shall contain:

- API contracts
- JSON schemas
- Example requests and responses
- Synthetic campus fixtures
- Common identifiers and enumerations

Pydantic models and the generated OpenAPI specification shall define the authoritative API contract.

`shared/models.py` owns the domain types, and `shared/api_models.py` defines the HTTP request and response types. Structural validation checks payloads, campus references and snapshot consistency. Independent verification reconstructs scheduling occupancy and evaluates feasibility. The backend must complete both stages before publishing an accepted baseline or usable recovery.

The campus JSON Schema is exported from the domain model. OpenAPI is exported after the FastAPI routes bind the shared types.

Frontend TypeScript API types should be generated from OpenAPI where practical.

All developers must approve breaking contract changes before implementation.

## 8. Communication Architecture

Frontend to backend:

- HTTP REST APIs
- JSON request and response bodies
- Configurable backend base URL

Backend to intelligence:

- Direct Python function calls
- Validated structured data
- Typed results and exceptions

Backend to database:

- SQLite queries through repositories

Intelligence to frontend:

- No direct communication
- Results delivered through backend APIs

## 9. World State Architecture

### Current World

Immutable baseline campus and timetable.

### Problem World

A derived state containing confirmed disruptions, affected sessions and detected conflicts.

### Optimized World

A derived state containing proposed recovery assignments, verification results and calculated metrics.

Every derived world shall reference its original campus and scenario.

Multiple optimization alternatives may reference the same Problem World.

## 10. Data Flow

1. The frontend requests campus information.
2. The backend retrieves or generates the campus.
3. The intelligence module generates campus and timetable data.
4. The backend validates and stores the data.
5. The frontend renders the Current World.
6. The administrator submits a disruption statement.
7. The backend calls the scenario parser.
8. Parsed events are returned for user confirmation.
9. The simulation engine applies confirmed events.
10. The conflict detector calculates disruption impact.
11. The frontend displays the Problem World.
12. The administrator requests optimization.
13. The backend calls the optimization engine.
14. The independent verifier validates the result.
15. The metrics engine calculates comparison statistics.
16. The backend stores and returns the results.
17. The frontend displays the Optimized World and comparison.

## 11. Local Development Configuration

Frontend:

- Default port: 5173
- Development server: Vite

Backend:

- Default port: 8000
- Application server: Uvicorn

Database:

- Local SQLite database file
- Database file excluded from Git

Environment variables:

- Frontend backend-base-URL configuration
- Backend database configuration
- Optional eligible AI provider configuration

Use a Vite development proxy or restricted backend CORS configuration for frontend-to-backend communication.

No secrets shall be committed to GitHub.

## 12. Error Handling

The system shall handle:

- Invalid scenario inputs
- Unknown campus entities
- Ambiguous statements
- Invalid data structures
- Optimization timeouts
- Infeasible schedules
- Failed solution verification
- Backend connection failures

Errors shall be returned in a consistent structured format.

## 13. Integration Strategy

- Maintain one common repository.
- Assign ownership of frontend, backend and intelligence directories.
- Freeze initial shared contracts before feature implementation.
- Allow frontend development using contract-compatible fixtures.
- Replace fixtures with real API responses during early integration.
- Test module boundaries continuously.
- Review changes before merging into main.
- Maintain a working main branch.

## 14. Architecture Constraints

- No separate intelligence microservice.
- No mandatory external AI API.
- No mandatory cloud infrastructure.
- No unnecessary distributed-system components.
- No hardcoded simulation results.
- No unverified claims of optimization success.
- No use of private student records.

## 15. Conclusion

The modular architecture enables three developers to work independently while maintaining compatible interfaces and continuous integration.

The architecture prioritizes a reliable, demonstrable MVP within the official hackathon development window.

**PARALLEL WORLD — Simulate Before You Decide.**

## Integrated application

The workspace runs React and Three.js against one local FastAPI process. Campus Builder and Report Center use the same API origin and campus identifiers as the twin. SQLite stores campus records, drafts, images and completed optimization outcomes. The job worker tracks queued and running work in memory. A restart can interrupt that work and clear job status. Historical reports resolve only saved results by campus and scenario.

The baseline timetable loaded at startup also supplies the Current World timetable view. Startup loads custom metadata, layout, summary and world concurrently. Optimized and Problem World timetable loads remain scoped to their specific world identifiers.

See [the release checks](release-checks.md) for offline and security boundaries.
