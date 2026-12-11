CREATE TABLE IF NOT EXISTS campuses (
    id TEXT PRIMARY KEY NOT NULL,
    metadata_json TEXT NOT NULL,
    layout_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS departments (
    campus_id TEXT NOT NULL REFERENCES campuses(id), id TEXT NOT NULL, payload TEXT NOT NULL,
    PRIMARY KEY (campus_id, id)
);
CREATE TABLE IF NOT EXISTS buildings (
    campus_id TEXT NOT NULL, id TEXT NOT NULL, department_id TEXT NOT NULL, payload TEXT NOT NULL,
    PRIMARY KEY (campus_id, id),
    FOREIGN KEY (campus_id, department_id) REFERENCES departments(campus_id, id)
);
CREATE TABLE IF NOT EXISTS rooms (
    campus_id TEXT NOT NULL, id TEXT NOT NULL, building_id TEXT NOT NULL, payload TEXT NOT NULL,
    PRIMARY KEY (campus_id, id),
    FOREIGN KEY (campus_id, building_id) REFERENCES buildings(campus_id, id)
);
CREATE TABLE IF NOT EXISTS faculty (
    campus_id TEXT NOT NULL, id TEXT NOT NULL, department_id TEXT NOT NULL, payload TEXT NOT NULL,
    PRIMARY KEY (campus_id, id),
    FOREIGN KEY (campus_id, department_id) REFERENCES departments(campus_id, id)
);
CREATE TABLE IF NOT EXISTS cohorts (
    campus_id TEXT NOT NULL, id TEXT NOT NULL, department_id TEXT NOT NULL,
    home_building_id TEXT NOT NULL, payload TEXT NOT NULL,
    PRIMARY KEY (campus_id, id),
    FOREIGN KEY (campus_id, department_id) REFERENCES departments(campus_id, id),
    FOREIGN KEY (campus_id, home_building_id) REFERENCES buildings(campus_id, id)
);
CREATE TABLE IF NOT EXISTS subjects (
    campus_id TEXT NOT NULL, id TEXT NOT NULL, department_id TEXT NOT NULL, payload TEXT NOT NULL,
    PRIMARY KEY (campus_id, id),
    FOREIGN KEY (campus_id, department_id) REFERENCES departments(campus_id, id)
);
CREATE TABLE IF NOT EXISTS time_slots (
    campus_id TEXT NOT NULL REFERENCES campuses(id), id TEXT NOT NULL, payload TEXT NOT NULL,
    PRIMARY KEY (campus_id, id)
);
CREATE TABLE IF NOT EXISTS sessions (
    campus_id TEXT NOT NULL, id TEXT NOT NULL, cohort_id TEXT NOT NULL, faculty_id TEXT NOT NULL,
    subject_code TEXT NOT NULL, payload TEXT NOT NULL,
    PRIMARY KEY (campus_id, id),
    FOREIGN KEY (campus_id, cohort_id) REFERENCES cohorts(campus_id, id),
    FOREIGN KEY (campus_id, faculty_id) REFERENCES faculty(campus_id, id),
    FOREIGN KEY (campus_id, subject_code) REFERENCES subjects(campus_id, id)
);
CREATE TABLE IF NOT EXISTS scenarios (
    id TEXT PRIMARY KEY NOT NULL, campus_id TEXT NOT NULL REFERENCES campuses(id),
    payload TEXT NOT NULL, UNIQUE (campus_id, id)
);
CREATE TABLE IF NOT EXISTS worlds (
    id TEXT PRIMARY KEY NOT NULL, campus_id TEXT NOT NULL REFERENCES campuses(id),
    scenario_id TEXT, parent_world_id TEXT,
    world_type TEXT NOT NULL CHECK (world_type IN ('current', 'problem', 'optimized')),
    payload TEXT NOT NULL, UNIQUE (campus_id, id), UNIQUE (scenario_id, id),
    FOREIGN KEY (campus_id, scenario_id) REFERENCES scenarios(campus_id, id),
    FOREIGN KEY (campus_id, parent_world_id) REFERENCES worlds(campus_id, id),
    CHECK ((world_type = 'current' AND scenario_id IS NULL AND parent_world_id IS NULL) OR
           (world_type <> 'current' AND scenario_id IS NOT NULL AND parent_world_id IS NOT NULL))
);
CREATE UNIQUE INDEX IF NOT EXISTS one_current ON worlds(campus_id) WHERE world_type = 'current';
CREATE UNIQUE INDEX IF NOT EXISTS one_problem ON worlds(scenario_id) WHERE world_type = 'problem';
CREATE TABLE IF NOT EXISTS assignments (
    campus_id TEXT NOT NULL, world_id TEXT NOT NULL, session_id TEXT NOT NULL,
    room_id TEXT, faculty_id TEXT, slot_id TEXT,
    status TEXT NOT NULL,
    PRIMARY KEY (world_id, session_id),
    FOREIGN KEY (campus_id, world_id) REFERENCES worlds(campus_id, id),
    FOREIGN KEY (campus_id, session_id) REFERENCES sessions(campus_id, id),
    FOREIGN KEY (campus_id, room_id) REFERENCES rooms(campus_id, id),
    FOREIGN KEY (campus_id, faculty_id) REFERENCES faculty(campus_id, id),
    FOREIGN KEY (campus_id, slot_id) REFERENCES time_slots(campus_id, id),
    CHECK ((status = 'scheduled' AND room_id IS NOT NULL AND faculty_id IS NOT NULL AND slot_id IS NOT NULL) OR
           (status = 'unscheduled' AND room_id IS NULL AND faculty_id IS NULL AND slot_id IS NULL))
);
CREATE TABLE IF NOT EXISTS optimization_results (
    id TEXT PRIMARY KEY NOT NULL, scenario_id TEXT NOT NULL,
    problem_world_id TEXT NOT NULL, optimized_world_id TEXT,
    created_at TEXT NOT NULL, payload TEXT NOT NULL,
    FOREIGN KEY (scenario_id, problem_world_id) REFERENCES worlds(scenario_id, id),
    FOREIGN KEY (scenario_id, optimized_world_id) REFERENCES worlds(scenario_id, id)
);
CREATE INDEX IF NOT EXISTS latest_solution ON optimization_results(scenario_id, created_at DESC, id DESC);
CREATE TRIGGER IF NOT EXISTS no_world_update BEFORE UPDATE ON worlds
BEGIN SELECT RAISE(ABORT, 'World snapshots are immutable'); END;
CREATE TRIGGER IF NOT EXISTS no_world_delete BEFORE DELETE ON worlds
BEGIN SELECT RAISE(ABORT, 'World snapshots are immutable'); END;
CREATE TRIGGER IF NOT EXISTS no_assignment_update BEFORE UPDATE ON assignments
BEGIN SELECT RAISE(ABORT, 'World assignments are immutable'); END;
CREATE TRIGGER IF NOT EXISTS no_assignment_delete BEFORE DELETE ON assignments
BEGIN SELECT RAISE(ABORT, 'World assignments are immutable'); END;

CREATE TABLE IF NOT EXISTS builder_drafts (
    id TEXT PRIMARY KEY,
    config TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS builder_images (
    id TEXT PRIMARY KEY,
    draft_id TEXT NOT NULL REFERENCES builder_drafts(id),
    data BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS builder_campuses (
    campus_id TEXT PRIMARY KEY REFERENCES campuses(id),
    draft_id TEXT NOT NULL REFERENCES builder_drafts(id),
    config TEXT NOT NULL
);
