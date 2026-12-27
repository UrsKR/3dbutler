"""What all pages share: the library, the settings, the templates and the parts of the platform."""

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

from .. import __version__
from ..library import LibraryNotFound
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
    thumbnails: ThumbnailCache  # LIB-09, SPEC-009 D-1
    picker: PathPicker  # ADR-0002
    opener: Opener  # FIL-09, FIL-10
    packaged: bool  # SPEC-038 APP-03: the downloaded application has no launcher to create
    instance: str  # SPEC-016 LCH-14: tells a restarted 3D Butler from one out of reach

    def thumbnail_ids(self) -> list[str]:
        """PRV-13: models and groups have thumbnails."""
        library = self.state.library()
        return [m.record.id for m in library.models] + [g.record.id for g in library.groups]

    def system_cursor(self) -> bool:
        """SPEC-063 INE-15."""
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
        """SPEC-055 NEW-01, NEW-04: the releases since the last one the user saw; none without settings."""
        try:
            return releases_since(self.state.settings().last_seen_version, __version__)
        except SettingsError:
            return []

    def guide_due(self, name: str) -> bool:
        """SPEC-052 GDE-01, GDE-15: guide_seen or page_guide_seen."""
        try:
            return not getattr(self.state.settings(), name)
        except SettingsError:
            return False

    def render(self, request: Request, name: str, status_code: int = 200, **context):
        context.setdefault("appearance", self.appearance())  # APP-06: rendered on the server
        context.setdefault("system_cursor", self.system_cursor())
        context.setdefault("whats_new", self.whats_new())
        if request.query_params.get("rescanned") and self.state.last_rescan:  # SPEC-004 ADD-07, ADD-09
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

    def group_or_page(self, request: Request, group_id: str):
        """Returns (group, None) or (None, response) for a missing library or group."""
        library, response = self.library_or_page(request)
        if response:
            return None, response
        group = library.get_group(group_id)
        if group is None:
            return None, self.render(request, "not_found.html", status_code=404)
        return group, None


async def _web_of(request: Request) -> Web:
    return request.app.state.web


WebDep = Annotated[Web, Depends(_web_of)]
