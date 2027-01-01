"""Category paths typed by the user: one text for all levels, separated by "/" (DEP-06, CAT-09, CAT-13, DEP-12,
DEP-13). Only reads; the folders are created by the import and the move."""

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from unicodedata import normalize

from .filetypes import is_ignored
from .groups import GROUP_RECORD_NAME
from .ignoring import folder_ignored
from .naming import names_equal, sanitize_name
from .sidecar import SIDECAR_NAME

SEPARATOR = "/"  # LIB-05: no folder name contains it
EMPTY_LEVEL = "The path has an empty level; remove the extra “/”."

# DEP-12, Q-294: folders that hold a collection rather than name a category; compared ignoring case.
STOP_NAMES = {name.casefold() for name in (
    "Documents", "Downloads", "Desktop", "Models", "Model", "Library", "3D", "3D Models", "3D Printing", "STL",
    "Prints")}


class PathRefused(ValueError):
    """The typed path cannot be used; nothing was changed (CAT-13). short: the reason in a few words,
    for the panel's line (DEP-15)."""

    def __init__(self, message: str, short: str = ""):
        super().__init__(message)
        self.short = short


def parse_levels(text: str | None) -> tuple[str, ...]:
    """DEP-06, CAT-09: the levels of a typed path, without outer spaces; empty text is the root."""
    if not (text or "").strip():
        return ()
    levels = tuple(part.strip() for part in text.split(SEPARATOR))
    if not all(levels):
        raise PathRefused(EMPTY_LEVEL, "Empty level")
    return levels


def label(levels) -> str:
    return " / ".join(levels)


def resolve_folder(parent: Path, name: str) -> Path:
    """Use an existing directory whose name matches (CAT-09), otherwise a new sanitized one."""
    if parent.is_dir():
        for entry in parent.iterdir():
            if entry.is_dir() and names_equal(entry.name, name):
                return entry
    return parent / sanitize_name(name)


@dataclass
class Level:
    name: str  # as it will be used: the existing folder's spelling (CAT-09) or the new folder name
    folder: Path
    exists: bool


def resolve_levels(root: Path, levels) -> list[Level]:
    """The folders of a path below root; refuses levels that are no category folder (LIB-13, DEP-13)."""
    resolved: list[Level] = []
    parent = root
    for name in levels:
        try:
            folder = resolve_folder(parent, name)
        except ValueError:
            raise PathRefused(f"“{name}” does not give a usable folder name.", "Unusable name") from None
        here = label([*(level.name for level in resolved), folder.name])
        try:
            folder.exists()
        except OSError as error:  # e.g. a name that is too long
            raise PathRefused(f"{here} cannot be used: {error.strerror or error}.", "Unusable name") from None
        if folder.exists() and not folder.is_dir():
            raise PathRefused(f"{here} is a file, not a folder.", "File in path")
        if (folder / SIDECAR_NAME).exists():
            raise PathRefused(f"{here} is a model folder, not a category.", "Model folder in path")
        if (folder / GROUP_RECORD_NAME).exists():
            raise PathRefused(f"{here} is a group folder, not a category.", "Group folder in path")
        if is_ignored(folder.name):  # CAT-15: its models would no longer be in the library
            raise PathRefused(f"{here} is a hidden folder; 3D Butler does not show what is in it.",
                              "Hidden folder in path")
        if folder_ignored(folder):
            raise PathRefused(f"{here} is ignored; 3D Butler does not show what is in it.", "Ignored folder in path")
        resolved.append(Level(folder.name, folder, folder.exists()))
        parent = folder
    return resolved


def describe_levels(resolved: list[Level]) -> str:
    """DEP-13: what saving will use and create, e.g. "Existing: Home / Kitchen. New: Lids."."""
    if not resolved:
        return "Uncategorized: directly in the library folder."
    existing = [level.name for level in resolved if level.exists]
    new = [level.name for level in resolved if not level.exists]
    parts = ([f"Existing: {label(existing)}."] if existing else []) + ([f"New: {label(new)}."] if new else [])
    return " ".join(parts)


def describe_path(root: Path, text: str | None) -> tuple[str, str | None]:
    """DEP-13: (description, None), or ("", the reason) for a path that would be refused."""
    try:
        return describe_levels(resolve_levels(root, parse_levels(text))), None
    except PathRefused as refused:
        return "", str(refused)


class WithPath:
    """For previews (DLG-31, CLN-18, ADD-21): path is the category path, levels its folders (DEP-13)."""

    path: tuple[str, ...]
    levels: list[Level]

    @property
    def path_text(self) -> str:
        return label(self.path)

    @property
    def description(self) -> str:
        """DEP-13."""
        return describe_levels(self.levels)


def propose_path(source: Path, home: Path | None = None) -> tuple[str, ...]:
    """DEP-12, Q-294: the folders above source, nearest first upwards, ending below the first stop folder: the
    home folder, the top of a disk or volume, or a folder with a name of STOP_NAMES."""
    home = Path.home() if home is None else home
    names: list[str] = []
    for folder in source.parents:
        name = folder.name.strip()
        if folder == folder.parent or folder == home or not name or name.casefold() in STOP_NAMES or _is_mount(folder):
            break
        names.append(name)
    return tuple(reversed(names))


def fitting(levels: tuple[str, ...], categories: Iterable[tuple[str, ...]]) -> tuple[str, ...] | None:
    """PCA-02: the category of the library that fits a path from outside: the same path, or else the only one whose name is
    that of the last level."""
    def key(path: tuple[str, ...]) -> tuple[str, ...]:
        return tuple(normalize("NFC", name).casefold() for name in path)

    wanted = key(levels)
    named = [path for path in categories if path and key(path)[-1] == wanted[-1]]
    same = [path for path in named if key(path) == wanted]
    return same[0] if same else named[0] if len(named) == 1 else None


def proposed_category(root: Path, levels: tuple[str, ...] | None, categories: Iterable[tuple[str, ...]]) -> tuple[str, ...]:
    """PCA-02, PCA-03: what a path from outside proposes for a single model; nothing if it cannot be used."""
    if not levels:
        return ()
    if found := fitting(levels, categories):
        return found
    try:
        resolve_levels(root, levels)
    except PathRefused:
        return ()
    return levels


def _is_mount(folder: Path) -> bool:
    try:
        return folder.is_mount()
    except OSError:
        return False
