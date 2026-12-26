"""Moving a model to another category or subcategory (SPEC-017 CAT-04, CAT-05; SPEC-001 LIB-15, LIB-16,
LIB-19; decisions D-1 to D-5 of SPEC-017)."""

import os
from pathlib import Path

from .category_paths import PathRefused, levels_of, resolve_levels
from .groups import GROUP_RECORD_NAME, GroupRecord, write_group_record
from .naming import names_equal, sanitize_name, unique_dir_name
from .sidecar import SIDECAR_NAME
from .text import one_line

# D-5: files that do not keep a directory from counting as empty.
METADATA_FILES = {".ds_store", "thumbs.db", "desktop.ini"}

# Replaceable in tests to simulate failures (D-4, D-5).
_rename = os.rename
_rmdir = os.rmdir


class MoveRefused(ValueError):
    """The model cannot be moved; nothing was changed (LIB-16). short: the reason in a few words, for the panel's
    line (SPEC-048 DEP-15, DEP-16)."""

    def __init__(self, message: str, short: str = ""):
        super().__init__(message)
        self.short = short


def _target_parent(root: Path, category: str | None, subcategory: str | None) -> Path:
    """The directory to move into; refuses targets that are models, groups or files (D-3, DEP-13)."""
    try:
        resolved = resolve_levels(root, levels_of(category, subcategory))
    except PathRefused as refused:
        raise MoveRefused(str(refused), refused.short) from None
    return resolved[-1].folder if resolved else root


LEAVE_GROUP = "Leave group"


def move_status(root: Path, directory: Path, text: str, group_dir: Path | None = None) -> tuple[str, str | None]:
    """SPEC-048 DEP-16: what moving the model or group to the typed path will do, "Move" or "No change" ("Leave
    group" for a member, whose path is its group's, Q-302), or ("", the reason in a few words)."""
    if not directory.is_dir():
        return "", "No longer exists"
    try:
        parent = _target_parent(root, text, None)
    except MoveRefused as refused:
        return "", refused.short or str(refused)
    if parent == (group_dir.parent if group_dir else directory.parent):
        return "No change", None
    if _clash(parent, directory.name):
        return "", "Already exists"
    return (LEAVE_GROUP if group_dir else "Move"), None


def stays(root: Path, text: str, group_dir: Path) -> bool:
    """Q-302: a member's path that is its group's own keeps it in the group."""
    try:
        return _target_parent(root, text, None) == group_dir.parent
    except MoveRefused:
        return False


def move_model(root: Path, directory: Path, category: str | None, subcategory: str | None = None) -> Path:
    """Move the model (or group) directory to the category path, given as one text with "/" between the levels
    (SPEC-048 DEP-06) or as category and subcategory; returns its new location.

    Raises MoveRefused and leaves everything unchanged if the move is not possible (LIB-16).
    """
    what = "group" if (directory / GROUP_RECORD_NAME).is_file() else "model"  # SPEC-014 GRP-17
    if what == "model" and not (directory / SIDECAR_NAME).is_file():
        raise MoveRefused(f"The model folder {directory} no longer exists. Please rescan the library.",
                          "No longer exists")
    parent = _target_parent(root, category, subcategory)
    if parent == directory.parent:
        return directory  # D-1: location unchanged
    if parent.is_dir():
        for entry in parent.iterdir():
            if names_equal(entry.name, directory.name):
                raise MoveRefused(f"{entry} already exists. Nothing was moved.", "Already exists")
    missing = [p for p in (parent, *parent.parents) if p.is_relative_to(root) and p != root and not p.exists()]
    created: list[Path] = []
    target = parent / directory.name
    try:
        for folder in reversed(missing):
            folder.mkdir()
            created.append(folder)
        _rename(directory, target)
    except OSError as exc:
        for folder in reversed(created):
            try:
                folder.rmdir()
            except OSError:
                pass
        raise MoveRefused(f"The {what} could not be moved: {exc.strerror or exc}. Nothing was changed.") from None
    remove_empty_directories(root, directory.parent)
    return target


def remove_empty_directories(root: Path, start: Path) -> list[Path]:
    """D-5: delete start and its parents up to (not including) root while they are empty."""
    removed: list[Path] = []
    current = start
    while current != root and current.is_relative_to(root) and current.is_dir():
        entries = list(current.iterdir())
        if any(not entry.is_file() or entry.name.lower() not in METADATA_FILES for entry in entries):
            break
        try:
            for entry in entries:
                entry.unlink()
            _rmdir(current)
        except OSError:
            break  # stays; reported as empty at the next scan (ADD-07)
        removed.append(current)
        current = current.parent
    return removed


# --- group membership (SPEC-035 MEM-01 to MEM-03, MEM-06) ------------------------------------------------

def _check_model(directory: Path) -> None:
    if (directory / GROUP_RECORD_NAME).is_file():
        raise MoveRefused("A group cannot become a member of a group.")
    if not (directory / SIDECAR_NAME).is_file():
        raise MoveRefused(f"The model folder {directory} no longer exists. Please rescan the library.")


def _clash(parent: Path, name: str) -> Path | None:
    if parent.is_dir():
        for entry in parent.iterdir():
            if names_equal(entry.name, name):
                return entry
    return None


def move_into_group(root: Path, directory: Path, group_dir: Path) -> Path:
    """MEM-02, MEM-03: the model folder moves unchanged into the group folder; returns its new location.
    Raises MoveRefused and changes nothing if that is not possible (MEM-06, LIB-16)."""
    _check_model(directory)
    if not (group_dir / GROUP_RECORD_NAME).is_file():
        raise MoveRefused(f"{group_dir} is not a group folder.")
    if directory.parent == group_dir:
        raise MoveRefused("The model is already a member of this group.")
    existing = _clash(group_dir, directory.name)
    if existing:
        raise MoveRefused(f"{existing} already exists. Nothing was moved.")
    target = group_dir / directory.name
    try:
        _rename(directory, target)
    except OSError as exc:
        raise MoveRefused(f"The model could not be moved: {exc.strerror or exc}. Nothing was changed.") from None
    remove_empty_directories(root, directory.parent)
    return target


def start_group(root: Path, directory: Path, title: str) -> Path:
    """MEM-01 (Q-132): a group folder named after title takes the model's place, with a group record; the model
    folder moves into it unchanged as its first member. A member's new group is created next to its current
    group (Q-135). Returns the group folder. Raises ValueError for an empty title, MoveRefused (nothing changed)
    if it is not possible."""
    _check_model(directory)
    member = (directory.parent / GROUP_RECORD_NAME).is_file()
    record = GroupRecord.new(one_line(title))  # ValueError: "A group needs a title."
    try:
        name = sanitize_name(record.title)
    except ValueError:
        raise MoveRefused(f"“{record.title}” does not give a usable folder name.") from None
    parent = directory.parent.parent if member else directory.parent
    name = unique_dir_name(parent, name, leaving=None if member else directory.name)  # LIB-05, Q-414
    group_dir = parent / name
    same_name = not member and names_equal(name, directory.name)  # AC-2: group and member folder, same name
    done: list[tuple[Path, Path]] = []
    created = False
    try:
        source = directory
        if same_name:
            source = parent / f".3dbutler-move-{directory.name}"
            _rename(directory, source)
            done.append((directory, source))
        group_dir.mkdir()
        created = True
        _rename(source, group_dir / directory.name)
        done.append((source, group_dir / directory.name))
        write_group_record(group_dir, record)
    except OSError as exc:
        for before, after in reversed(done):
            try:
                _rename(after, before)
            except OSError:
                pass
        if created:
            try:
                (group_dir / GROUP_RECORD_NAME).unlink(missing_ok=True)
                _rmdir(group_dir)
            except OSError:
                pass
        raise MoveRefused(f"The group could not be created: {exc.strerror or exc}. Nothing was changed.") from None
    return group_dir
