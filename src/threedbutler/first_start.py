"""The first start (SET-35 to SET-37, SET-41, SET-43): which folders fit the two choices, and whether the sample model
is needed. Only reads."""

import os
from pathlib import Path

from . import sample
from .filetypes import is_ignored, is_model_file
from .known_models import KnownModels, New
from .library import Library

NEW, COLLECTION = "new", "collection"
CHOICES = {NEW: "A new or empty folder", COLLECTION: "The folder with your current collection"}


def has_model_file(root: Path) -> bool:
    """SET-37: at any depth; ends with the first one found."""
    for _, folders, files in os.walk(root):
        if any(is_model_file(name) and not is_ignored(name) for name in files):
            return True
        folders[:] = [name for name in folders if not is_ignored(name)]
    return False


def misfit(root: Path, kind: str) -> str | None:
    """SET-36, SET-37, SET-41: why a folder that can be used otherwise does not fit the choice, or None."""
    the_other = f"choose “Back” and then “{CHOICES[COLLECTION if kind == NEW else NEW]}”"
    a_new_one = f"enter a new folder in it, e.g. {root / '3D Models'}"
    if kind == NEW:
        if not root.exists() or sample.is_empty(root):
            return None
        return (f"The folder {root} is not empty. If it holds your models, {the_other}. "
                f"Otherwise, {a_new_one}.")
    if not root.exists():
        return f"The folder {root} does not exist. To create it, {the_other}."
    if sample.is_empty(root):
        return f"The folder {root} is empty. To use it, {the_other}."
    if not has_model_file(root):
        return (f"There is no printable or CAD file in the folder {root} or below it. Choose another folder, or "
                f"{the_other} and {a_new_one}.")
    return None


def has_benchy(library: Library) -> bool:
    """SET-43: a 3DBenchy of the user takes priority; it is recognized like any model that is there already (ADD-26)."""
    theirs = New(sample.TITLE, [(sample.FILE.name, sample.FILE.stat().st_size)], [sample.LINK])
    known = KnownModels(library)
    return bool(known.like([theirs])) or known.has_link(sample.LINK)  # this website has only one model
