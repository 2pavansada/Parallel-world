"""Bounded configuration for the procedural campus builder."""

from itertools import combinations
from typing import Annotated

from pydantic import Field, StringConstraints, model_validator

from shared.models import ContractModel, Identifier, Label, RoomType

Name = Annotated[Label, StringConstraints(max_length=80)]
Color = Annotated[str, StringConstraints(pattern=r"^#[0-9a-fA-F]{6}$")]


class RoomInput(ContractModel):
    code: Identifier
    name: Name
    kind: RoomType
    capacity: int = Field(ge=1, le=500)
    floor: int = Field(ge=1, le=6)
    side: Annotated[str, StringConstraints(pattern="^(north|south)$")]
    x: float = Field(ge=0, le=100)
    width: float = Field(ge=2, le=100)
    depth: float = Field(ge=2, le=50)


class BuildingInput(ContractModel):
    code: Identifier
    name: Name
    department: Identifier
    x: float = Field(ge=-500, le=500)
    y: float = Field(ge=-500, le=500)
    width: float = Field(ge=8, le=100)
    depth: float = Field(ge=10, le=80)
    floors: int = Field(ge=1, le=6)
    floor_height: float = Field(ge=2.5, le=8)
    color: Color = "#557c8c"
    corridor_width: float = Field(ge=2, le=8, default=4)
    floor_corridors: dict[Annotated[int, Field(ge=1, le=6)], Annotated[float, Field(ge=2, le=8)]] = Field(default_factory=dict)
    photos: tuple[Identifier, ...] = Field(default=(), max_length=4)
    rooms: tuple[RoomInput, ...] = Field(max_length=60)

    def corridor_for(self, floor: int) -> float:
        return self.floor_corridors.get(floor, self.corridor_width)


class DepartmentInput(ContractModel):
    code: Identifier
    name: Name
    faculty: int = Field(ge=1, le=20)


class CohortInput(ContractModel):
    code: Identifier
    department: Identifier
    home: Identifier
    year: int = Field(ge=1, le=4)
    size: int = Field(ge=1, le=500)


class Requirement(ContractModel):
    code: Identifier
    subject: Name
    cohort: Identifier
    kind: RoomType
    count: int = Field(ge=1, le=20)
    duration: int = Field(ge=1, le=3)
    qualified_staff: tuple[Annotated[int, Field(ge=1, le=20)], ...] = Field(min_length=1, max_length=20)


class BuilderConfig(ContractModel):
    name: Name
    institution: Name
    description: str = Field(max_length=1000)
    photos: tuple[Identifier, ...] = Field(default=(), max_length=4)
    departments: tuple[DepartmentInput, ...] = Field(min_length=1, max_length=8)
    buildings: tuple[BuildingInput, ...] = Field(min_length=1, max_length=8)
    cohorts: tuple[CohortInput, ...] = Field(min_length=1, max_length=24)
    requirements: tuple[Requirement, ...] = Field(min_length=1, max_length=60)

    @model_validator(mode="after")
    def validate_layout(self):
        def unique(records):
            keys = {item.code.casefold() for item in records}
            if len(keys) != len(records) or any(len(key) > 32 for key in keys):
                raise ValueError("Identifiers must be unique within each category and at most 32 characters.")
            return {item.code: item for item in records}

        departments = unique(self.departments)
        buildings = unique(self.buildings)
        cohorts = unique(self.cohorts)
        unique(self.requirements)
        rooms = tuple(room for b in self.buildings for room in b.rooms)
        unique(rooms)
        if len(rooms) > 100 or sum(r.count for r in self.requirements) > 240:
            raise ValueError("Use at most 100 rooms and 240 weekly sessions.")
        for a, b in combinations(self.buildings, 2):
            if (a.x - .5 < b.x + b.width and b.x - .5 < a.x + a.width and
                    a.y - .5 < b.y + b.depth and b.y - .5 < a.y + a.depth):
                raise ValueError(f"Buildings {a.code} and {b.code} overlap or leave less than 0.5 m of clearance.")
        for building in self.buildings:
            if building.department not in departments:
                raise ValueError(f"Unknown department for {building.code}.")
            # Reserve the first metre for the stair and entrance landing.
            if any(floor > building.floors for floor in building.floor_corridors):
                raise ValueError(f"Corridor settings reference a missing floor in {building.code}.")
            for room in building.rooms:
                if (room.floor > building.floors or room.x < 1 or room.x + room.width > building.width
                        or room.depth > (building.depth - building.corridor_for(room.floor)) / 2):
                    raise ValueError(f"Room {room.code} exceeds its floor or corridor layout.")
            for a, b in combinations(building.rooms, 2):
                if (a.floor == b.floor and a.side == b.side and
                        a.x < b.x + b.width and b.x < a.x + a.width):
                    raise ValueError(f"Rooms {a.code} and {b.code} overlap or leave less than 0.5 m of clearance.")
        for cohort in self.cohorts:
            if cohort.department not in departments:
                raise ValueError(f"Cohort {cohort.code} references unknown department {cohort.department}. Select its Department in Academics.")
            if cohort.home not in buildings:
                raise ValueError(f"Cohort {cohort.code} references unknown home building {cohort.home}. Select its Home building in Academics.")
        for req in self.requirements:
            cohort = cohorts.get(req.cohort)
            if cohort is None or max(req.qualified_staff) > departments[cohort.department].faculty:
                raise ValueError(f"Unknown cohort or instructor for {req.code}.")
            if req.kind == RoomType.LAB and req.duration < 2:
                raise ValueError(f"Lab {req.code} needs at least two consecutive periods.")
        return self

    def photo_ids(self):
        return set(self.photos).union(*(b.photos for b in self.buildings))


class BuilderDraft(ContractModel):
    id: Identifier
    config: dict


class SavedCampus(ContractModel):
    id: Identifier
    name: Label
    custom: bool


class ReferenceImage(ContractModel):
    id: Identifier
    color: Color

