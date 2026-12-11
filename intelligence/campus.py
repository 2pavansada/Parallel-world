"""Seeded campus content and constructive baseline timetable."""

from hashlib import sha256
import json
from random import Random
from uuid import uuid4

from shared.models import (
    AcademicSession, CampusDataset, CampusGenerationConfig, Cohort, Faculty, RoomType,
    ScheduledAssignment, Subject, TimeSlot,
)
from intelligence.geometry import build_layout
from intelligence.schedule import occupied_slots

SUBJECTS = {
    "CSE": ("Programming Fundamentals", "Data Structures", "Java Programming",
            "Database Management Systems", "Artificial Intelligence", "Computer Networks", "Operating Systems"),
    "ECE": ("Electronic Devices", "Digital Electronics", "Signals and Systems",
            "Communication Systems", "Embedded Systems", "Microprocessors"),
    "CIVIL": ("Engineering Mechanics", "Surveying", "Structural Analysis",
              "Construction Materials", "Geotechnical Engineering", "Transportation Engineering"),
    "MECH": ("Engineering Mechanics", "Thermodynamics", "Fluid Mechanics",
             "Manufacturing Technology", "Machine Design", "Heat Transfer"),
}


def generate_campus(config: CampusGenerationConfig) -> CampusDataset:
    rng = Random(config.seed)
    departments, buildings, floors, rooms, graph = build_layout(config)
    slots = [
        TimeSlot(id=f"{day}-{period}", day=day, period=period, start_time=start, end_time=end)
        for day in config.academic_days
        for period, (start, end) in enumerate(config.period_times, start=1)
    ]
    by_period = {(slot.day, slot.period): slot for slot in slots}
    eligible_lab_starts = {
        day: [
            slot for slot in slots if slot.day == day
            and occupied_slots(by_period, slot, config.lab_duration_periods)
        ]
        for day in config.academic_days
    }
    faculty, cohorts, subjects, sessions, assignments = [], [], [], [], []
    for department, building in zip(departments, buildings, strict=True):
        prefix = department.code.lower()
        catalog = [
            Subject(code=f"{department.code}-{i:02}", department_id=department.id, name=name)
            for i, name in enumerate(SUBJECTS[department.code], start=1)
        ]
        subjects.extend(catalog)
        roster = [
            Faculty(
                id=f"faculty-{prefix}-{i:03}", department_id=department.id,
                name=f"{department.code} Faculty {i:03}",
                qualifications=[catalog[(i - 1) % len(catalog)].code],
                available_slot_ids=[slot.id for slot in slots],
                max_daily_periods=config.max_daily_periods,
            )
            for i in range(1, config.faculty_per_department + 1)
        ]
        faculty.extend(roster)
        for year, size in enumerate(config.cohort_sizes, start=1):
            cohort = Cohort(
                id=f"cohort-{prefix}-y{year}", department_id=department.id,
                home_building_id=building.id, name=f"{department.code} Year {year}",
                academic_year=year, student_count=size,
            )
            cohorts.append(cohort)
            # Each cohort has a dedicated primary room of each type on its home floor.
            room_by_type = {}
            for room in rooms:
                if room.building_id == building.id and room.floor_number == year:
                    room_by_type.setdefault(room.room_type, room)
            teachers = dict(zip(RoomType, roster[(year - 1) * 3:year * 3], strict=True))
            lab_days = set(rng.sample(config.academic_days, config.labs_per_cohort))
            seminar_day = rng.choice([day for day in config.academic_days if day not in lab_days])
            extra_lecture_days = set(rng.sample(config.academic_days, 2))
            sequence = 0
            for day in config.academic_days:
                open_slots = [slot for slot in slots if slot.day == day]
                planned = []
                if day in lab_days:
                    start = rng.choice(eligible_lab_starts[day])
                    footprint = occupied_slots(by_period, start, config.lab_duration_periods)
                    planned.append((RoomType.LAB, start, config.lab_duration_periods))
                    open_slots = [slot for slot in open_slots if slot not in footprint]
                # Anchor one lecture early in the day and distribute the remaining singles by seed.
                planned.append((RoomType.LECTURE, open_slots.pop(0), 1))
                rng.shuffle(open_slots)
                if day == seminar_day:
                    planned.append((RoomType.SEMINAR, open_slots.pop(), 1))
                for _ in range(1 + (day in extra_lecture_days)):
                    planned.append((RoomType.LECTURE, open_slots.pop(), 1))
                for kind, start, duration in sorted(planned, key=lambda item: item[1].period):
                    sequence += 1
                    teacher = teachers[kind]
                    subject = next(subject for subject in catalog if subject.code in teacher.qualifications)
                    session_id = f"session-{prefix}-y{year}-{sequence:03}"
                    sessions.append(AcademicSession(
                        id=session_id, campus_id="content", cohort_id=cohort.id, faculty_id=teacher.id,
                        subject_code=subject.code, subject_name=subject.name, required_room_type=kind,
                        enrollment=size, duration_periods=duration,
                    ))
                    assignments.append(ScheduledAssignment(
                        session_id=session_id, status="scheduled", room_id=room_by_type[kind].id,
                        faculty_id=teacher.id, slot_id=start.id,
                    ))

    collections = {
        "departments": departments, "buildings": buildings, "floors": floors, "rooms": rooms,
        "faculty": faculty, "cohorts": cohorts, "subjects": subjects, "sessions": sessions,
        "time_slots": slots, "baseline_assignments": assignments,
    }
    content = {
        key: [item.model_dump(mode="json", exclude_none=key in {"buildings", "rooms"}) for item in items] for key, items in collections.items()
    }
    content.update(navigation_graph=graph.model_dump(mode="json"), config=config.model_dump(mode="json"), version="3A.1")
    checksum = sha256(json.dumps(content, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    campus_id = f"campus-{uuid4().hex}"
    collections["sessions"] = [session.model_copy(update={"campus_id": campus_id}) for session in sessions]
    return CampusDataset(
        campus={
            "id": campus_id, "name": config.name, "seed": config.seed,
            "generator_version": "3A.1", "checksum": checksum,
        },
        navigation_graph=graph, **collections,
    )
