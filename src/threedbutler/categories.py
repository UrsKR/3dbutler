"""Renaming and moving a level of the category tree (SPEC-017 CAT-06, CAT-10; SPEC-048 DEP-08 to DEP-10, DEP-13;
SPEC-001 LIB-16; decisions D-6 to D-9)."""

import os
import uuid
from dataclasses import dataclass
from pathlib import Path

from .category_paths import Level, PathRefused, label, parse_levels, resolve_levels
from .groups import GROUP_RECORD_NAME
from .ignoring import IGNORE_NAME, folder_ignored, ignore_files, ignored_files
from .moving import METADATA_FILES, remove_empty_directories
from .naming import names_equal, sanitize_name
from .sidecar import SIDECAR_NAME

# Replaceable in tests to simulate failures (D-8).
_rename = os.rename


class RenameRefused(ValueError):
    """The level cannot be renamed or moved; nothing was changed (LIB-16). short: the reason in a few words, for
    the panel's line (SPEC-048 DEP-15)."""

    def __init__(self, message: str, short: str = ""):
        super().__init__(message)
        self.short = short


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
                                "Please rescan the library.", "No longer exists") from None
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
    inserting: bool = False  # DEP-20: into new levels below its own place
    into: Path | None = None  # DEP-22: the existing level it is merged into

    @property
    def target(self) -> Path:
        return self.into or (self.parent[-1].folder if self.parent else self.root) / self.name


def plan_relocation(root: Path, old_levels, new_levels) -> Relocation:
    """Check a rename or move of the level old_levels to new_levels; raises RenameRefused (DEP-09, DEP-13)."""
    folder = level_folder(root, old_levels)
    if not new_levels:
        raise RenameRefused("The new path cannot be empty: a level cannot become the library folder itself.",
                            "Empty path")
    inserted = _inserting(root, folder, len(old_levels), new_levels)
    if inserted:
        return inserted
    try:
        parent = resolve_levels(root, new_levels[:-1])
        name = sanitize_name(new_levels[-1].strip())
    except PathRefused as refused:
        raise RenameRefused(str(refused), refused.short) from None
    except ValueError:
        raise RenameRefused(f"“{new_levels[-1].strip()}” does not give a usable folder name.",
                            "Unusable name") from None
    parent_folder = parent[-1].folder if parent else root  # never inside the level: that inserts (DEP-20)
    if parent_folder.is_dir():
        for entry in parent_folder.iterdir():
            if entry != folder and names_equal(entry.name, name):
                here = label([*(level.name for level in parent), entry.name])
                if entry.is_dir() and folder_ignored(entry):  # CAT-15
                    raise RenameRefused(f"{here} is ignored; 3D Butler does not show what is in it.",
                                        "Ignored folder in path")
                if not _is_level(entry):
                    raise RenameRefused(f"{here} already exists and is not a category level.", "Already exists")
                _check_clashes(root, folder, entry)  # DEP-22: merged with
                return Relocation(root, folder, parent, entry.name, into=entry)
    return Relocation(root, folder, parent, name)


def _is_level(folder: Path) -> bool:
    return (folder.is_dir() and not (folder / SIDECAR_NAME).exists() and not (folder / GROUP_RECORD_NAME).exists()
            and not folder_ignored(folder))


def _content(folder: Path) -> list[Path]:
    """What a merge moves: everything directly in the folder except the system files of D-5 and the note of ignored
    files, which is joined with the other level's (SPEC-060 SPL-11)."""
    return sorted((entry for entry in folder.iterdir()
                   if not (entry.is_file() and entry.name.lower() in {*METADATA_FILES, IGNORE_NAME})),
                  key=lambda entry: entry.name.casefold())


def _check_clashes(root: Path, folder: Path, into: Path) -> None:
    """DEP-22: a name directly in both levels refuses the merge; levels are not merged further down."""
    taken = {entry.name.casefold() for entry in _content(into) if entry != folder}
    clashes = [entry.name for entry in _content(folder) if entry.name.casefold() in taken]
    if clashes:
        more = f" and {len(clashes) - 1} more" if len(clashes) > 1 else ""
        here = label(into.relative_to(root).parts)
        raise RenameRefused(f"{folder.name} cannot be merged into {here}: {', '.join(clashes)} exist in both. "
                            "Nothing was changed.", f"Name clash: {clashes[0]}{more}")


def _merge(plan: Relocation) -> Path:
    """DEP-22: move everything in the level into the existing one and remove the level; a failed move puts back
    what was moved so far (LIB-16)."""
    folder, into = plan.folder, plan.into
    between = folder.parent / f".3dbutler-merge-{uuid.uuid4().hex[:8]}"  # its own name may be taken in into
    try:
        _rename(folder, between)
    except OSError as exc:
        raise RenameRefused(f"The level could not be merged: {exc.strerror or exc}. Nothing was changed.") from None
    moved: list[tuple[Path, Path]] = []
    try:
        for entry in _content(between):
            _rename(entry, into / entry.name)
            moved.append((entry, into / entry.name))
        if names := ignored_files(between):
            ignore_files(into, names)
    except OSError as exc:
        for source, target in reversed(moved):
            _rename(target, source)
        _rename(between, folder)
        raise RenameRefused(f"The level could not be merged: {exc.strerror or exc}. Nothing was changed.") from None
    for entry in between.iterdir():  # the system files of D-5 and the joined note
        try:
            entry.unlink()
        except OSError:
            pass
    try:
        between.rmdir()
    except OSError:
        pass  # reported at the next scan
    remove_empty_directories(plan.root, folder.parent)  # DEP-10
    return into


def _inserting(root: Path, folder: Path, depth: int, new_levels) -> Relocation | None:
    """DEP-20: a new path that starts with the level's own path and goes deeper inserts levels below it; the
    added levels are always new, as the level's content moves into the last of them."""
    if len(new_levels) <= depth:
        return None
    try:
        own = resolve_levels(root, new_levels[:depth])
    except PathRefused:
        return None
    if own[-1].folder != folder:
        return None
    added: list[Level] = []
    parent = folder
    for name in new_levels[depth:]:
        try:
            name = sanitize_name(name.strip())
        except ValueError:
            raise RenameRefused(f"“{name.strip()}” does not give a usable folder name.", "Unusable name") from None
        parent = parent / name
        added.append(Level(name, parent, False))
    return Relocation(root, folder, [*own, *added[:-1]], added[-1].name, inserting=True)


def _insert(plan: Relocation) -> Path:
    """DEP-20: rename the level to a temporary name next to itself, create it again with the new levels, and move
    it in under its new name; a failed step undoes the ones before (LIB-16)."""
    folder, target = plan.folder, plan.target
    between = folder.parent / f".3dbutler-insert-{uuid.uuid4().hex[:8]}"
    try:
        _rename(folder, between)
    except OSError as exc:
        raise RenameRefused(f"The level could not be moved: {exc.strerror or exc}. Nothing was changed.") from None
    created: list[Path] = []
    try:
        for made in (folder, *(level.folder for level in plan.parent if not level.exists)):
            made.mkdir()
            created.append(made)
        _rename(between, target)
    except OSError as exc:
        for made in reversed(created):
            try:
                made.rmdir()
            except OSError:
                pass
        _rename(between, folder)
        raise RenameRefused(f"The level could not be moved: {exc.strerror or exc}. Nothing was changed.") from None
    return target


def relocation_status(root: Path, old_levels, new_text: str) -> tuple[str, str | None]:
    """SPEC-048 DEP-15: what saving the panel will do, "Rename", "Move" or "No change", or ("", the reason in a
    few words) if it would be refused (Q-298)."""
    try:
        plan = plan_relocation(root, old_levels, parse_levels(new_text))
    except (RenameRefused, PathRefused) as refused:
        return "", refused.short or str(refused)
    old = plan.folder
    if plan.into:
        return "Merge", None  # DEP-22, Q-313
    if plan.target.parent != old.parent:
        return "Move", None
    return ("No change", None) if plan.name == old.name else ("Rename", None)


def relocate_level(root: Path, old_levels, new_levels) -> Path:
    """DEP-08, DEP-09: rename the level's folder, or move it with everything in it to the new path (a safe move,
    LIB-16); missing levels of the new parent are created, and levels left empty deleted (DEP-10). Returns the
    new folder. Raises RenameRefused and changes nothing if that is not possible."""
    plan = plan_relocation(root, old_levels, tuple(new_levels))
    if plan.inserting:
        return _insert(plan)
    if plan.into:
        return _merge(plan)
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
