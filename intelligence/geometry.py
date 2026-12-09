"""Conceptual building geometry and weighted pedestrian connections."""

from math import dist

from shared.models import (
    Building, CampusGenerationConfig, Department, FloorLayout, NavigationEdge, NavigationGraph,
    NavigationNode, NodeType, Point2D, Rect, Room, RoomType,
)

DEPARTMENTS = (
    ("CSE", "Computer Science and Engineering", "CSE Block"),
    ("ECE", "Electronics and Communication Engineering", "ECE Block"),
    ("CIVIL", "Civil Engineering", "Civil Block"),
    ("MECH", "Mechanical Engineering", "Mechanical Block"),
)
ROOM_LAYOUT = (
    (RoomType.LECTURE, 0, 0, 10, 8),
    (RoomType.LECTURE, 10, 0, 10, 8),
    (RoomType.LECTURE, 20, 0, 10, 8),
    (RoomType.LAB, 0, 12, 15, 8),
    (RoomType.SEMINAR, 15, 12, 15, 8),
)


def build_layout(config: CampusGenerationConfig) -> tuple[
    list[Department], list[Building], list[FloorLayout], list[Room], NavigationGraph
]:
    departments, buildings, floors, rooms = [], [], [], []
    nodes, edges = {}, []

    def node(key, x, y, elevation, kind, building=None, floor=None):
        nodes[key] = NavigationNode(
            id=key, x=x, y=y, elevation=elevation, node_type=kind,
            building_id=building, floor_number=floor,
        )
        return key

    def connect(source, target):
        a, b = nodes[source], nodes[target]
        edges.append(NavigationEdge(
            source=source, target=target,
            distance_m=dist((a.x, a.y, a.elevation), (b.x, b.y, b.elevation)),
        ))

    capacities = {
        RoomType.LECTURE: config.lecture_capacity,
        RoomType.LAB: config.lab_capacity,
        RoomType.SEMINAR: config.seminar_capacity,
    }
    for index, ((code, name, block), (x, y)) in enumerate(zip(DEPARTMENTS, config.building_origin_xy, strict=True)):
        letter = chr(ord("a") + index)
        department = Department(id=f"dept-{code.lower()}", code=code, name=name)
        building = Building(
            id=f"building-{letter}", code=letter.upper(), name=block, department_id=department.id,
            origin=Point2D(x=x, y=y), width=config.building_width, depth=config.building_depth,
            floors=config.floors_per_building, floor_height=config.floor_height,
        )
        departments.append(department)
        buildings.append(building)
        entrance = node(f"entrance-{letter}", x, y + 10, 0, NodeType.ENTRANCE, building.id, 1)
        approach = node(f"approach-{letter}", x - 2, y + 10, 0, NodeType.OUTDOOR)
        plaza = node(f"plaza-{letter}", x - 2, y - 4, 0, NodeType.OUTDOOR)
        connect(entrance, approach)
        connect(approach, plaza)
        previous_stair = None
        for floor in range(1, building.floors + 1):
            z = (floor - 1) * building.floor_height
            floors.append(FloorLayout(
                building_id=building.id, floor_number=floor,
                corridor=Rect(x=0, y=8, width=building.width, depth=4),
            ))
            stair = node(f"stair-{letter}-{floor}", x + 2, y + 10, z, NodeType.STAIR, building.id, floor)
            connect(previous_stair or entrance, stair)
            previous_stair = stair
            corridor_nodes = [(x + 2, stair)]
            for position, (kind, rx, ry, width, depth) in enumerate(ROOM_LAYOUT, start=1):
                number = floor * 100 + position
                center_x = x + rx + width / 2
                door_y = y + (8 if ry == 0 else 12)
                door = node(
                    f"node-{letter}-{number}", center_x, door_y, z, NodeType.ROOM_DOOR, building.id, floor,
                )
                corridor = node(
                    f"corridor-{letter}-{number}", center_x, y + 10, z, NodeType.CORRIDOR, building.id, floor,
                )
                connect(door, corridor)
                corridor_nodes.append((center_x, corridor))
                rooms.append(Room(
                    id=f"room-{letter}-{number}", building_id=building.id,
                    room_code=f"{letter.upper()}-{number}", floor_number=floor, room_type=kind,
                    capacity=capacities[kind], rect=Rect(x=rx, y=ry, width=width, depth=depth),
                    door_node_id=door,
                ))
            ordered = sorted(corridor_nodes)
            for (_, left), (_, right) in zip(ordered, ordered[1:]):
                connect(left, right)

    # West-side approaches connect the two east-west walkways without crossing footprints.
    for left, right in (("a", "b"), ("a", "c"), ("c", "d")):
        connect(f"plaza-{left}", f"plaza-{right}")
    return departments, buildings, floors, rooms, NavigationGraph(nodes=tuple(nodes.values()), edges=edges)
