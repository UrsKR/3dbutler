"""The library guide, the page guide and "What's new" (specs/areas/guidance.md)."""

from dataclasses import replace

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse, Response

from .. import __version__, sample
from ..groups import noun
from ..releases import load_releases
from ..settings import SettingsError, save_settings
from .addresses import local_target
from .context import Web, WebDep

router = APIRouter()


def guide_context(library, came_from: str) -> dict:
    """SPEC-052 GDE-07: whether the library has the sample model; GDE-14: the page
    its link opens."""
    found = library.get(sample.ID)
    came_from = (library.get(came_from) or library.get_group(came_from))  # GDE-16
    shown = came_from or found or (library.models[0] if library.models else None)  # by title
    return {"sample_there": found is not None, "example": f"{shown.url}?explain=page" if shown else None,
            "example_label": f"Back to the {noun(shown.record)}" if came_from else "Show me a model"}


def note_seen(web: Web, name: str) -> Response:
    try:
        save_settings(web.state.config_dir, replace(web.state.settings(), **{name: True}))
    except (SettingsError, OSError):
        pass
    return Response(status_code=204)


@router.post("/library-guide/seen")
def library_guide_seen(web: WebDep):
    """GDE-01: sent by page-guide.js when the box was shown by itself."""
    return note_seen(web, "guide_seen")


@router.post("/page-guide/seen")
def page_guide_seen(web: WebDep):
    """GDE-15: the same on the page of a model."""
    return note_seen(web, "page_guide_seen")


@router.post("/whats-new/seen")
async def whats_new_seen(request: Request, web: WebDep):
    """NEW-02: closing the dialog stores the running version; back to the page it was shown on."""
    form = await request.form()
    try:
        save_settings(web.state.config_dir, replace(web.state.settings(), last_seen_version=__version__))
    except (SettingsError, OSError):
        pass
    return RedirectResponse(local_target(str(form.get("next", ""))), status_code=303)


@router.get("/whats-new")
def whats_new_page(request: Request, web: WebDep):
    """NEW-06: the history, newest first; only versions with a description (user, 2026-12-23)."""
    described = [r for r in load_releases() if r.paragraphs or r.items]
    return web.render(request, "whats_new.html", releases=described, whats_new=[])
