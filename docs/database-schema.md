# PARALLEL WORLD — Database Schema

**Team:** SYNORA  
**Version:** 1.0  
**Status:** Proposed schema  
**Database:** SQLite

## 1. Database Objectives

- Store synthetic campus information.
- Manage academic resources and timetables.
- Preserve immutable baseline assignments.
- Store disruption scenarios.
- Store derived world states.
- Store verified optimization results.
- Support efficient simulation and comparison.

## 2. Database Conventions

- Campus, scenario, world, assignment and solution records use globally unique TEXT identifiers.
- Departments, buildings, rooms, faculty, cohorts, sessions and time slots use composite primary keys (campus_id, id). Their references use the same campus_id and target identifier. Subject codes, floor numbers and navigation node IDs are scoped to their campus or building as appropriate.
- Foreign keys shall maintain referential integrity.
- Timestamps shall use ISO-8601 format.
- Boolean values shall use INTEGER values 0 and 1.
- Flexible structured information may use validated JSON stored as TEXT.
- SQLite foreign key enforcement shall be enabled for every connection.
- Database writes involving world creation shall use transactions.

## 3. Table Definitions

### 3.1 campuses

| Column | Type | Constraint |
|---|---|---|
| id | TEXT | Primary key |
| name | TEXT | Not null |
| seed | INTEGER | Not null |
| generator_version | TEXT | Not null |
| checksum | TEXT | Not null |
| layout_json | TEXT | Validated JSON |
| created_at | TEXT | Not null |

Purpose: Stores campus identity and generation configuration. layout_json includes floor corridors and the navigation graph. The subject catalog may be stored as validated subjects_json scoped to the campus.

### 3.2 departments

| Column | Type | Constraint |
|---|---|---|
| id | TEXT | Campus-local identifier |
| campus_id | TEXT | Foreign key → campuses.id |
| code | TEXT | Not null |
| name | TEXT | Not null |

Unique constraint: campus_id and code.

### 3.3 buildings

| Column | Type | Constraint |
|---|---|---|
| id | TEXT | Campus-local identifier |
| campus_id | TEXT | Foreign key → campuses.id |
| department_id | TEXT | Foreign key → departments.id |
| name | TEXT | Not null |
| code | TEXT | Not null |
| floors | INTEGER | Greater than zero |
| position_x | REAL | Not null |
| position_y | REAL | Not null |
| width | REAL | Greater than zero |
| depth | REAL | Greater than zero |
| floor_height | REAL | Greater than zero |
| attributes_json | TEXT | Validated JSON |
| photo_path | TEXT | Nullable |
| attributes_status | TEXT | Generated or user_confirmed |

Purpose: Stores procedural building configuration.

### 3.4 rooms

| Column | Type | Constraint |
|---|---|---|
| id | TEXT | Campus-local identifier |
| campus_id | TEXT | Foreign key → campuses.id |
| building_id | TEXT | Foreign key → buildings.id |
| room_code | TEXT | Not null |
| floor_number | INTEGER | Greater than zero |
| room_type | TEXT | Lecture, lab or seminar |
| capacity | INTEGER | Greater than zero |
| geometry_json | TEXT | Validated JSON |
| door_node_id | TEXT | Required navigation door reference within the campus layout |

Purpose: Stores room capacities, geometry and navigation references.

### 3.5 faculty

| Column | Type | Constraint |
|---|---|---|
| id | TEXT | Campus-local identifier |
| campus_id | TEXT | Foreign key → campuses.id |
| department_id | TEXT | Foreign key → departments.id |
| name | TEXT | Not null |
| qualifications_json | TEXT | Validated JSON |
| availability_json | TEXT | Validated JSON |
| max_daily_periods | INTEGER | Greater than zero |

Purpose: Stores synthetic faculty information and scheduling constraints.

### 3.6 cohorts

| Column | Type | Constraint |
|---|---|---|
| id | TEXT | Campus-local identifier |
| campus_id | TEXT | Foreign key → campuses.id |
| department_id | TEXT | Foreign key → departments.id |
| home_building_id | TEXT | Foreign key → buildings.id |
| name | TEXT | Not null |
| academic_year | INTEGER | Between 1 and 4 |
| student_count | INTEGER | Greater than zero |

Purpose: Represents groups of students without storing unnecessary individual student records.

The total student count across all cohorts must equal 1,000.

### 3.7 sessions

| Column | Type | Constraint |
|---|---|---|
| id | TEXT | Campus-local identifier |
| campus_id | TEXT | Foreign key → campuses.id |
| cohort_id | TEXT | Foreign key → cohorts.id |
| faculty_id | TEXT | Foreign key → faculty.id |
| subject_code | TEXT | Not null |
| subject_name | TEXT | Not null |
| required_room_type | TEXT | Not null |
| enrollment | INTEGER | Greater than zero |
| duration_periods | INTEGER | Greater than zero |

Purpose: Defines each required academic meeting.

Every session represents one required occurrence within the weekly timetable.

### 3.8 time_slots

| Column | Type | Constraint |
|---|---|---|
| id | TEXT | Campus-local identifier |
| campus_id | TEXT | Foreign key → campuses.id |
| day | TEXT | Monday to Friday |
| period | INTEGER | Between 1 and 6 |
| start_time | TEXT | Not null |
| end_time | TEXT | Not null |

Unique constraint: campus_id, day and period.

### 3.9 scenarios

| Column | Type | Constraint |
|---|---|---|
| id | TEXT | Primary key |
| campus_id | TEXT | Foreign key → campuses.id |
| name | TEXT | Not null |
| original_statement | TEXT | Nullable for structured input |
| events_json | TEXT | Validated JSON |
| status | TEXT | Draft, confirmed or simulated |
| created_at | TEXT | Not null |

Purpose: Stores user-defined operational disruptions.

Supported events include room closure, floor closure, building closure, faculty absence and capacity reduction.

### 3.10 worlds

| Column | Type | Constraint |
|---|---|---|
| id | TEXT | Primary key |
| campus_id | TEXT | Foreign key → campuses.id |
| scenario_id | TEXT | Foreign key → scenarios.id, nullable |
| parent_world_id | TEXT | Foreign key → worlds.id, nullable |
| world_type | TEXT | Current, problem or optimized |
| state_json | TEXT | Validated events, resource effects, affected and unresolved session IDs |
| conflicts_json | TEXT | Validated JSON |
| metrics_json | TEXT | Validated JSON |
| created_at | TEXT | Not null |

Purpose: Stores independent world snapshots.

Persist one Problem World per confirmed immutable scenario. Enforce uniqueness in the database so concurrent requests can reuse it. Assignment rows own reservations and are used to reconstruct the full World response.

Current World:

- No scenario required.
- Immutable baseline.

Problem World:

- References the Current World.
- Contains confirmed disruption effects.

Optimized World:

- References the Problem World.
- Contains proposed recovery assignments.

### 3.11 assignments

| Column | Type | Constraint |
|---|---|---|
| id | TEXT | Primary key |
| world_id | TEXT | Foreign key → worlds.id |
| campus_id | TEXT | Must match the world's campus |
| session_id | TEXT | Campus-scoped foreign key → sessions |
| room_id | TEXT | Campus-scoped foreign key → rooms, nullable |
| faculty_id | TEXT | Campus-scoped foreign key → faculty, nullable |
| slot_id | TEXT | Campus-scoped foreign key → starting time slot, nullable |
| status | TEXT | Scheduled or unscheduled |

Unique constraint: world_id and session_id.

Scheduled assignments must contain valid room, faculty and slot references.

Unscheduled assignments must not reserve resources.

The independent verifier must validate every occupied period of multi-period sessions.

### 3.12 optimization_results

| Column | Type | Constraint |
|---|---|---|
| id | TEXT | Primary key |
| scenario_id | TEXT | Foreign key → scenarios.id |
| problem_world_id | TEXT | Foreign key → worlds.id |
| optimized_world_id | TEXT | Foreign key → worlds.id, nullable |
| strategy | TEXT | Not null |
| solver_status | TEXT | Not null |
| recovery_status | TEXT | Complete, partial or unavailable |
| objective_value | REAL | Nullable |
| runtime_seconds | REAL | Nullable |
| solver_seed | INTEGER | Nullable |
| hard_violations | INTEGER | Nullable |
| unscheduled_sessions | INTEGER | Nullable |
| verified | INTEGER | Nullable if no candidate was evaluated |
| unresolved_session_ids_json | TEXT | Validated JSON, nullable if no candidate was evaluated |
| original_solver_status | TEXT | Nullable, used for fallback diagnostics |
| metrics_json | TEXT | Validated JSON |
| violations_json | TEXT | Validated JSON |
| created_at | TEXT | Not null |

Purpose: Stores optimization outcomes, including unsuccessful attempts.

Solver status must distinguish optimal, feasible, infeasible, unknown, invalid model and heuristic outcomes.

Complete recovery requires zero hard violations and zero unscheduled sessions.

Partial recovery must explicitly identify unresolved sessions.

Unavailable outcomes are persisted with no Optimized World, including the all-unscheduled case.

## 4. Relationships

- One campus has many departments.
- One campus has many buildings.
- One building has many rooms.
- One department has many faculty members.
- One department has many student cohorts.
- One cohort has many academic sessions.
- One faculty member may teach many sessions.
- One campus has many time slots.
- One campus has many scenarios.
- One campus has many worlds.
- One scenario may produce multiple derived worlds.
- One world has many assignments.
- One session may have one assignment per world.
- One scenario may have multiple optimization results.

## 5. Recommended Indexes

- departments(campus_id)
- buildings(campus_id)
- rooms(building_id, floor_number)
- faculty(department_id)
- cohorts(department_id)
- sessions(cohort_id)
- sessions(faculty_id)
- worlds(campus_id, world_type)
- worlds(scenario_id)
- assignments(world_id, room_id, slot_id)
- assignments(world_id, faculty_id, slot_id)
- optimization_results(scenario_id)

## 6. Data Integrity Rules

1. All referenced entities must belong to the same campus.
2. The Current World must remain immutable.
3. Every world must reference valid campus data.
4. Derived worlds must preserve their parent-world references.
5. Room capacities must be positive.
6. Room floor numbers must not exceed the building floor count.
7. Every required session must have exactly one assignment record per completed world.
8. Scheduled assignments must satisfy applicable hard constraints before being marked verified.
9. Unscheduled sessions must be explicitly represented.
10. Changes to building geometry or room inventory must create a revised campus configuration and trigger baseline revalidation.
11. Existing historical worlds must not be silently modified.
12. JSON fields must be validated using shared schemas.
13. Optimization metrics must be calculated from actual assignments.
14. Failed optimization attempts must not be presented as verified solutions.

## 7. Initial Synthetic Dataset

- Campuses: 1
- Departments: 4
- Buildings: 4
- Rooms: 80
- Students represented by cohorts: 1,000
- Faculty: Approximately 60
- Weekly time slots: 30
- Academic sessions: Determined by the feasible baseline generator
- Initial Current Worlds: 1

All data must be labeled as simulated.

## 8. Database Security

- Use parameterized SQL queries.
- Enable foreign key enforcement.
- Validate all external inputs.
- Keep the SQLite database outside version control.
- Do not store API keys in the database.
- Do not store private student information.
- Validate uploaded reference photographs.
- Restrict uploaded file access to approved local paths.

## 9. Proposed File Locations

- backend/data/campus.db
- backend/database/connection.py
- backend/database/schema.sql
- backend/repositories/
- shared/schemas/

These implementation files shall be created during the permitted development phase.

## 10. Future Extensions

Additional tables may be introduced for:

- Individual students
- Course catalogs
- Multiple building photographs
- Background optimization jobs
- User accounts
- Audit logs
- Real-time sensor information
- Multi-industry configurations

These are not mandatory for the initial MVP.

---

**PARALLEL WORLD — Simulate Before You Decide.**
