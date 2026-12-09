# PARALLEL WORLD — Shared Dataset Specification

**Team:** SYNORA  
**Version:** 1.0  
**Status:** Proposed dataset contract  
**Dataset type:** Synthetic  
**Default generation seed:** 2026

## 1. Purpose

This document establishes the common campus dataset conventions for the frontend, backend and intelligence modules.

All developers shall use compatible entity definitions, identifiers, geometry conventions and scheduling rules.

## 2. Campus Configuration

- Campus name: Parallel World Campus
- Academic buildings: 4
- Floors per building: 4
- Total floors: 16
- Rooms per floor: 5
- Total rooms: 80
- Departments: 4
- Students: 1,000
- Faculty: 60
- Student cohorts: 16
- Academic days: 5
- Periods per day: 6
- Weekly time slots: 30
- Default seed: 2026

All campus data shall be synthetic.

## 3. Departments

| ID | Code | Name | Students | Faculty |
|---|---|---|---:|---:|
| dept-cse | CSE | Computer Science and Engineering | 250 | 15 |
| dept-ece | ECE | Electronics and Communication Engineering | 250 | 15 |
| dept-civil | CIVIL | Civil Engineering | 250 | 15 |
| dept-mech | MECH | Mechanical Engineering | 250 | 15 |

## 4. Buildings

| ID | Code | Name | Department |
|---|---|---|---|
| building-a | A | CSE Block | dept-cse |
| building-b | B | ECE Block | dept-ece |
| building-c | C | Civil Block | dept-civil |
| building-d | D | Mechanical Block | dept-mech |

Default building dimensions:

- Width: 30 meters
- Depth: 20 meters
- Floor height: 3.5 meters
- Floors: 4
- Total building height: 14 meters

Building origins:

| Building | X | Y |
|---|---:|---:|
| A | 0 | 0 |
| B | 50 | 0 |
| C | 0 | 40 |
| D | 50 | 40 |

These coordinates provide 20-meter gaps between adjacent buildings.

## 5. Room Configuration

Each floor shall contain:

- 3 lecture rooms
- 1 laboratory
- 1 seminar room

Default capacities:

- Lecture: 80 students
- Laboratory: 65 students
- Seminar: 65 students

Room numbering:

- Floor 1: 101–105
- Floor 2: 201–205
- Floor 3: 301–305
- Floor 4: 401–405

Example identifiers:

- room-a-101
- room-a-104
- room-b-201
- room-c-305
- room-d-405

Room positions shall be building-local coordinates.

Each floor shall contain a central corridor connecting all five rooms.

Suggested floor layout:

| Room position | X | Y | Width | Depth | Type |
|---|---:|---:|---:|---:|---|
| 01 | 0 | 0 | 10 | 8 | lecture |
| 02 | 10 | 0 | 10 | 8 | lecture |
| 03 | 20 | 0 | 10 | 8 | lecture |
| 04 | 0 | 12 | 15 | 8 | lab |
| 05 | 15 | 12 | 15 | 8 | seminar |

The central corridor occupies the horizontal strip between Y=8 and Y=12.

Stair connections and entrances shall be represented in the navigation graph. The initial geometry is conceptual and not an engineering-validated building plan.

## 6. Student Cohorts

Each department shall contain four cohorts.

- Year 1: 63 students
- Year 2: 63 students
- Year 3: 62 students
- Year 4: 62 students

Identifier format:

cohort-{department}-y{year}

Examples:

- cohort-cse-y1
- cohort-cse-y2
- cohort-ece-y3
- cohort-mech-y4

Each cohort shall contain:

- id
- department_id
- name
- academic_year
- student_count
- home_building_id

Individual student records are not required.

## 7. Faculty Configuration

Each department shall contain 15 synthetic faculty members.

Identifier examples:

- faculty-cse-001
- faculty-cse-002
- faculty-ece-001
- faculty-civil-001
- faculty-mech-001

Each faculty record shall contain:

- id
- department_id
- name
- qualifications
- available_slot_ids
- max_daily_periods

Default maximum teaching load: 5 periods per day.

Faculty qualifications must reference valid subject codes.

Faculty substitution is permitted only when the replacement faculty member is qualified and available.

## 8. Academic Subjects

Suggested subject categories:

### CSE

- Programming Fundamentals
- Data Structures
- Java Programming
- Database Management Systems
- Artificial Intelligence
- Computer Networks
- Operating Systems

### ECE

- Electronic Devices
- Digital Electronics
- Signals and Systems
- Communication Systems
- Embedded Systems
- Microprocessors

### Civil

- Engineering Mechanics
- Surveying
- Structural Analysis
- Construction Materials
- Geotechnical Engineering
- Transportation Engineering

### Mechanical

- Engineering Mechanics
- Thermodynamics
- Fluid Mechanics
- Manufacturing Technology
- Machine Design
- Heat Transfer

The generator shall assign suitable subjects to academic years and faculty qualifications.

The subject catalog is illustrative and does not represent an official university syllabus.

## 9. Weekly Time Slots

Academic days:

- monday
- tuesday
- wednesday
- thursday
- friday

| Period | Start | End |
|---|---|---|
| 1 | 09:00 | 10:00 |
| 2 | 10:00 | 11:00 |
| 3 | 11:15 | 12:15 |
| 4 | 12:15 | 13:15 |
| 5 | 14:00 | 15:00 |
| 6 | 15:00 | 16:00 |

Identifier format:

{day}-{period}

Examples:

- monday-1
- tuesday-3
- friday-6

Multi-period sessions shall occupy consecutive compatible periods on the same academic day.

The assignment slot_id identifies the start. Under the default times a two-period lab can start at period 1, 3 or 5.

The generator shall not schedule a continuous laboratory session across a designated break.

## 10. Academic Sessions

Each session shall contain:

- id
- campus_id
- cohort_id
- faculty_id
- subject_code
- subject_name
- required_room_type
- enrollment
- duration_periods

Identifier example:

session-cse-y2-001

Proposed weekly workload per cohort:

- 12 lecture sessions of one period
- 2 laboratory sessions of two periods
- 1 seminar session of one period

Total across 16 cohorts:

- Lecture sessions: 192
- Laboratory sessions: 32
- Seminar sessions: 16
- Total academic sessions: 240
- Total occupied cohort-periods: 272

These counts are generation targets. The baseline must be validated before use.

## 11. Navigation Graph

The campus navigation graph shall contain:

- Building entrances
- Room door nodes
- Corridor nodes
- Stair nodes
- Outdoor pathway nodes

Each node shall contain:

- id
- x
- y
- elevation
- building_id
- floor_number
- node_type

Each edge shall contain:

- source
- target
- distance_m

Nodes use campus-global coordinates. Outdoor nodes use null building_id and floor_number. For the MVP, each edge is undirected and stored once.

Distances shall be calculated from the defined geometry or pathway length.

The graph shall support weighted shortest-path calculations.

Movement shall represent estimated cohort travel, not real-time tracking.

## 12. Shared JSON Structure

The complete campus dataset shall contain the following top-level properties:

- campus
- departments
- buildings
- floors
- rooms
- faculty
- cohorts
- subjects
- sessions
- time_slots
- navigation_graph
- baseline_assignments

The floors collection contains each floor's building ID, one-based number and building-local corridor rectangle. Subjects have campus-scoped codes and provide the names referenced by sessions and the codes referenced by faculty qualifications. Session faculty_id identifies the original instructor. Assignment faculty_id identifies the assigned instructor.

The intelligence module shall generate the dataset.

The backend shall validate and persist the dataset.

The frontend shall render the appropriate API representations of the dataset.

## 13. Example Room Object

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

## 14. Example Cohort Object

```json
{
  "id": "cohort-cse-y2",
  "department_id": "dept-cse",
  "home_building_id": "building-a",
  "name": "CSE Year 2",
  "academic_year": 2,
  "student_count": 63
}
```

## 15. Example Session Object

```json
{
  "id": "session-cse-y2-001",
  "campus_id": "campus-001",
  "cohort_id": "cohort-cse-y2",
  "faculty_id": "faculty-cse-001",
  "subject_code": "CSE-DS",
  "subject_name": "Data Structures",
  "required_room_type": "lecture",
  "enrollment": 63,
  "duration_periods": 1
}
```

## 16. Example Baseline Assignment

```json
{
  "session_id": "session-cse-y2-001",
  "room_id": "room-a-101",
  "faculty_id": "faculty-cse-001",
  "slot_id": "monday-1",
  "status": "scheduled"
}
```

The example assumes the referenced faculty member is qualified and available.

## 17. Demonstration Scenarios

### Scenario 1: Classroom Maintenance

Close room A-101 on Monday during periods 1–3.

### Scenario 2: Floor Closure

Close floor 2 of building B on Tuesday and Wednesday.

### Scenario 3: Faculty Absence

Make faculty-cse-001 unavailable on Monday.

### Scenario 4: Capacity Reduction

Reduce the capacity of room A-101 to 30 students on Monday.

### Scenario 5: Infeasible Scenario

Close all academic buildings for the entire academic week.

The system must report that complete recovery is impossible under the available resources.

The actual impact of every scenario shall be calculated from the generated baseline.

The demonstration scenarios must be tested to ensure they produce meaningful disruption results.

## 18. Baseline Validation

Before a dataset is accepted:

- Exactly four buildings must exist.
- Exactly 80 rooms must exist.
- Exactly 1,000 students must be represented.
- All entity identifiers must be unique within their defined scope.
- All entity references must be valid.
- All required sessions must be scheduled.
- Room capacities must accommodate assigned cohorts.
- Faculty must be qualified and available.
- No classroom, faculty or cohort may be double-booked.
- Multi-period sessions must occupy valid periods.
- Room types must match session requirements.
- Navigation graph references must be valid.

The independent verifier must confirm baseline feasibility.

## 19. Reproducibility

The campus generator shall accept a seed.

The same seed, generator version and configuration should produce identical campus data.

A checksum shall identify the generated dataset.

Optimization results may vary depending on solver configuration and parallel execution. The system shall not promise identical solver output unless reproducibility has been tested.

## 20. Planned Shared Files

The following implementation files shall be created during the permitted development phase:

- shared/models.py
- shared/campus-schema.json
- shared/api-contract.json
- shared/fixtures/sample-campus.json
- shared/fixtures/sample-scenario.json
- shared/fixtures/sample-world.json
- shared/fixtures/sample-solution.json

Fixtures must conform to the approved machine-readable schemas.

Illustrative fixtures use dataset_kind illustrative_fixture on campus and world payloads. They use a reduced campus and are reserved for contract tests. The campus schema is generated from Pydantic. The API artifact is generated from the actual FastAPI routes once available.

---

**PARALLEL WORLD — Simulate Before You Decide.**
