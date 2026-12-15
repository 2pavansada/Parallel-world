import json
import sqlite3
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from backend.errors import missing
from shared.models import CampusDataset, OptimizationSolution, Scenario, World, WorldType


# Parent rows precede their dependents. Column names are internal constants.
ENTITIES = {
    "departments": ("id",),
    "buildings": ("id", "department_id"),
    "rooms": ("id", "building_id"),
    "faculty": ("id", "department_id"),
    "cohorts": ("id", "department_id", "home_building_id"),
    "subjects": ("code", "department_id"),
    "time_slots": ("id",),
    "sessions": ("id", "cohort_id", "faculty_id", "subject_code"),
}


class Repository:
    def __init__(self, path: Path):
        self.path = path

    @contextmanager
    def transaction(self, *, write: bool = False):
        db = sqlite3.connect(self.path, timeout=5, isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys = ON")
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def initialize(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
        with self.transaction(write=True) as db:
            # executescript commits any existing transaction before running the script.
            db.executescript("BEGIN IMMEDIATE;\n" + schema + "\nCOMMIT;")

    def save_campus(self, dataset: CampusDataset, current: World, *, builder: tuple[str, str] | None = None,
                    create_draft: bool = False) -> None:
        current.validate_against_campus(dataset)
        if current.world_type != WorldType.CURRENT or {
            a.session_id: a for a in current.assignments
        } != {a.session_id: a for a in dataset.baseline_assignments}:
            raise ValueError("Current World must contain the dataset baseline")
        with self.transaction(write=True) as db:
            db.execute(
                "INSERT INTO campuses VALUES (?, ?, ?)",
                (
                    dataset.campus.id, dataset.campus.model_dump_json(),
                    json.dumps(dataset.model_dump(mode="json", include={"floors", "navigation_graph"})),
                ),
            )
            for table, fields in ENTITIES.items():
                columns = ("campus_id", "id", *fields[1:], "payload")
                placeholders = ", ".join("?" for _ in columns)
                db.executemany(
                    f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders})",
                    (
                        (dataset.campus.id, *(getattr(row, field) for field in fields), row.model_dump_json())
                        for row in getattr(dataset, table)
                    ),
                )
            self._insert_world(db, current)
            if builder:
                if create_draft:
                    db.execute("INSERT INTO builder_drafts VALUES (?, ?)", builder)
                db.execute("INSERT INTO builder_campuses VALUES (?, ?, ?)", (dataset.campus.id, *builder))

    def campus(self, campus_id: str) -> CampusDataset:
        with self.transaction() as db:
            row = db.execute("SELECT * FROM campuses WHERE id = ?", (campus_id,)).fetchone()
            if row is None:
                raise missing("Campus")
            current = self._find_world(db, WorldType.CURRENT, campus_id)
            data = json.loads(row["layout_json"])
            data["campus"] = json.loads(row["metadata_json"])
            data["baseline_assignments"] = current.assignments
            for table in ENTITIES:
                data[table] = [
                    json.loads(item["payload"]) for item in db.execute(
                        f"SELECT payload FROM {table} WHERE campus_id = ? ORDER BY id", (campus_id,)
                    )
                ]
            return CampusDataset.model_validate(data)

    def current(self, campus_id: str) -> World:
        with self.transaction() as db:
            world = self._find_world(db, WorldType.CURRENT, campus_id)
            if world is None:
                raise missing("Current World")
            return world

    def world(self, world_id: str) -> World:
        with self.transaction() as db:
            return self._world(db, world_id)

    def save_scenario(self, scenario: Scenario) -> None:
        with self.transaction(write=True) as db:
            db.execute(
                "INSERT INTO scenarios VALUES (?, ?, ?)",
                (scenario.id, scenario.campus_id, scenario.model_dump_json()),
            )

    def scenario(self, scenario_id: str) -> Scenario:
        with self.transaction() as db:
            row = db.execute("SELECT payload FROM scenarios WHERE id = ?", (scenario_id,)).fetchone()
            if row is None:
                raise missing("Scenario")
            return Scenario.model_validate_json(row["payload"])

    def problem(self, scenario_id: str) -> World | None:
        with self.transaction() as db:
            return self._find_world(db, WorldType.PROBLEM, scenario_id)

    def save_problem(self, world: World) -> World:
        if world.world_type != WorldType.PROBLEM:
            raise ValueError("Expected a Problem World")
        with self.transaction(write=True) as db:
            existing = self._find_world(db, WorldType.PROBLEM, world.scenario_id)
            if existing is not None:
                return existing
            world.validate_parent(self._world(db, world.parent_world_id))
            self._insert_world(db, world)
            return world

    def save_solution(self, solution: OptimizationSolution) -> None:
        world = solution.optimized_world
        with self.transaction(write=True) as db:
            problem = self._world(db, solution.problem_world_id)
            if problem.world_type != WorldType.PROBLEM or problem.scenario_id != solution.scenario_id:
                raise ValueError("Solution must reference the scenario's Problem World")
            if world is not None:
                world.validate_parent(problem)
                self._insert_world(db, world)
            db.execute(
                "INSERT INTO optimization_results VALUES (?, ?, ?, ?, ?, ?)",
                (
                    solution.solution_id, solution.scenario_id, solution.problem_world_id,
                    world.id if world else None, datetime.now(UTC).isoformat(),
                    solution.model_dump_json(exclude={"optimized_world"}),
                ),
            )

    def solution(self, solution_id: str) -> OptimizationSolution:
        with self.transaction() as db:
            row = db.execute("SELECT * FROM optimization_results WHERE id = ?", (solution_id,)).fetchone()
            if row is None:
                raise missing("Solution")
            return self._solution(db, row)

    def latest_solution(self, scenario_id: str) -> OptimizationSolution | None:
        with self.transaction() as db:
            row = db.execute(
                """SELECT * FROM optimization_results WHERE scenario_id = ?
                   ORDER BY created_at DESC, id DESC LIMIT 1""", (scenario_id,)
            ).fetchone()
            return self._solution(db, row) if row else None

    def _solution(self, db: sqlite3.Connection, row: sqlite3.Row) -> OptimizationSolution:
        data = json.loads(row["payload"])
        world_id = row["optimized_world_id"]
        data["optimized_world"] = self._world(db, world_id) if world_id else None
        return OptimizationSolution.model_validate(data)

    def _find_world(self, db: sqlite3.Connection, kind: WorldType, owner: str) -> World | None:
        column = "campus_id" if kind == WorldType.CURRENT else "scenario_id"
        row = db.execute(
            f"SELECT id FROM worlds WHERE {column} = ? AND world_type = ?", (owner, kind)
        ).fetchone()
        return self._world(db, row["id"]) if row else None

    @staticmethod
    def _world(db: sqlite3.Connection, world_id: str) -> World:
        row = db.execute("SELECT payload FROM worlds WHERE id = ?", (world_id,)).fetchone()
        if row is None:
            raise missing("World")
        data = json.loads(row["payload"])
        data["assignments"] = [
            dict(assignment) for assignment in db.execute(
                """SELECT session_id, room_id, faculty_id, slot_id, status FROM assignments
                   WHERE world_id = ? ORDER BY session_id""", (world_id,)
            )
        ]
        return World.model_validate(data)

    @staticmethod
    def _insert_world(db: sqlite3.Connection, world: World) -> None:
        db.execute(
            "INSERT INTO worlds VALUES (?, ?, ?, ?, ?, ?)",
            (
                world.id, world.campus_id, world.scenario_id, world.parent_world_id,
                world.world_type, world.model_dump_json(exclude={"assignments"}),
            ),
        )
        db.executemany(
            "INSERT INTO assignments VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                (world.campus_id, world.id, a.session_id, a.room_id, a.faculty_id, a.slot_id, a.status)
                for a in world.assignments
            ),
        )
