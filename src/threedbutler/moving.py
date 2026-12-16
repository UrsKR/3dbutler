"""Moving a model to another category or subcategory (SPEC-017 CAT-04, CAT-05; SPEC-001 LIB-15, LIB-16,
LIB-19; decisions D-1 to D-5 of SPEC-017)."""

import os
from pathlib import Path

from .groups import GROUP_RECORD_NAME
from .importer import resolve_folder
from .naming import names_equal
from .sidecar import SIDECAR_NAME

# D-5: files that do not keep a directory from counting as empty.
METADATA_FILES = {".ds_store", "thumbs.db", "desktop.ini"}

# Replaceable in tests to simulate failures (D-4, D-5).
_rename = os.rename
_rmdir = os.rmdir


class MoveRefused(ValueError):
    """The model cannot be moved; nothing was changed (LIB-16)."""


def _target_parent(root: Path, category: str, subcategory: str) -> Path:
    """The directory to move into; refuses targets that are models or files (D-3)."""
    parent = root
    for name in (category, subcategory):
        if not name:
            continue
        try:
            parent = resolve_folder(parent, name)
        except ValueError:
            raise MoveRefused(f"“{name}” does not give a usable folder name.") from None
        if parent.exists() and not parent.is_dir():
            raise MoveRefused(f"{parent} already exists and is not a folder.")
        if (parent / SIDECAR_NAME).exists():
            raise MoveRefused(f"{parent} is a model folder; a model folder cannot contain another model (LIB-13).")
        if (parent / GROUP_RECORD_NAME).exists():  # SPEC-014: only the rescan and import make members
            raise MoveRefused(f"{parent} is a group folder, not a category.")
    return parent


def move_model(root: Path, directory: Path, category: str | None, subcategory: str | None) -> Path:
    """Move the model directory below the given category and subcategory; returns its new location.

    Raises MoveRefused and leaves everything unchanged if the move is not possible (LIB-16).
    """
    what = "group" if (directory / GROUP_RECORD_NAME).is_file() else "model"  # SPEC-014 GRP-17
    if what == "model" and not (directory / SIDECAR_NAME).is_file():
        raise MoveRefused(f"The model folder {directory} no longer exists. Please rescan the library.")
    category, subcategory = (category or "").strip(), (subcategory or "").strip()
    if subcategory and not category:
        raise MoveRefused("A subcategory needs a category.")
    parent = _target_parent(root, category, subcategory)
    if parent == directory.parent:
        return directory  # D-1: location unchanged
    if parent.is_dir():
        for entry in parent.iterdir():
            if names_equal(entry.name, directory.name):
                raise MoveRefused(f"{entry} already exists. Nothing was moved.")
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
