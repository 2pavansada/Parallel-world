"""Install the verified Friday *baseline*. All disruption and recovery use normal API jobs."""

import argparse
from hashlib import sha256
from pathlib import Path

from backend.config import Settings
from backend.database import Repository
from intelligence.custom_campus import build_dataset
from intelligence.engine import CampusIntelligence
from shared.builder import BuilderConfig
from shared.models import CampusDataset, ScheduledAssignment

CAMPUS_ID = "pscmr-friday-relocation-v1"
FRIDAY_TIMETABLE = {"MATH": (4, "TE-104"), "PRO": (5, "TE-101"), "DS": (6, "TE-104")}


def install(database: Path) -> str:
    config = BuilderConfig.model_validate_json(Path(__file__).with_name("pscmr-relocation.json").read_bytes())
    campus = build_dataset(config, CAMPUS_ID)
    rooms = {room.room_code: room.id for room in campus.rooms}
    assignments = []
    for session in campus.sessions:
        period, room = FRIDAY_TIMETABLE[session.subject_code]
        assignments.append(ScheduledAssignment(
            session_id=session.id, faculty_id=session.faculty_id, status="scheduled",
            room_id=rooms[room], slot_id=f"friday-{period}",
        ))
    data = campus.model_dump()
    data["baseline_assignments"] = assignments
    campus = CampusDataset.model_validate(data)
    checksum = sha256(campus.model_dump_json(exclude={"campus": {"checksum"}}).encode()).hexdigest()
    campus = campus.model_copy(update={"campus": campus.campus.model_copy(update={"checksum": checksum})})
    repo = Repository(database)
    repo.initialize()
    with repo.transaction() as db:
        exists = db.execute("SELECT 1 FROM campuses WHERE id = ?", (CAMPUS_ID,)).fetchone()
    engine = CampusIntelligence()
    if exists:
        stored = repo.campus(CAMPUS_ID)
        current = repo.current(CAMPUS_ID)
        if stored.campus.checksum != checksum or set(current.assignments) != set(assignments):
            raise ValueError("The demo ID already belongs to a different baseline.")
        campus = stored
    else:
        campus, current = engine.baseline(campus)
    checked = engine.verify(campus, current)
    if not checked.passed or checked.unscheduled_sessions:
        raise ValueError("The Friday baseline failed independent scheduling verification.")
    if not exists:
        repo.save_campus(campus, current, builder=(CAMPUS_ID + "-draft", config.model_dump_json()),
                         create_draft=True)
    return current.id


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=Settings.from_env().database_path)
    args = parser.parse_args()
    world_id = install(args.database)
    print(f"Verified PSCMR - Friday Relocation Demo in {args.database.resolve()} ({world_id})")
