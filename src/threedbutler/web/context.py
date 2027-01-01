"""What all pages share: the library, the settings, the templates and the parts of the platform."""

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates

from .. import __version__
from ..library import GroupEntry, Library, LibraryNotFound, ModelEntry
from ..picker import PathPicker
from ..preview import ThumbnailCache
from ..releases import releases_since
from ..settings import SettingsError, missing_directories, validate_library_root
from ..system import Opener
from .state import AppState


@dataclass
class Web:
    """Made once by create_app; every route gets it as `web` (WebDep)."""

    app: FastAPI
    state: AppState
    templates: Jinja2Templates
    thumbnails: ThumbnailCache  # LIB-09, PRV-13
    picker: PathPicker  # ADR-0002
    opener: Opener  # FIL-09, FIL-10
    packaged: bool  # LCH-06: the downloaded application has no launcher to create
    instance: str  # LCH-14: tells a restarted 3D Butler from one out of reach

    def system_cursor(self) -> bool:
        """INE-15."""
        try:
            return self.state.settings().system_cursor
        except SettingsError:
            return False

    def appearance(self) -> str:
        try:
            return self.state.settings().appearance
        except SettingsError:
            return "system"

    def whats_new(self) -> list:
        """NEW-01: the releases since the last one the user saw; none without settings."""
        try:
            return releases_since(self.state.settings().last_seen_version, __version__)
        except SettingsError:
            return []

    def guide_due(self, name: str) -> bool:
        """GDE-01: guide_seen or page_guide_seen."""
        try:
            return not getattr(self.state.settings(), name)
        except SettingsError:
            return False

    def render(self, request: Request, name: str, status_code: int = 200, **context):
        context.setdefault("appearance", self.appearance())  # APR-05: rendered on the server
        context.setdefault("system_cursor", self.system_cursor())
        context.setdefault("whats_new", self.whats_new())
        if request.query_params.get("rescanned") and self.state.last_rescan:  # ADD-07, ADD-09
            context.setdefault("rescan", self.state.last_rescan)
        return self.templates.TemplateResponse(request, name, context, status_code=status_code)

    def library_or_page(self, request: Request):
        """Returns (library, None) or (None, response) for missing settings or library."""
        try:
            root = self.state.library_root()
        except SettingsError:
            return None, RedirectResponse("/settings", status_code=303)
        if root is None:
            return None, RedirectResponse("/setup", status_code=303)
        try:
            return self.state.library(), None
        except LibraryNotFound as error:
            return None, self.render(request, "library_missing.html", status_code=503, root=error.root,
                                     reason=error.reason,
                                     can_create=not self.state.library_override and not validate_library_root(error.root),
                                     to_create=missing_directories(error.root))

    def prune_thumbnails(self) -> None:
        """PRV-13: without those of models and groups that are gone. Never raises: what was done before is done."""
        try:
            library = self.state.library()
            self.thumbnails.prune([entry.id for entry in (*library.models, *library.groups)])
        except (LibraryNotFound, SettingsError, OSError):
            pass


async def _web_of(request: Request) -> Web:
    return request.app.state.web


WebDep = Annotated[Web, Depends(_web_of)]


class PageInstead(Exception):
    """Ends a route early: this page is the answer, e.g. since the library is missing."""

    def __init__(self, response: Response):
        self.response = response


# What a route asks for by the type of a parameter. If it is not there, the page that says so is the answer.

def _library(request: Request, web: WebDep) -> Library:
    library, response = web.library_or_page(request)
    if response:
        raise PageInstead(response)
    return library


def _library_for_script(request: Request, web: WebDep) -> Library:
    library, response = web.library_or_page(request)
    if response:
        raise PageInstead(JSONResponse({"error": "The library is not available."}, status_code=503))
    return library


LibraryDep = Annotated[Library, Depends(_library)]
LibraryForScriptDep = Annotated[Library, Depends(_library_for_script)]  # routes that are asked by a script


def _found(entry, request: Request, web: Web):
    if entry is None:
        raise PageInstead(web.render(request, "not_found.html", status_code=404))
    return entry


def _model(request: Request, web: WebDep, library: LibraryDep, model_id: str) -> ModelEntry:
    return _found(library.get(model_id), request, web)


def _group(request: Request, web: WebDep, library: LibraryDep, group_id: str) -> GroupEntry:
    return _found(library.get_group(group_id), request, web)


def _entry(request: Request, web: WebDep, library: LibraryDep, entry_id: str) -> ModelEntry | GroupEntry:
    """For routes that do the same below /models/{entry_id} and /groups/{entry_id}."""
    is_group = request.url.path.startswith("/groups/")
    return _found(library.get_group(entry_id) if is_group else library.get(entry_id), request, web)


def _entry_for_script(request: Request, library: LibraryForScriptDep, entry_id: str) -> ModelEntry | GroupEntry:
    entry = library.get_group(entry_id) if request.url.path.startswith("/groups/") else library.get(entry_id)
    if entry is None:
        raise PageInstead(JSONResponse({"error": "No longer exists."}, status_code=404))
    return entry


ModelDep = Annotated[ModelEntry, Depends(_model)]
GroupDep = Annotated[GroupEntry, Depends(_group)]
EntryDep = Annotated[ModelEntry | GroupEntry, Depends(_entry)]
EntryForScriptDep = Annotated[ModelEntry | GroupEntry, Depends(_entry_for_script)]
