"""What the user told 3D Butler about a folder without a record: a small file in it names the files to ignore
or says that the whole folder is ignored (CLN-06), or that its sub-folders are separate
models (CLN-03, CLN-12). So the note moves with the folder and holds on another computer. What is ignored is read as if it
were not there."""

import json
from pathlib import Path

from .groups import GROUP_RECORD_NAME
from .sidecar import SCHEMA_VERSION, SIDECAR_NAME, write_json

IGNORE_NAME = "3dbutler-ignore.json"
RECORD_NAMES = {SIDECAR_NAME, GROUP_RECORD_NAME, IGNORE_NAME}
_FOLDER, _SEPARATE = "folder", "separate"


def is_record_name(name: str) -> bool:
    """A file added under this name would act as a file of 3D Butler itself (Q-427); LIB-05 cleans names, and most
    systems ignore case."""
    return name.strip(" .").casefold() in RECORD_NAMES


def _read(directory: Path) -> dict:
    """The note; empty if there is none or it cannot be read."""
    try:
        data = json.loads((directory / IGNORE_NAME).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def ignored_files(directory: Path) -> set[str]:
    names = _read(directory).get("files")
    return {name for name in names if isinstance(name, str)} if isinstance(names, list) else set()


def folder_ignored(directory: Path) -> bool:
    """The folder and everything below it is ignored (CLN-06)."""
    return _read(directory).get(_FOLDER) is True


def kept_separate(directory: Path) -> bool:
    """The user said that the sub-folders are models of their own (CLN-03)."""
    return _read(directory).get(_SEPARATE) is True


def _write(directory: Path, **changes) -> None:
    """Change the note and keep the rest of it; a note that says nothing is removed. Raises OSError."""
    note = {key: value for key, value in {**_read(directory), **changes}.items() if value}
    note.pop("schema_version", None)
    if note:
        write_json(directory, IGNORE_NAME, {"schema_version": SCHEMA_VERSION, **note})
    else:
        (directory / IGNORE_NAME).unlink(missing_ok=True)


def ignore_files(directory: Path, names) -> None:
    """Add names to the folder's note. Raises OSError."""
    _write(directory, files=sorted(ignored_files(directory) | set(names), key=str.casefold))


def ignore_folder(directory: Path) -> None:
    """Raises OSError."""
    _write(directory, **{_FOLDER: True})


def keep_separate(directory: Path) -> None:
    """Raises OSError."""
    _write(directory, **{_SEPARATE: True})


def ask_again(directory: Path, name: str = "", separate: bool = False) -> None:
    """Take a file out of the note; without a name, the folder itself, or that its models are separate. Raises
    OSError."""
    if separate:
        _write(directory, **{_SEPARATE: False})
    elif name:
        _write(directory, files=sorted(ignored_files(directory) - {name}, key=str.casefold))
    else:
        _write(directory, **{_FOLDER: False})
