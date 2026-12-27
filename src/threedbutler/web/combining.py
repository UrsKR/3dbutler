"""Combining the models of a category level into one (specs/areas/sorting.md)."""

from pathlib import Path

from ..categories import RenameRefused, level_folder
from ..combining import combinable


def level_to_combine(library, path) -> Path | None:
    """CLN-13: the folder of a category level that holds nothing but models, at least two; None for others."""
    wanted = [name.strip().casefold() for name in path]
    level = next((lv for lv in library.category_tree().levels() if [n.casefold() for n in lv.path] == wanted), None)
    if level is None or level.children or level.direct < 2:
        return None
    try:
        folder = level_folder(library.root, level.path)
        inner = [m for m in library.models if m.directory.parent == folder]
        if len(inner) == level.direct and combinable(folder) and not any(
                folder in q.path.parents for q in library.questions):
            return folder
    except (OSError, RenameRefused):
        pass
    return None
