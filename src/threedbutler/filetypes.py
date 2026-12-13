"""File type registry (FIL-02, FIL-08, LIB-18)."""

from enum import Enum
from pathlib import PurePath


class FileCategory(Enum):
    CAD = "CAD"
    PRINTABLE = "Printable"
    OTHER = "Other"


# Extension (lowercase, with dot) -> (category, format name). Extensible (FIL-08).
FILE_TYPES: dict[str, tuple[FileCategory, str]] = {
    ".fcstd": (FileCategory.CAD, "FreeCAD document"),
    ".3mf": (FileCategory.PRINTABLE, "3D Manufacturing Format"),
    ".stl": (FileCategory.PRINTABLE, "Stereolithography"),
}

_OS_FILES = {"thumbs.db", "desktop.ini"}


def classify(name: str) -> FileCategory:
    entry = FILE_TYPES.get(PurePath(name).suffix.lower())
    return entry[0] if entry else FileCategory.OTHER


def format_name(name: str) -> str:
    entry = FILE_TYPES.get(PurePath(name).suffix.lower())
    return entry[1] if entry else PurePath(name).suffix.lstrip(".").upper() or "File"


def is_model_file(name: str) -> bool:
    return classify(name) is not FileCategory.OTHER


def is_ignored(name: str) -> bool:
    """Hidden files and operating system metadata files (LIB-18)."""
    return name.startswith(".") or name.lower() in _OS_FILES
