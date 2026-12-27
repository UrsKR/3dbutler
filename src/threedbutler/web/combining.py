"""Combining the models of a category level into one (specs/areas/sorting.md)."""

from pathlib import Path
from urllib.parse import urlencode

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse
from starlette.concurrency import run_in_threadpool

from ..categories import RenameRefused, level_folder
from ..combining import SINGLE, CombineRefused, ModelsChanged, combinable, combine
from ..combining import propose as propose_one
from ..library import Reason
from ..sidecar import SidecarError
from .context import Web, WebDep
from .sorting import questions_of, sort_page

router = APIRouter()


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


def to_combine(web: Web, request: Request, key: str):
    """(library, folder, asked, None) or the page to show instead."""
    library, response = web.library_or_page(request)
    if response:
        return None, None, False, response
    question = questions_of(library).get(key)
    if question and question.reason is Reason.MODELS:
        return library, question.path, True, None
    folder = level_to_combine(library, key.split("/")) if key else None
    if folder is None:
        return None, None, False, web.render(request, "not_found.html", status_code=404)
    return library, folder, False, None


def combine_page(web: Web, request: Request, library, key: str, folder: Path, asked: bool, status_code: int = 200,
                 error: str | None = None, chosen: dict | None = None):
    try:
        proposal = propose_one(library.root, folder)
    except (OSError, SidecarError, CombineRefused) as exc:
        text = f"The models in {folder.name} could not be read: {getattr(exc, 'strerror', None) or exc}. Nothing was changed."
        if asked:
            return sort_page(web, request, library, key, 409, text)
        web.state.fix_messages = [("warning", text)]
        return RedirectResponse("/", status_code=303)
    back = "/sort?" + urlencode({"at": key}, safe="/") if asked else "/?" + urlencode({"cat": key}, safe="/")
    return web.render(request, "combine.html", status_code=status_code, key=key, proposal=proposal,
                      record=proposal.record, chosen=chosen or {}, error=error, back=back)


@router.get("/combine")
def combine_get(request: Request, web: WebDep, path: str = ""):
    library, folder, asked, response = to_combine(web, request, path)
    return response or combine_page(web, request, library, path, folder, asked)


@router.post("/combine")
async def combine_post(request: Request, web: WebDep):
    form = await request.form()
    key = str(form.get("path", ""))
    library, folder, asked, response = to_combine(web, request, key)
    if response:
        if key and response.status_code == 404:  # it was possible when the page was opened
            web.state.rescan()
            name = key.rsplit("/", 1)[-1]
            web.state.fix_messages = [("warning", f"{name} can no longer be combined. Nothing was changed.")]
            return RedirectResponse("/", status_code=303)
        return response
    chosen = {detail: int(value) for detail in SINGLE if (value := str(form.get(detail, ""))).isdecimal()}
    try:
        record = await run_in_threadpool(combine, library.root, folder, chosen, str(form.get("stamp", "")))
    except ModelsChanged as exc:
        return combine_page(web, request, library, key, folder, asked, 409, f"{exc} Please check the new result.")
    except CombineRefused as exc:
        return combine_page(web, request, library, key, folder, asked, 400, str(exc), chosen)
    web.state.rescan()
    web.thumbnails.prune(web.thumbnail_ids())  # PRV-13
    if not asked:
        return RedirectResponse(f"/models/{record.id}", status_code=303)
    web.state.fix_messages = [("notice", f"{record.title} is one model now.")]
    return RedirectResponse("/sort?" + urlencode({"after": key}), status_code=303)
