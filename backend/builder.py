"""Campus builder routes and local reference-image handling."""

from io import BytesIO
import json
from threading import Lock
from uuid import uuid4

from fastapi import APIRouter, Body, Request, Response
from PIL import Image, ImageOps, UnidentifiedImageError

from backend.errors import ServiceError, missing
from intelligence.custom_campus import generate, preview
from intelligence.engine import CampusIntelligence
from shared.api_models import CampusLayoutResponse, CoordinateSystem
from shared.builder import BuilderConfig, BuilderDraft, ReferenceImage, SavedCampus

router = APIRouter(prefix="/api/builder", tags=["Campus Builder"])
MAX_IMAGE_BYTES = 5 * 1024 * 1024
generation_lock = Lock()


def repository(request):
    return request.app.state.service.repository


def encode_image(data):
    try:
        with Image.open(BytesIO(data), formats=("JPEG", "PNG", "WEBP")) as image:
            if image.width * image.height > 16_000_000 or getattr(image, "is_animated", False):
                raise ValueError("Image exceeds pixel limit or is animated.")
            image.load()
            image = ImageOps.exif_transpose(image).convert("RGB")
            image.thumbnail((1600, 1600))
            sample = image.copy()
            sample.thumbnail((48, 48))
            palette = sample.quantize(colors=8)
            index = max(palette.getcolors(), key=lambda item: item[0])[1]
            rgb = palette.getpalette()[index * 3:index * 3 + 3]
            output = BytesIO()
            image.save(output, "JPEG", quality=85)
            return output.getvalue(), "#{:02x}{:02x}{:02x}".format(*rgb)
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ServiceError(422, "INVALID_IMAGE", "Use a valid still JPEG, PNG or WebP under 16 megapixels.") from exc


@router.get("/campuses")
def campuses(request: Request) -> list[SavedCampus]:
    with repository(request).transaction() as db:
        return [SavedCampus(id=row["id"], name=row["name"], custom=row["custom"] == "custom")
                for row in db.execute("""SELECT id, json_extract(metadata_json, '$.name') AS name,
                                      json_extract(metadata_json, '$.dataset_kind') AS custom
                                      FROM campuses ORDER BY rowid""")]


@router.get("/campuses/{campus_id}")
def configuration(request: Request, campus_id: str) -> BuilderDraft:
    with repository(request).transaction() as db:
        row = db.execute("SELECT draft_id, config FROM builder_campuses WHERE campus_id = ?", (campus_id,)).fetchone()
        if row is None:
            raise missing("Campus configuration")
        return BuilderDraft(id=row["draft_id"], config=json.loads(row["config"]))


@router.get("/drafts")
def drafts(request: Request) -> list[BuilderDraft]:
    with repository(request).transaction() as db:
        return [BuilderDraft(id=row["id"], config=json.loads(row["config"]))
                for row in db.execute("SELECT * FROM builder_drafts ORDER BY rowid DESC LIMIT 30")]


@router.post("/drafts", status_code=201)
def save_draft(request: Request, config: dict = Body()) -> BuilderDraft:
    return write_draft(request, uuid4().hex, config, create=True)


@router.get("/drafts/{draft_id}")
def read_draft(request: Request, draft_id: str) -> BuilderDraft:
    with repository(request).transaction() as db:
        row = db.execute("SELECT config FROM builder_drafts WHERE id = ?", (draft_id,)).fetchone()
        if row is None:
            raise missing("Draft")
        return BuilderDraft(id=draft_id, config=json.loads(row["config"]))


def write_draft(request, draft_id, config, *, create):
    encoded = json.dumps(config)
    if len(encoded) > 128_000:
        raise ServiceError(413, "DRAFT_TOO_LARGE", "Draft exceeds 128 KB.")
    with repository(request).transaction(write=True) as db:
        if create:
            db.execute("INSERT INTO builder_drafts VALUES (?, ?)", (draft_id, encoded))
        elif not db.execute("UPDATE builder_drafts SET config = ? WHERE id = ?", (encoded, draft_id)).rowcount:
            raise missing("Draft")
    return BuilderDraft(id=draft_id, config=config)


@router.put("/drafts/{draft_id}")
def update_draft(request: Request, draft_id: str, config: dict = Body()) -> BuilderDraft:
    return write_draft(request, draft_id, config, create=False)


@router.post("/drafts/{draft_id}/images", status_code=201, openapi_extra={"requestBody": {"required": True, "content": {"application/octet-stream": {"schema": {"type": "string", "format": "binary"}}}}})
async def upload_image(request: Request, draft_id: str) -> ReferenceImage:
    # Read directly from the stream so untrusted uploads can be cut off at the limit.
    return await store_image(request, draft_id)


async def store_image(request, draft_id):
    from starlette.concurrency import run_in_threadpool
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > MAX_IMAGE_BYTES:
            raise ServiceError(413, "IMAGE_TOO_LARGE", "Reference images must be 5 MB or smaller.")
        data.extend(chunk)
    image, color = await run_in_threadpool(encode_image, data)
    with repository(request).transaction(write=True) as db:
        if db.execute("SELECT 1 FROM builder_drafts WHERE id = ?", (draft_id,)).fetchone() is None:
            raise missing("Draft")
        if db.execute("SELECT count(*) FROM builder_images WHERE draft_id = ?", (draft_id,)).fetchone()[0] >= 48:
            raise ServiceError(409, "IMAGE_LIMIT", "This draft has reached its 48-upload limit.")
        image_id = uuid4().hex
        db.execute("INSERT INTO builder_images VALUES (?, ?, ?)", (image_id, draft_id, image))
    return ReferenceImage(id=image_id, color=color)


@router.get("/drafts/{draft_id}/images/{image_id}", response_class=Response,
            responses={200: {"content": {"image/jpeg": {}}}})
def image(request: Request, draft_id: str, image_id: str):
    with repository(request).transaction() as db:
        row = db.execute("SELECT data FROM builder_images WHERE id = ? AND draft_id = ?",
                         (image_id, draft_id)).fetchone()
        if row is None:
            raise missing("Reference image")
        return Response(row["data"], media_type="image/jpeg", headers={"X-Content-Type-Options": "nosniff"})


@router.post("/preview")
def validate(config: BuilderConfig) -> CampusLayoutResponse:
    return CampusLayoutResponse(campus_id="preview", coordinate_system=CoordinateSystem(), **preview(config))


@router.post("/drafts/{draft_id}/generate", status_code=201)
def generate_campus(request: Request, draft_id: str, config: BuilderConfig) -> SavedCampus:
    repo = repository(request)
    if not generation_lock.acquire(blocking=False):
        raise ServiceError(409, "GENERATION_BUSY", "Another campus is being generated. Try again shortly.")
    try:
        with repo.transaction() as db:
            if db.execute("SELECT 1 FROM builder_drafts WHERE id = ?", (draft_id,)).fetchone() is None:
                raise missing("Draft")
            images = {r["id"] for r in db.execute("SELECT id FROM builder_images WHERE draft_id = ?", (draft_id,))}
        if config.photo_ids() - images:
            raise ServiceError(422, "INVALID_REFERENCE", "Reference photos must belong to this draft.")
        engine = CampusIntelligence()
        if not engine.optimization_available:
            raise ServiceError(503, "OPTIMIZATION_UNAVAILABLE", "Install the optimization extra to generate a timetable.")
        try:
            dataset, current = engine.baseline(generate(config))
            if not engine.verify(dataset, current).passed:
                raise ValueError("The timetable failed independent verification.")
        except ValueError as exc:
            raise ServiceError(422, "BASELINE_INFEASIBLE", str(exc)) from exc
        repo.save_campus(dataset, current, builder=(draft_id, config.model_dump_json()))
        return SavedCampus(id=dataset.campus.id, name=dataset.campus.name, custom=True)
    finally:
        generation_lock.release()

