"""File type registry (FIL-02, FIL-08, LIB-18)."""

from enum import Enum
from pathlib import PurePath


class FileCategory(Enum):
    CAD = "CAD"
    PRINTABLE = "Printable"
    OTHER = "Other"


# Extension (lowercase, with dot) -> (category, format name, short label). Extensible (FIL-08).
# The order is the display order, e.g. in the file type filter (OVR-08).
FILE_TYPES: dict[str, tuple[FileCategory, str, str]] = {
    ".fcstd": (FileCategory.CAD, "FreeCAD document", "FCStd"),
    ".3mf": (FileCategory.PRINTABLE, "3D Manufacturing Format", "3MF"),
    ".stl": (FileCategory.PRINTABLE, "Stereolithography", "STL"),
}

_OS_FILES = {"thumbs.db", "desktop.ini"}


def classify(name: str) -> FileCategory:
    entry = FILE_TYPES.get(PurePath(name).suffix.lower())
    return entry[0] if entry else FileCategory.OTHER


def format_name(name: str) -> str:
    entry = FILE_TYPES.get(PurePath(name).suffix.lower())
    return entry[1] if entry else PurePath(name).suffix.lstrip(".").upper() or "File"


def type_key(name: str) -> str | None:
    """Key of a supported file type ('fcstd', '3mf', 'stl'), or None for other files."""
    suffix = PurePath(name).suffix.lower()
    return suffix[1:] if suffix in FILE_TYPES else None


def type_label(key: str) -> str:
    return FILE_TYPES["." + key][2]


def filter_types() -> list[tuple[str, str]]:
    """(key, label) of all types offered in the file type filter (OVR-08)."""
    return [(ext[1:], entry[2]) for ext, entry in FILE_TYPES.items()]


def is_model_file(name: str) -> bool:
    return classify(name) is not FileCategory.OTHER


def is_ignored(name: str) -> bool:
    """Hidden files and operating system metadata files (LIB-18)."""
    return name.startswith(".") or name.lower() in _OS_FILES
