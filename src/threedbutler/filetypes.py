"""File type registry (FIL-02, LIB-18)."""

from enum import Enum
from pathlib import PurePath


class FileCategory(Enum):
    CAD = "CAD"
    PRINTABLE = "Printable"
    OTHER = "Other"


# Extension (lowercase, with dot) -> (category, format name, short label). Extensible.
# The order is the display order, e.g. in the file type filter (OVR-08).
FILE_TYPES: dict[str, tuple[FileCategory, str, str]] = {
    ".fcstd": (FileCategory.CAD, "FreeCAD document", "FCStd"),
    ".3mf": (FileCategory.PRINTABLE, "3D Manufacturing Format", "3MF"),
    ".stl": (FileCategory.PRINTABLE, "Stereolithography", "STL"),
    ".obj": (FileCategory.PRINTABLE, "Wavefront OBJ", "OBJ"),
    ".scad": (FileCategory.CAD, "OpenSCAD source", "SCAD"),
    ".f3d": (FileCategory.CAD, "Autodesk Fusion archive", "F3D"),
    ".f3z": (FileCategory.CAD, "Autodesk Fusion archive with references", "F3Z"),
    ".step": (FileCategory.CAD, "STEP CAD exchange", "STEP"),
    ".stp": (FileCategory.CAD, "STEP CAD exchange", "STEP"),  # Q-271: the same type as .step
    ".gcode": (FileCategory.PRINTABLE, "G-code", "G-code"),  # Q-273
    ".bgcode": (FileCategory.PRINTABLE, "Binary G-code", "G-code"),  # the same type as .gcode
}

# Extensions that share the type (key, filter entry, label) of another extension (Q-271).
_SAME_TYPE_AS = {".stp": "step", ".bgcode": "gcode"}

_OS_FILES = {"thumbs.db", "desktop.ini"}

# FIL-02 (Q-231): images that can be a thumbnail. They stay "other files" for everything else (they
# do not make a folder a model, OTH-05); the file list shows them in a group of their own (DET-04).
IMAGE_TYPES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}

ARCHIVE_TYPES = {".zip", ".7z", ".rar"}  # ZIP-09: with an entry of their own in the filter; also "other files" otherwise


def is_archive_type(name: str) -> bool:
    return PurePath(name).suffix.lower() in ARCHIVE_TYPES


def is_image(name: str) -> bool:
    return PurePath(name).suffix.lower() in IMAGE_TYPES


def image_media_type(name: str) -> str:
    return IMAGE_TYPES[PurePath(name).suffix.lower()]


def classify(name: str) -> FileCategory:
    entry = FILE_TYPES.get(PurePath(name).suffix.lower())
    return entry[0] if entry else FileCategory.OTHER


def format_name(name: str) -> str:
    entry = FILE_TYPES.get(PurePath(name).suffix.lower())
    return entry[1] if entry else PurePath(name).suffix.lstrip(".").upper() or "File"


def type_key(name: str) -> str | None:
    """Key of a supported file type ('fcstd', '3mf', 'stl', ...), or None for other files."""
    suffix = PurePath(name).suffix.lower()
    if suffix not in FILE_TYPES:
        return None
    return _SAME_TYPE_AS.get(suffix, suffix[1:])


def type_label(key: str) -> str:
    return FILE_TYPES["." + key][2]


def filter_types() -> list[tuple[str, str]]:
    """(key, label) of all types offered in the file type filter (OVR-08)."""
    return [(ext[1:], entry[2]) for ext, entry in FILE_TYPES.items() if ext not in _SAME_TYPE_AS]


def or_list(items: list[str]) -> str:
    """'A', 'A or B', 'A, B or C' (NFR-11)."""
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} or {items[-1]}"


def model_types_text() -> str:
    """The model file types for texts, e.g. 'FCStd, 3MF, STL or OBJ' (OVR-08, FIX-01)."""
    return or_list([label for _, label in filter_types()])


def is_model_file(name: str) -> bool:
    return classify(name) is not FileCategory.OTHER


def is_ignored(name: str) -> bool:
    """Hidden files and operating system metadata files (LIB-18)."""
    return name.startswith(".") or name.lower() in _OS_FILES
