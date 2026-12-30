"""Path picker backend (SET-09, SET-11, SET-14, ADR-0002).

The UI calls one function `pickPath` in the browser. With the built-in folder
browser (option B, active), the browser asks `list_entries` for directory
listings. A native dialog (option A) would implement `choose` instead; it is
prepared as part of the interface but not implemented.
"""

import os
import string
import sys
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Protocol

from .unpacking import is_archive


class PickerKind(Enum):
    """What can be picked."""

    DIRECTORY = "directory"
    FOLDER_OR_ARCHIVE = "folder-or-archive"  # ADD-62


@dataclass
class PickerEntry:
    name: str
    path: str
    type: str  # "directory" or "archive"


@dataclass
class Listing:
    path: str
    parent: str | None
    entries: list[PickerEntry] = field(default_factory=list)
    roots: list[str] = field(default_factory=list)
    error: str | None = None


class PathPicker(Protocol):
    def list_entries(self, path: Path | None, kind: PickerKind, show_hidden: bool = False) -> Listing: ...

    def choose(self, kind: PickerKind, start: Path | None) -> Path | None: ...


def default_start(kind: PickerKind, platform: str = sys.platform, home: Path | None = None) -> Path:
    """SET-11: the user's home directory."""
    return home or Path.home()


def windows_drives(exists=os.path.exists) -> list[str]:
    return [f"{letter}:\\" for letter in string.ascii_uppercase if exists(f"{letter}:\\")]


def _is_hidden(entry: os.DirEntry) -> bool:
    if entry.name.startswith("."):
        return True
    attributes = getattr(entry.stat(follow_symlinks=False), "st_file_attributes", 0)
    return bool(attributes & 0x2)  # FILE_ATTRIBUTE_HIDDEN on Windows


class BrowserPicker:
    """Option B: directory listings for the built-in folder browser."""

    def __init__(self, platform: str = sys.platform, home: Path | None = None):
        self.platform = platform
        self.home = home or Path.home()

    def _start(self, path: Path | None, kind: PickerKind) -> Path:
        if path:
            path = path.expanduser()
            if path.is_dir():
                return path
            if path.exists() and path.parent.is_dir():
                return path.parent  # an entered file: open its directory
        return default_start(kind, self.platform, self.home)

    def roots(self) -> list[str]:
        if self.platform == "win32":
            return [str(self.home), *windows_drives()]
        return [str(self.home), "/"]

    def list_entries(self, path: Path | None, kind: PickerKind, show_hidden: bool = False) -> Listing:
        directory = self._start(path, kind)
        parent = str(directory.parent) if directory.parent != directory else None
        listing = Listing(path=str(directory), parent=parent, roots=self.roots())
        try:
            with os.scandir(directory) as scan:
                for entry in scan:
                    try:
                        if not show_hidden and _is_hidden(entry):
                            continue
                        if entry.is_dir():
                            listing.entries.append(PickerEntry(entry.name, entry.path, "directory"))
                        elif kind is PickerKind.FOLDER_OR_ARCHIVE and is_archive(Path(entry.path)):
                            listing.entries.append(PickerEntry(entry.name, entry.path, "archive"))
                    except OSError:
                        continue
        except OSError as error:
            listing.error = f"{directory} cannot be read: {error.strerror or error}"
        listing.entries.sort(key=lambda e: e.name.casefold())
        return listing

    def choose(self, kind: PickerKind, start: Path | None) -> Path | None:
        raise NotImplementedError("Native dialogs (ADR-0002 option A) are not implemented.")
