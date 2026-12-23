"""Renaming and moving a level of the category tree (SPEC-017 CAT-06, CAT-10; SPEC-048 DEP-08 to DEP-10, DEP-13;
SPEC-001 LIB-16; decisions D-6 to D-9)."""

import os
import uuid
from dataclasses import dataclass
from pathlib import Path

from .category_paths import Level, PathRefused, label, parse_levels, resolve_levels
from .groups import GROUP_RECORD_NAME
from .moving import remove_empty_directories
from .naming import names_equal, sanitize_name
from .sidecar import SIDECAR_NAME
from .text import plural

# Replaceable in tests to simulate failures (D-8).
_rename = os.rename


class RenameRefused(ValueError):
    """The level cannot be renamed or moved; nothing was changed (LIB-16)."""


def _find(parent: Path, name: str, label: str) -> Path:
    """The existing level folder (CAT-09); a model or group folder is not one."""
    if parent.is_dir():
        for entry in parent.iterdir():
            if (entry.is_dir() and names_equal(entry.name, name) and not (entry / SIDECAR_NAME).exists()
                    and not (entry / GROUP_RECORD_NAME).exists()):
                return entry
    raise RenameRefused(f"The {label} “{name.strip()}” no longer exists. Please rescan the library.")


def category_folder(root: Path, category: str, subcategory: str | None = None) -> Path:
    folder = _find(root, category, "category")
    return _find(folder, subcategory, "subcategory") if subcategory else folder


def level_folder(root: Path, levels) -> Path:
    """SPEC-048 DEP-08: the folder of an existing level at any depth."""
    if not levels:
        raise RenameRefused("Please choose a category.")
    folder = root
    for depth, name in enumerate(levels):
        try:
            folder = _find(folder, name, "level")
        except RenameRefused:
            raise RenameRefused(f"The level “{label(levels[:depth + 1])}” no longer exists. "
                                "Please rescan the library.") from None
    return folder


def rename_category(root: Path, category: str, subcategory: str | None, new_name: str) -> Path:
    """Rename the folder of the category, or of the subcategory if given; returns the new folder (CAT-06)."""
    old = (category, subcategory) if subcategory else (category,)
    category_folder(root, category, subcategory)  # the old messages for a missing (sub)category
    if not new_name.strip():
        raise RenameRefused("“” does not give a usable folder name.")
    return relocate_level(root, old, (*old[:-1], new_name))


@dataclass
class Relocation:
    """What renaming or moving a level would do (SPEC-048 DEP-08, DEP-09)."""

    root: Path
    folder: Path  # the level now
    parent: list[Level]  # the levels of the new parent, from the root
    name: str  # the new folder name (LIB-05)

    @property
    def target(self) -> Path:
        return (self.parent[-1].folder if self.parent else self.root) / self.name


def plan_relocation(root: Path, old_levels, new_levels) -> Relocation:
    """Check a rename or move of the level old_levels to new_levels; raises RenameRefused (DEP-09, DEP-13)."""
    folder = level_folder(root, old_levels)
    if not new_levels:
        raise RenameRefused("The new path cannot be empty: a level cannot become the library folder itself.")
    try:
        parent = resolve_levels(root, new_levels[:-1])
        name = sanitize_name(new_levels[-1].strip())
    except PathRefused as refused:
        raise RenameRefused(str(refused)) from None
    except ValueError:
        raise RenameRefused(f"“{new_levels[-1].strip()}” does not give a usable folder name.") from None
    parent_folder = parent[-1].folder if parent else root
    if parent_folder == folder or parent_folder.is_relative_to(folder):
        raise RenameRefused("A level cannot be moved into itself.")
    if parent_folder.is_dir():
        for entry in parent_folder.iterdir():
            if entry != folder and names_equal(entry.name, name):
                here = label([*(level.name for level in parent), entry.name])
                raise RenameRefused(f"{here} already exists. Levels are not merged; to combine them, "
                                    "move the models one by one.")
    return Relocation(root, folder, parent, name)


def describe_relocation(root: Path, old_levels, new_text: str, models: int) -> tuple[str, str | None]:
    """DEP-13: what renaming or moving the level will do, e.g. "Renames Drawers to Drawer parts.", or ("", the
    reason it would be refused). models: the number of models in the level."""
    try:
        plan = plan_relocation(root, old_levels, parse_levels(new_text))
    except (RenameRefused, PathRefused) as refused:
        return "", str(refused)
    old = plan.folder
    if plan.target.parent == old.parent:
        return ("No change.", None) if plan.name == old.name else (f"Renames {old.name} to {plan.name}.", None)
    into = f"into {label(level.name for level in plan.parent)}" if plan.parent else "to the first level"
    renamed = "" if names_equal(plan.name, old.name) else f", as {plan.name}"
    created = [level.name for level in plan.parent if not level.exists]
    new = f" New: {label(created)}." if created else ""
    return f"Moves {old.name} with {plural(models, 'model')} {into}{renamed}.{new}", None


def relocate_level(root: Path, old_levels, new_levels) -> Path:
    """DEP-08, DEP-09: rename the level's folder, or move it with everything in it to the new path (a safe move,
    LIB-16); missing levels of the new parent are created, and levels left empty deleted (DEP-10). Returns the
    new folder. Raises RenameRefused and changes nothing if that is not possible."""
    plan = plan_relocation(root, old_levels, tuple(new_levels))
    folder, target = plan.folder, plan.target
    if target == folder and plan.name == folder.name:
        return folder
    what = "level"
    if target.parent == folder.parent:
        try:
            if names_equal(folder.name, plan.name):  # change of case only
                between = folder.parent / f".3dbutler-rename-{uuid.uuid4().hex[:8]}"
                _rename(folder, between)
                try:
                    _rename(between, target)
                except OSError:
                    _rename(between, folder)
                    raise
            else:
                _rename(folder, target)
        except OSError as exc:
            raise RenameRefused(f"The {what} could not be renamed: {exc.strerror or exc}. "
                                "Nothing was changed.") from None
        return target
    created: list[Path] = []
    try:
        for level in plan.parent:
            if not level.exists:
                level.folder.mkdir()
                created.append(level.folder)
        _rename(folder, target)
    except OSError as exc:
        for made in reversed(created):
            try:
                made.rmdir()
            except OSError:
                pass
        raise RenameRefused(f"The {what} could not be moved: {exc.strerror or exc}. Nothing was changed.") from None
    remove_empty_directories(root, folder.parent)  # DEP-10
    return target
