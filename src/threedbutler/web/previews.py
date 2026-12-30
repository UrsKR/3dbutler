"""The thumbnails and pictures of models and groups (specs/areas/previews.md)."""

from pathlib import Path
from urllib.parse import quote

from fastapi import APIRouter, Request
from fastapi.responses import (
    FileResponse,
    JSONResponse,
    PlainTextResponse,
    Response,
    StreamingResponse,
)
from starlette.concurrency import run_in_threadpool

from ..archives import DamagedFile, archive_around, content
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
from .context import EntryDep, GroupDep, LibraryDep, Web, WebDep

router = APIRouter()
KEEP = "max-age=31536000, immutable"  # for addresses that change with their content


def thumbnail_format(name: str) -> str | None:
    """What the overview's script draws: 'stl', '3mf', 'obj', or 'image' (IMG-04)."""
    return "image" if is_image(name) else preview_format(name)


def file_media_type(name: str) -> str:
    return image_media_type(name) if is_image(name) else "application/octet-stream"


def thumbnail_file(entry):
    """PRV-05, PRV-14, GRP-14: (3D file or image, file with a stored picture, is it chosen?) for the thumbnail of a
    model or group; at most one of the two files is given."""
    files = entry.all_files
    name = entry.record.preview_file
    if name and name.lower().endswith(".gcode"):  # DET-09, PRV-14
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
    """PRV-11, DET-09: these G-code files can be shown in the view and chosen as thumbnail."""
    return {f.name for f in files if f.name.lower().endswith(".gcode") and stored_picture(directory / f.name)}


def thumbnail(web: Web, entry) -> dict:
    """PRV-03 to PRV-05: the cached thumbnail, or what the overview has to render."""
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
    """FCP-03: versioned by the file's name, size and time, so a changed file shows its new
    picture. Those of groups are asked for each time instead."""
    if model.is_group:
        return f"/groups/{model.record.id}/picture/{quote(entry.name)}"
    return f"/models/{model.record.id}/picture/{quote(entry.name)}?v={web.thumbnails.key(model.record.id, entry)}"


def print_blocks(directory: Path, files) -> dict:
    """GCO-02, GCO-07: file name -> (anchor, details) for each G-code file with details, in the given order."""
    found = ((f.name, print_details(directory / f.name)) for f in files)
    return {name: (f"print-details-{i}", details)
            for i, (name, details) in enumerate(((n, d) for n, d in found if d), start=1)}


@router.get("/models/{entry_id}/files/{name:path}")
@router.get("/groups/{entry_id}/files/{name:path}")
def shown_file(request: Request, web: WebDep, entry: EntryDep, name: str):
    """An STL, 3MF or OBJ file or an image (IMG-05) of the model, or of the group or a member, for the view and
    the thumbnail; for the view also one in a ZIP archive (ZIP-02)."""
    if archive := archive_around(name, entry.all_files):
        try:
            found = content(entry.directory / archive.name, name.removeprefix(archive.name + "/"))
        except (DamagedFile, OSError):
            return PlainTextResponse("The file is damaged.", status_code=422)  # ZIP-05; viewer.js says it
        if found:
            size, chunks = found
            return StreamingResponse(chunks, media_type=file_media_type(name),
                                     headers={"Cache-Control": "no-cache", "Content-Length": str(size)})
    if not can_be_thumbnail(name) or name not in {f.name for f in entry.all_files}:
        return web.render(request, "not_found.html", status_code=404)
    return FileResponse(entry.directory / name, media_type=file_media_type(name),
                        headers={"Cache-Control": "no-cache"})


def _picture(entry, name: str, keep: str) -> Response:
    """The picture stored in a G-code or CAD file, read on demand; keep: how long the browser may keep it."""
    data = stored_picture(entry.directory / name) if entry and name in {f.name for f in entry.all_files} else None
    if data is None:
        return PlainTextResponse("No such picture.", status_code=404)
    return Response(data, media_type="image/png", headers={"Cache-Control": keep})


@router.get("/models/{model_id}/picture/{name:path}")
def model_picture(library: LibraryDep, model_id: str, name: str):
    """FCP-02, FCP-03; the address names the version (picture_url)."""
    return _picture(library.get(model_id), name, KEEP)


@router.get("/groups/{group_id}/picture/{name:path}")
def group_picture(group: GroupDep, name: str):
    """DET-09, GRP-14: of a file of the group or of a member."""
    return _picture(group, name, "no-cache")


@router.get("/thumbnails/{model_id}/{key}.png")
def thumbnail_image(web: WebDep, model_id: str, key: str):
    path = web.thumbnails.get(model_id, key)
    if path is None:
        return PlainTextResponse("No such thumbnail.", status_code=404)
    return FileResponse(path, media_type="image/png",
                        headers={"Cache-Control": KEEP})


@router.post("/thumbnails/{model_id}/{key}")
async def thumbnail_upload(request: Request, web: WebDep, library: LibraryDep, model_id: str, key: str):
    model = library.get(model_id) or library.get_group(model_id)  # GRP-14
    if model is None:
        return PlainTextResponse("Unknown model.", status_code=404)
    source, _, _ = thumbnail_file(model)
    if source is None or web.thumbnails.key(model_id, source) != key:  # PRV-13: made from an older file
        return PlainTextResponse("The thumbnail source has changed.", status_code=409)
    try:
        await run_in_threadpool(web.thumbnails.store, model_id, key, await request.body())
    except InvalidThumbnail as exc:
        return PlainTextResponse(str(exc), status_code=400)
    return JSONResponse({"url": f"/thumbnails/{model_id}/{key}.png"})
