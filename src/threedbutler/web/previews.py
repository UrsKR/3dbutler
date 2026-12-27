"""The thumbnails and pictures of models and groups (specs/areas/previews.md)."""

from pathlib import Path
from urllib.parse import quote

from ..filetypes import image_media_type, is_image
from ..preview import (
    group_picture_source,
    group_thumbnail_source,
    picture_source,
    preview_format,
    stored_picture,
    thumbnail_source,
    too_large,
)
from .context import Web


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
