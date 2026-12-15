"""Renaming a category or subcategory (SPEC-017 CAT-06, CAT-10; SPEC-001 LIB-16; decisions D-6 to D-9)."""

import os
import uuid
from pathlib import Path

from .naming import names_equal, sanitize_name
from .sidecar import SIDECAR_NAME

# Replaceable in tests to simulate failures (D-8).
_rename = os.rename


class RenameRefused(ValueError):
    """The category or subcategory cannot be renamed; nothing was changed (LIB-16)."""


def _find(parent: Path, name: str, label: str) -> Path:
    """The existing category or subcategory folder (CAT-09); a model folder is not one."""
    if parent.is_dir():
        for entry in parent.iterdir():
            if entry.is_dir() and names_equal(entry.name, name) and not (entry / SIDECAR_NAME).exists():
                return entry
    raise RenameRefused(f"The {label} “{name.strip()}” no longer exists. Please rescan the library.")


def category_folder(root: Path, category: str, subcategory: str | None = None) -> Path:
    folder = _find(root, category, "category")
    return _find(folder, subcategory, "subcategory") if subcategory else folder


def rename_category(root: Path, category: str, subcategory: str | None, new_name: str) -> Path:
    """Rename the folder of the category, or of the subcategory if given; returns the new folder."""
    label = "subcategory" if subcategory else "category"
    folder = category_folder(root, category, subcategory)
    try:
        name = sanitize_name(new_name.strip())
    except ValueError:
        raise RenameRefused(f"“{new_name.strip()}” does not give a usable folder name.") from None
    if name == folder.name:
        return folder
    target = folder.parent / name
    for entry in folder.parent.iterdir():
        if entry != folder and names_equal(entry.name, name):
            raise RenameRefused(f"{entry} already exists. Categories are not merged; to combine them, "
                                "move the models one by one.")
    try:
        if names_equal(folder.name, name):  # change of case only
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
        raise RenameRefused(f"The {label} could not be renamed: {exc.strerror or exc}. Nothing was changed.") from None
    return target
