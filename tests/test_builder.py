from io import BytesIO
from time import monotonic

from PIL import Image
import pytest

from backend.builder import encode_image
from backend.errors import ServiceError
from backend.main import create_default_app
from intelligence.custom_campus import crosses, generate
from intelligence.engine import CampusIntelligence
from shared.builder import BuilderConfig
from test_backend import config, poll, request_session


def settings():
    buildings = []
    for code, x in [("IN", 0), ("TE", 40)]:
        rooms = [dict(code=f"{code}-{i}", name=f"{code} Classroom {i}", kind=kind,
                      capacity=capacity, floor=floor, side=side, x=offset, width=8, depth=6)
                 for i, (kind, capacity, floor, side, offset) in enumerate([
                     ("lecture", 80, 1, "north", 2), ("lecture", 65, 1, "north", 12),
                     ("lab", 80, 2, "south", 2), ("seminar", 80, 2, "north", 2),
                 ], start=1)]
        buildings.append(dict(code=code, name=f"{code} Block", department="ENG", x=x, y=0,
                              width=30, depth=20, floors=2, floor_height=3.5, rooms=rooms))
    return dict(name="SYNORA Smart Campus", institution="SYNORA", description="Test campus",
                departments=[dict(code="ENG", name="Engineering", faculty=2)], buildings=buildings,
                cohorts=[dict(code="ENG-Y1", department="ENG", home="IN", year=1, size=63)],
                requirements=[dict(code=kind, subject=kind.title(), cohort="ENG-Y1", kind=kind,
                                   duration=duration, count=count, qualified_staff=[1, 2])
                              for kind, duration, count in [("lecture", 1, 8), ("lab", 2, 2), ("seminar", 1, 1)]])


@pytest.mark.parametrize("issue", ["dimensions", "buildings", "rooms", "identifier", "capacity", "floor"])
def test_invalid_configuration(issue):
    data = settings()
    buildings = data["buildings"]
    room = buildings[0]["rooms"][1]
    if issue == "dimensions":
        buildings[0]["depth"] = -1
    elif issue == "buildings":
        buildings[1]["x"] = 10
    elif issue == "rooms":
        room["x"] = 3
    elif issue == "identifier":
        room["code"] = buildings[0]["rooms"][0]["code"].lower()
    elif issue == "capacity":
        room["capacity"] = 0
    else:
        room["floor"] = 4
    with pytest.raises(ValueError):
        BuilderConfig.model_validate(data)


def test_generated_baseline_and_paths():
    pytest.importorskip("ortools")
    data = settings()
    data["buildings"][0]["floor_corridors"] = {2: 3.5}
    config = BuilderConfig.model_validate(data)
    engine = CampusIntelligence()
    campus, world = engine.baseline(generate(config))
    assert engine.verify(campus, world).passed
    assert [floor.corridor.depth for floor in campus.floors if floor.building_id == "building-in"] == [4, 3.5]
    assert world.metrics.scheduled_sessions == 11 and world.metrics.resources.occupied_room_periods == 13
    nodes = {node.id: node for node in campus.navigation_graph.nodes}
    adjacent = {key: set() for key in nodes}
    for edge in campus.navigation_graph.edges:
        a, b = nodes[edge.source], nodes[edge.target]
        adjacent[a.id].add(b.id)
        adjacent[b.id].add(a.id)
        if a.node_type == b.node_type == "outdoor":
            assert not any(crosses((a.x, a.y), (b.x, b.y), footprint) for footprint in config.buildings)
    seen, queue = set(), [next(iter(nodes))]
    while queue:
        node = queue.pop()
        if node not in seen:
            seen.add(node)
            queue.extend(adjacent[node] - seen)
    assert seen == nodes.keys()
    parsed = engine.parse(campus, "Close room IN Classroom 1 on Monday.")
    assert parsed.events[0].target_id == "room-in-1"


def test_infeasible_enrollment():
    data = settings()
    data["cohorts"][0]["size"] = 90
    with pytest.raises(ValueError, match="room for 90 students"):
        generate(BuilderConfig.model_validate(data))


def image_bytes(kind):
    stream = BytesIO()
    Image.new("RGB", (24, 16), "#345678").save(stream, kind)
    return stream.getvalue()


@pytest.mark.parametrize("kind", ["JPEG", "PNG", "WEBP"])
def test_images(kind):
    data, color = encode_image(image_bytes(kind))
    assert data.startswith(b"\xff\xd8") and color.startswith("#")
    with pytest.raises(ServiceError):
        encode_image(b"not an image")


def test_api_persistence_isolation_and_optimization(config):
    pytest.importorskip("ortools")
    saved = {}

    async def create(client):
        data = settings()
        demo = (await client.post("/api/campus/generate", json={})).json()
        demo_url = f'/api/campus/{demo["campus_id"]}/current'
        baseline = (await client.get(demo_url)).json()
        draft = (await client.post("/api/builder/drafts", json=data)).json()["id"]
        another = (await client.post("/api/builder/drafts", json=data)).json()["id"]
        url = f"/api/builder/drafts/{draft}"
        assert (await client.post(url + "/images", content=b"<svg />")).status_code == 422
        assert (await client.post(url + "/images", content=b"x" * (5 * 1024 * 1024 + 1))).status_code == 413
        uploaded = await client.post(url + "/images", content=image_bytes("PNG"))
        assert uploaded.status_code == 201, uploaded.text
        image = uploaded.json()["id"]
        assert (await client.get(f"/api/builder/drafts/{another}/images/{image}")).status_code == 404
        data["photos"] = [image]
        assert (await client.put(url, json=data)).status_code == 200
        assert (await client.post(f"/api/builder/drafts/{another}/generate", json=data)).status_code == 422
        preview_response = await client.post("/api/builder/preview", json=data)
        assert preview_response.status_code == 200
        preview_departments = preview_response.json()["departments"]
        assert {d["code"]: d["name"] for d in preview_departments} == {
            d["code"]: d["name"] for d in data["departments"]
        }
        response = await client.post(url + "/generate", json=data)
        assert response.status_code == 201, response.text
        campus_id = response.json()["id"]
        layout = (await client.get(f"/api/campus/{campus_id}/layout")).json()
        assert layout["departments"] == preview_departments
        assert {b["department_id"] for b in layout["buildings"]} == {d["id"] for d in preview_departments}
        current_url = f"/api/campus/{campus_id}/current"
        current = (await client.get(current_url)).json()
        row = current["assignments"][0]
        day, period = row["slot_id"].split("-")
        parsed = (await client.post("/api/scenarios/parse", json={
            "campus_id": campus_id, "statement": f"Close room {row['room_id']} on {day} during period {period}.",
        })).json()
        confirm = (await client.post("/api/scenarios", json={
            "campus_id": campus_id, "events": parsed["events"], "name": "Custom closure",
        })).json()
        scenario = confirm["scenario_id"]
        problem = (await client.post(f"/api/scenarios/{scenario}/simulate", json={})).json()
        assert problem["metrics"]["affected_sessions"] == 1
        for strategy in ["minimize_disruption", "minimize_walking", "balance_utilization"]:
            job = await client.post("/api/jobs/optimize", json={
                "scenario_id": scenario, "problem_world_id": problem["id"], "strategy": strategy, "time_limit_seconds": 3,
            })
            result = await poll(client, job, timeout=8)
            assert result["status"] == "completed", result
            solution = (await client.get(f'/api/solutions/{result["solution_id"]}')).json()
            assert solution["verification"]["passed"] and solution["recovery_status"] == "complete"
            world = solution["optimized_world"]
            assert world["resource_effects"] == problem["resource_effects"]
            assert world["metrics"]["resources"]["student_periods"] == 819
            assert (await client.get(f'/api/worlds/{world["id"]}/movement')).status_code == 200
        assert (await client.get(current_url)).json() == current
        saved.update(campus=campus_id, data=data, url=url, image=image, demo_url=demo_url, baseline=baseline)

    async def restored(client):
        assert len((await client.get("/api/builder/campuses")).json()) == 2
        assert (await client.get(saved["url"])).json()["config"] == saved["data"]
        assert (await client.get(saved["url"] + "/images/" + saved["image"])).headers["content-type"] == "image/jpeg"
        assert (await client.get("/api/builder/campuses/" + saved["campus"])).json()["config"]["name"] == saved["data"]["name"]
        assert (await client.get(saved["demo_url"])).json() == saved["baseline"]

    request_session(create_default_app(config), create)
    request_session(create_default_app(config), restored)


@pytest.mark.parametrize(("field", "value", "message"), [
    ("home", "IN-REMOVED", "unknown home building IN-REMOVED"),
    ("department", "UNKNOWN", "unknown department UNKNOWN"),
])
def test_builder_rejects_dangling_cohort_references(field, value, message):
    data = settings()
    data["cohorts"][0][field] = value
    with pytest.raises(ValueError, match=message):
        BuilderConfig.model_validate(data)
