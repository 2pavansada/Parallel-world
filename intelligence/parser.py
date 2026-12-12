"""A small offline grammar for confirmed campus disruption windows."""

import re

from pydantic import TypeAdapter

from shared.api_models import ParseScenarioResponse
from shared.models import CampusDataset, DisruptionEvent, ParseStatus, Weekday, validate_event_targets

EVENT = TypeAdapter(DisruptionEvent)
FLOORS = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6}
ALL_BUILDINGS = r"(?:all (?:four |academic )?buildings|(?:the )?(?:entire|whole) campus)"
RULES = (
    ("floor_closure", rf"close (?:the )?(?P<ordinal>{'|'.join(FLOORS)}) floor (?:of|in) (?:building )?(?P<target>.+)"),
    ("floor_closure", r"close floor (?P<floor>\d+) (?:of|in) (?:building )?(?P<target>.+)"),
    ("building_closure", r"close (?:building |buildings )(?P<target>.+)"),
    ("building_closure", rf"close (?P<target>{ALL_BUILDINGS})"),
    ("room_closure", r"close (?:the )?room (?P<target>.+)"),
    ("faculty_absence", r"make (?:faculty member )?(?P<target>.+) unavailable"),
    ("capacity_reduction", r"reduce (?:the )?(?:capacity of (?:room )?(?P<first>.+)|room (?P<target>.+) capacity) to (?P<capacity>\d+) *(?:students|seats)?"),
)
DAY_PATTERN = "|".join(day.value for day in Weekday)
DAY_LIST = rf"(?:{DAY_PATTERN})(?:(?:, ?(?:and )?| and )(?:{DAY_PATTERN}))*"
WINDOW = re.compile(
    rf"(?P<action>.+?) (?:on (?P<days>{DAY_LIST})|(?:for )?(?:the )?(?P<week>(?:entire academic|complete academic|academic|entire|complete) week))"
    r"(?: (?:during |in )?periods? (?P<periods>\d+(?: *[-–] *\d+| to \d+| and \d+|, *(?:and )?\d+)*))?"
)


def _resolve(candidates, target, aliases, label):
    matches = [
        entity for entity in candidates
        if target in {" ".join(alias.casefold().split()) for alias in aliases(entity)}
    ]
    if len(matches) != 1:
        raise ValueError(f"Specify one known {label} by its unique identifier.")
    return matches[0].id


def _window(campus, match):
    days = (
        tuple(dict.fromkeys(Weekday(day) for day in re.findall(DAY_PATTERN, match["days"])))
        if match["days"] else tuple(dict.fromkeys(slot.day for slot in campus.time_slots))
    )
    if not match["periods"]:
        periods_by_day = [{slot.period for slot in campus.time_slots if slot.day == day} for day in days]
        if not periods_by_day or not periods_by_day[0] or any(p != periods_by_day[0] for p in periods_by_day):
            raise ValueError("Specify the periods explicitly for these days.")
        return days, tuple(sorted(periods_by_day[0]))
    periods = set()
    for part in re.split(r", *(?:and )?| and ", match["periods"]):
        bounds = re.split(r" *[-–] *| to ", part)
        values = tuple(map(int, bounds))
        if any(not 1 <= value <= 6 for value in values) or values[0] > values[-1]:
            raise ValueError("Use ascending period ranges from 1 through 6.")
        periods.update(range(values[0], values[-1] + 1))
    return days, tuple(sorted(periods))


def _parse_clause(campus, clause, offset):
    match = WINDOW.fullmatch(clause)
    if match is None:
        raise ValueError("Specify a supported weekday or the entire academic week and valid periods.")
    days, periods = _window(campus, match)
    for kind, pattern in RULES:
        action = re.fullmatch(pattern, match["action"])
        if action is None:
            continue
        fields = action.groupdict()
        target = fields.get("target") or fields.get("first")
        if kind in {"building_closure", "floor_closure"}:
            if kind == "building_closure" and re.fullmatch(ALL_BUILDINGS, target):
                targets = [building.id for building in campus.buildings]
            else:
                targets = [_resolve(campus.buildings, target, lambda b: (b.id, b.code, b.name), "building")]
        elif kind == "faculty_absence":
            targets = [_resolve(
                campus.faculty, target, lambda f: (f.id, f.name, "faculty " + f.name), "faculty member",
            )]
        else:
            targets = [_resolve(campus.rooms, target, lambda r: (r.id, r.room_code, r.name or r.room_code), "room")]
        extra = {}
        if fields.get("ordinal"):
            extra["floor_number"] = FLOORS[fields["ordinal"]]
        elif fields.get("floor") is not None:
            extra["floor_number"] = int(fields["floor"])
            if extra["floor_number"] < 1:
                raise ValueError("Floor numbers start at 1.")
        if fields.get("capacity") is not None:
            extra["new_capacity"] = int(fields["capacity"])
        return [
            EVENT.validate_python({
                "id": f"event-{index:03}", "type": kind, "target_id": target_id,
                "days": days, "periods": periods, **extra,
            })
            for index, target_id in enumerate(targets, start=offset + 1)
        ]
    raise ValueError("Specify the resource and any required floor number or new capacity.")


def parse_statement(campus: CampusDataset, statement: str) -> ParseScenarioResponse:
    clauses = [" ".join(clause.strip().rstrip(".").casefold().split()) for clause in statement.split(";")]
    if any(not re.match(r"^(?:close|make|reduce)\b", clause) for clause in clauses):
        return ParseScenarioResponse(
            status=ParseStatus.UNSUPPORTED, events=(),
            clarification="Use a room, floor or building closure, faculty absence, or room capacity reduction.",
        )
    events = []
    try:
        for clause in clauses:
            events.extend(_parse_clause(campus, clause, len(events)))
        validate_event_targets(events, campus)
    except ValueError as exc:
        return ParseScenarioResponse(
            status=ParseStatus.CLARIFICATION_REQUIRED, events=(), clarification=str(exc),
        )
    return ParseScenarioResponse(status=ParseStatus.PARSED, events=events, clarification=None)
