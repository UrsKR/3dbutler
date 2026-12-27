"""The page of a model or a group, for routes that do the same for both."""

from fastapi import Request

from ..library import GroupEntry, Library, ModelEntry
from .context import Web
from .details import details_page
from .groups import group_page


def entry_page(web: Web, request: Request, library: Library, entry: ModelEntry | GroupEntry, status_code: int,
               error: str, preview: str | None = None, grouping: str = "type"):
    """The page with an error; grouping: how the files of a model are grouped (DET-18)."""
    if entry.is_group:
        return group_page(web, request, library, entry, status_code, error, preview)
    return details_page(web, request, library, entry, status_code, error, grouping, preview)
