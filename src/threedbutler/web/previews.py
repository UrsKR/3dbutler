"""The thumbnails and pictures of models and groups (specs/areas/previews.md)."""

from pathlib import Path
from urllib.parse import quote

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, Response
from starlette.concurrency import run_in_threadpool

from ..filetypes import image_media_type, is_image
from ..gcode import print_details
from ..preview import (
    InvalidThumbnail,
    can_be_thumbnail,
    group_picture_source,
    group_thumbnail_source,
    picture_source,
    preview_format,
    stored_picture,
    thumbnail_source,
    too_large,
)
from .context import Web, WebDep

router = APIRouter()


def thumbnail_format(name: str) -> str | None:
    """What the overview's script draws: 'stl', '3mf', 'obj', or 'image' (SPEC-046 IMG-04)."""
    return "image" if is_image(name) else preview_format(name)


def file_media_type(name: str) -> str:
    return image_media_type(name) if is_image(name) else "application/octet-stream"


def thumbnail_file(entry):
    """PRV-05, PRV-14, GRP-14: (3D file or image, file with a stored picture, is it chosen?) for the thumbnail of a
    model or group; at most one of the two files is given."""
    files = entry.all_files if entry.is_group else entry.files
    name = entry.record.preview_file
    if name and name.lower().endswith(".gcode"):  # GCO-10, GCO-11
        found = next((f for f in files if f.name == name), None)
        if found and stored_picture(entry.directory / name):
            return None, found, True
    source = group_thumbnail_source(entry) if entry.is_group else thumbnail_source(entry.record, files)
    if source and source.name == name:
        return source, None, True
    if source is None or too_large(source):
        picture = group_picture_source(entry) if entry.is_group else picture_source(entry.directory, files)
        if picture:
            return None, picture, False
    return source, None, False


def with_stored_gcode_picture(directory: Path, files) -> set[str]:
    """GCO-08, GCO-11: these G-code files can be shown in the view and chosen as thumbnail."""
    return {f.name for f in files if f.name.lower().endswith(".gcode") and stored_picture(directory / f.name)}


def thumbnail(web: Web, entry) -> dict:
    """PRV-04, PRV-05, D-3, D-8: the cached thumbnail, or what the overview has to render."""
    source, picture, _ = thumbnail_file(entry)
    if picture:
        return {"url": picture_url(web, entry, picture)}
    if source is None or too_large(source):
        return {}
    key = web.thumbnails.key(entry.record.id, source)
    if web.thumbnails.get(entry.record.id, key):
        return {"url": f"/thumbnails/{entry.record.id}/{key}.png"}
    kind = "groups" if entry.is_group else "models"
    return {"source": f"/{kind}/{entry.record.id}/files/{quote(source.name)}",
            "format": thumbnail_format(source.name), "key": key}


def picture_url(web: Web, model, entry) -> str:
    """FCP-01, FCP-02, FUS-04: versioned by the file's name, size and time, so a changed file shows its new
    picture. Those of groups are asked for each time instead (GCO-11)."""
    if model.is_group:
        return f"/groups/{model.record.id}/picture/{quote(entry.name)}"
    return f"/models/{model.record.id}/picture/{quote(entry.name)}?v={web.thumbnails.key(model.record.id, entry)}"


@router.get("/groups/{group_id}/files/{name:path}")
def group_file(request: Request, web: WebDep, group_id: str, name: str):
    """An STL, 3MF or OBJ file or an image (SPEC-046) of the group or of a member, for the view and the
    thumbnail."""
    group, response = web.group_or_page(request, group_id)
    if response:
        return response
    if not can_be_thumbnail(name) or name not in {f.name for f in group.all_files}:
        return web.render(request, "not_found.html", status_code=404)
    return FileResponse(group.directory / name, media_type=file_media_type(name),
                        headers={"Cache-Control": "no-cache"})


@router.get("/groups/{group_id}/picture/{name:path}")
def group_picture(request: Request, web: WebDep, group_id: str, name: str):
    """GCO-11, GRP-14: the picture stored in a G-code or CAD file of the group or of a member."""
    group, response = web.group_or_page(request, group_id)
    if response:
        return response
    data = None
    if name in {f.name for f in group.all_files}:
        data = stored_picture(group.directory / name)
    if data is None:
        return PlainTextResponse("No such picture.", status_code=404)
    return Response(data, media_type="image/png", headers={"Cache-Control": "no-cache"})


def print_blocks(directory: Path, files) -> dict:
    """GCO-02, GCO-07: file name -> (anchor, details) for each G-code file with details, in the given order."""
    found = ((f.name, print_details(directory / f.name)) for f in files)
    return {name: (f"print-details-{i}", details)
            for i, (name, details) in enumerate(((n, d) for n, d in found if d), start=1)}


@router.get("/models/{model_id}/files/{name:path}")
def model_file(request: Request, web: WebDep, model_id: str, name: str):
    """The content of an STL, 3MF or OBJ file or an image (SPEC-046) of the model, for the view and the
    thumbnail."""
    library, response = web.library_or_page(request)
    if response:
        return response
    model = library.get(model_id)
    if model is None or not can_be_thumbnail(name) or name not in {f.name for f in model.files}:
        return web.render(request, "not_found.html", status_code=404)
    return FileResponse(model.directory / name, media_type=file_media_type(name),
                        headers={"Cache-Control": "no-cache"})


@router.get("/models/{model_id}/picture/{name:path}")
def stored_picture_image(request: Request, web: WebDep, model_id: str, name: str):
    """SPEC-012 FCP-02, FCP-03, SPEC-023 FUS-04: the picture stored in a CAD file of the model, read on
    demand."""
    library, response = web.library_or_page(request)
    if response:
        return response
    model = library.get(model_id)
    if model is None or name not in {f.name for f in model.files}:
        return PlainTextResponse("No such picture.", status_code=404)
    data = stored_picture(model.directory / name)
    if data is None:
        return PlainTextResponse("No such picture.", status_code=404)
    return Response(data, media_type="image/png", headers={"Cache-Control": "max-age=31536000, immutable"})


@router.get("/thumbnails/{model_id}/{key}.png")
def thumbnail_image(web: WebDep, model_id: str, key: str):
    path = web.thumbnails.get(model_id, key)
    if path is None:
        return PlainTextResponse("No such thumbnail.", status_code=404)
    return FileResponse(path, media_type="image/png",
                        headers={"Cache-Control": "max-age=31536000, immutable"})  # the key is in the address


@router.post("/thumbnails/{model_id}/{key}")
async def thumbnail_upload(request: Request, web: WebDep, model_id: str, key: str):
    library, response = web.library_or_page(request)
    if response:
        return response
    model = library.get(model_id) or library.get_group(model_id)  # SPEC-014 GRP-14
    if model is None:
        return PlainTextResponse("Unknown model.", status_code=404)
    source, _, _ = thumbnail_file(model)
    if source is None or web.thumbnails.key(model_id, source) != key:  # AC-5: made from an older file
        return PlainTextResponse("The thumbnail source has changed.", status_code=409)
    try:
        await run_in_threadpool(web.thumbnails.store, model_id, key, await request.body())
    except InvalidThumbnail as exc:
        return PlainTextResponse(str(exc), status_code=400)
    return JSONResponse({"url": f"/thumbnails/{model_id}/{key}.png"})
