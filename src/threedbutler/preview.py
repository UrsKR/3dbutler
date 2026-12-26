"""Preview and thumbnails (SPEC-009 PRV-03 to PRV-05, PRV-07, PRV-13; SPEC-006 DET-03; SPEC-012 FCP-01 to FCP-03;
decisions D-1 to D-3, D-6, D-7 of SPEC-009).

The browser renders the 3D view and the thumbnails (SPEC-009 technical approach); this module decides
which file is shown and keeps the thumbnail cache outside the library (LIB-09).
"""

import hashlib
import json
import os
import re
import uuid
import zipfile
from pathlib import Path, PurePath

from .filetypes import is_image, or_list, type_label
from .gcode import gcode_picture
from .library import FileEntry
from .sidecar import ModelRecord
from .subfolders import in_sub_folder

PREVIEW_LIMIT = 300 * 1024 * 1024  # PRV-07, Q-107: larger files are previewed only on demand
MAX_THUMBNAIL = 2 * 1024 * 1024  # D-2
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_KEY = re.compile(r"[0-9a-f]{32}")
_FORMATS = {".stl": "stl", ".3mf": "3mf", ".obj": "obj"}  # SPEC-020 OBJ-02
# PRV-05, GRP-14, OBJ-05 (Q-195): the automatic thumbnail order
THUMBNAIL_ORDER = ("3mf", "stl", "obj")
FREECAD_PICTURE = "thumbnails/Thumbnail.png"  # SPEC-012: where FreeCAD stores its preview picture
FUSION_PICTURE = "/Previews/small.png"  # SPEC-023 FUS-04: the end of the entry name in F3D files


class InvalidThumbnail(ValueError):
    """Not a PNG, too large, or an unusable key (D-2)."""


def preview_format(name: str) -> str | None:
    """'stl', '3mf' or 'obj' for previewable files (PRV-01, PRV-02, OBJ-02), otherwise None."""
    return _FORMATS.get(PurePath(name).suffix.lower())


def is_previewable(name: str) -> bool:
    return preview_format(name) is not None


def can_be_thumbnail(name: str) -> bool:
    """A 3D file of PRV-05 or an image (SPEC-046 IMG-02)."""
    return is_previewable(name) or is_image(name)


def too_large(entry: FileEntry) -> bool:
    return entry.size > PREVIEW_LIMIT


def preview_types_text() -> str:
    """'STL, 3MF or OBJ': the previewable types for texts."""
    return or_list([type_label(key) for key in ("stl", "3mf", "obj")])


def automatic_order_text() -> str:
    """'first 3MF, otherwise first STL, ..., otherwise a picture stored in a G-code or CAD file' (PRV-05, PRV-15)."""
    return ", otherwise ".join([*(f"first {type_label(key)}" for key in THUMBNAIL_ORDER), "first image",
                                "a picture stored in a G-code or CAD file"])


def thumbnail_source(record: ModelRecord, files: list[FileEntry]) -> FileEntry | None:
    """PRV-05: the chosen file, otherwise the automatic one."""
    return _chosen_file(record, files) or _automatic_file(_model_tiers(files))


def group_thumbnail_source(group) -> FileEntry | None:
    """GRP-14: the same for a group; the chosen file may be a member's. Names are paths in the group folder."""
    return _chosen_file(group.record, group.all_files) or _automatic_file(_group_tiers(group))


def _chosen_file(record, files: list[FileEntry]) -> FileEntry | None:
    """PRV-14: only if it is still there."""
    return next((f for f in files if f.name == record.preview_file and can_be_thumbnail(f.name)), None)


def _model_tiers(files: list[FileEntry]) -> list[list[FileEntry]]:
    """PRV-05: files directly in the folder come before all others."""
    return [[f for f in files if not in_sub_folder(f.name)], files]


def _group_tiers(group) -> list[list[FileEntry]]:
    """GRP-14: the group's own files, then those directly in the members' folders, then all of the members."""
    return [group.files, [f for f in group.member_files if f.name.count("/") == 1], group.member_files]


def _automatic_file(tiers: list[list[FileEntry]]) -> FileEntry | None:
    """PRV-05: the first 3D file, passing over the large ones, then the first image; a large 3D file only if there is
    nothing else."""
    small = [[f for f in files if not too_large(f)] for files in tiers]
    found = (*map(_first_printable, small), *map(_first_image, tiers), *map(_first_printable, tiers))
    return next((f for f in found if f), None)


def _by_name(entry: FileEntry) -> tuple[str, str]:
    return entry.name.casefold(), entry.name


def _first_image(files: list[FileEntry]) -> FileEntry | None:
    """The first image in alphabetical order (case ignored)."""
    return min((f for f in files if is_image(f.name)), key=_by_name, default=None)


def _first_printable(files: list[FileEntry]) -> FileEntry | None:
    for wanted in THUMBNAIL_ORDER:
        found = min((f for f in files if preview_format(f.name) == wanted), key=_by_name, default=None)
        if found:
            return found
    return None


def file_in_view(files: list[FileEntry], requested: str | None, default: FileEntry | None,
                 pictures=()) -> FileEntry | None:
    """DET-03, IMG-05, GCO-08: the requested file if it can be shown (3D file, image, or one of the names in
    `pictures`), otherwise the default."""
    return next((f for f in files if f.name == requested and (can_be_thumbnail(f.name) or f.name in pictures)), default)


def _zip_picture(path: Path, choose) -> bytes | None:
    """FCP-03, FUS-04: the PNG entry choose() picks from the archive's names, or None (no picture, not a PNG,
    too large, unreadable)."""
    try:
        with zipfile.ZipFile(path) as archive:
            name = choose(archive.namelist())
            if name is None:
                return None
            info = archive.getinfo(name)
            if info.file_size > MAX_THUMBNAIL:
                return None
            data = archive.read(info)
    except (OSError, KeyError, zipfile.BadZipFile, RuntimeError, ValueError, EOFError):
        return None
    return data if data.startswith(PNG_SIGNATURE) else None


def freecad_picture(path: Path) -> bytes | None:
    """FCP-03: the PNG FreeCAD stored in the file."""
    return _zip_picture(path, lambda names: FREECAD_PICTURE if FREECAD_PICTURE in names else None)


def fusion_picture(path: Path) -> bytes | None:
    """FUS-04: the PNG Fusion stored in an F3D file: the first entry ending in /Previews/small.png."""
    return _zip_picture(path, lambda names: next((n for n in names if n.endswith(FUSION_PICTURE)), None))


# Extension -> (reader, program named in the note of the details page), in the automatic order: the picture a
# slicer embedded in G-code first (SPEC-025 GCO-03, Q-275), then FCStd, then F3D (FUS-04). F3Z has no picture
# until a file can be checked (FUS-05).
PICTURE_TYPES = {".gcode": (gcode_picture, "the slicer"), ".fcstd": (freecad_picture, "FreeCAD"),
                 ".f3d": (fusion_picture, "Fusion")}


def stored_picture(path: Path) -> bytes | None:
    """The picture a CAD program or a slicer stored in the file (FCP-03, FUS-04, GCO-03), or None."""
    entry = PICTURE_TYPES.get(path.suffix.lower())
    return entry[0](path) if entry else None


def picture_program(name: str) -> str:
    """'FreeCAD', 'Fusion' or 'the slicer', for "Picture saved by ..." (FCP-02, FUS-04, GCO-03)."""
    return PICTURE_TYPES[PurePath(name).suffix.lower()][1]


def picture_source(directory: Path, files: list[FileEntry]) -> FileEntry | None:
    """PRV-05: the stored picture that is the thumbnail of a model without images and 3D files (large ones do not
    count): from a G-code file, otherwise FCStd, otherwise F3D."""
    return _picture_file(directory, _model_tiers(files))


def group_picture_source(group) -> FileEntry | None:
    """GRP-14: the same for a group."""
    return _picture_file(group.directory, _group_tiers(group))


def _picture_file(directory: Path, tiers: list[list[FileEntry]]) -> FileEntry | None:
    if any(is_image(f.name) or is_previewable(f.name) and not too_large(f) for files in tiers for f in files):
        return None
    for files in tiers:
        for suffix in PICTURE_TYPES:
            candidates = sorted((f for f in files if PurePath(f.name).suffix.lower() == suffix), key=_by_name)
            found = next((f for f in candidates if stored_picture(directory / f.name) is not None), None)
            if found:
                return found
    return None


class ThumbnailCache:
    """PNG files outside the library (LIB-09, D-1); one per model, named after the model and the source file."""

    def __init__(self, directory: Path):
        self.directory = directory / "thumbnails"

    @staticmethod
    def key(model_id: str, entry: FileEntry) -> str:
        """Changes with the source's name, size and modification time (PRV-04)."""
        content = json.dumps([model_id, entry.name, entry.size, entry.modified.timestamp()])
        return hashlib.sha256(content.encode("utf-8")).hexdigest()[:32]

    @staticmethod
    def _prefix(model_id: str) -> str:
        return hashlib.sha256(model_id.encode("utf-8")).hexdigest()[:16]

    def _path(self, model_id: str, key: str) -> Path:
        if not _KEY.fullmatch(key):
            raise InvalidThumbnail("Unusable thumbnail key.")
        return self.directory / f"{self._prefix(model_id)}-{key}.png"

    def get(self, model_id: str, key: str) -> Path | None:
        try:
            path = self._path(model_id, key)
        except InvalidThumbnail:
            return None
        return path if path.is_file() else None

    def prune(self, model_ids) -> int:
        """PRV-13: delete thumbnails of other models and leftovers of interrupted writes; returns the count."""
        if not self.directory.is_dir():
            return 0
        keep = {self._prefix(model_id) for model_id in model_ids}
        removed = 0
        for path in self.directory.iterdir():
            stale = path.name.endswith(".tmp") or (path.suffix == ".png" and path.name.split("-")[0] not in keep)
            if stale and path.is_file():
                path.unlink(missing_ok=True)
                removed += 1
        return removed

    def store(self, model_id: str, key: str, data: bytes) -> Path:
        """Write the thumbnail atomically and delete older ones of the same model (D-1)."""
        path = self._path(model_id, key)
        if not data.startswith(PNG_SIGNATURE) or len(data) > MAX_THUMBNAIL:
            raise InvalidThumbnail("A thumbnail must be a PNG image of at most 2 MB.")
        self.directory.mkdir(parents=True, exist_ok=True)
        temporary = self.directory / f".{uuid.uuid4().hex}.tmp"
        temporary.write_bytes(data)
        os.replace(temporary, path)
        for old in self.directory.glob(f"{self._prefix(model_id)}-*.png"):
            if old != path:
                old.unlink(missing_ok=True)
        return path
