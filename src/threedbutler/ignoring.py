"""Files the user told 3D Butler to ignore (SPEC-060 SPL-11): a small file in their folder names them, so that
the note moves with the folder and holds on another computer. Ignored files are read as if they were not there."""

import json
from pathlib import Path

from .sidecar import SCHEMA_VERSION, write_json

IGNORE_NAME = "3dbutler-ignore.json"


def ignored_files(directory: Path) -> set[str]:
    """The names noted in the folder; none if there is no note or it cannot be read."""
    try:
        data = json.loads((directory / IGNORE_NAME).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return set()
    names = data.get("files") if isinstance(data, dict) else None
    return {name for name in names if isinstance(name, str)} if isinstance(names, list) else set()


def _write(directory: Path, names: set[str]) -> None:
    write_json(directory, IGNORE_NAME, {"schema_version": SCHEMA_VERSION, "files": sorted(names, key=str.casefold)})


def ignore_files(directory: Path, names) -> None:
    """Add names to the folder's note. Raises OSError."""
    _write(directory, ignored_files(directory) | set(names))


def ask_again(directory: Path, name: str) -> None:
    """Take a name out of the note; a note without names is removed. Raises OSError."""
    left = ignored_files(directory) - {name}
    if left:
        _write(directory, left)
    else:
        (directory / IGNORE_NAME).unlink()
