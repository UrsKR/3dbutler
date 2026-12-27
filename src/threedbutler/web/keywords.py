"""The page "Keywords" and the keyword panel (specs/areas/keywords.md)."""

from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from ..editing import ConcurrentChange, change_keywords, fingerprint
from ..keywords import (
    KeywordChangeIncomplete,
    keyword_list,
    new_name,
    remove_keyword,
    rename_keyword,
)
from ..library import Library
from ..sidecar import SidecarError, read_sidecar
from ..text import plural
from .context import Web, WebDep
from .formats import timestamp
from .record_errors import not_saved, reason

router = APIRouter()


def keywords_answer(directory: Path, record, status_code: int = 200, message: str | None = None):
    body = {"keywords": record.keywords, "fingerprint": fingerprint(directory),
            "changed": timestamp(record.updated_at)}  # DET-02a: shown on the details page
    if message:
        body["message"] = message
    return JSONResponse(body, status_code=status_code)


@router.get("/models/{model_id}/keywords")
def model_keywords(request: Request, web: WebDep, model_id: str):
    """KWO-02: the stored keywords and the version they belong to (MOD-09); groups have none (KWO-04)."""
    library, response = web.library_or_page(request)
    if response:
        return response
    model = library.get(model_id)
    if model is None:
        return JSONResponse({"error": "No such model."}, status_code=404)
    try:
        return keywords_answer(model.directory, read_sidecar(model.directory))
    except (OSError, SidecarError) as exc:
        return JSONResponse({"error": f"The keywords could not be read: {reason(model.directory, exc)}"}, status_code=500)


@router.post("/models/{model_id}/keywords")
async def change_model_keywords(request: Request, web: WebDep, model_id: str):
    """KWO-01, KWO-02: add (comma-separated) or remove keywords, saved at once."""
    library, response = web.library_or_page(request)
    if response:
        return response
    model = library.get(model_id)
    if model is None:
        return JSONResponse({"error": "No such model."}, status_code=404)
    form = await request.form()
    try:
        record = change_keywords(model.directory, str(form.get("fingerprint", "")),
                                 add=str(form.get("add", "")).split(","), remove=str(form.get("remove", "")),
                                 known=[name for name, _ in library.keyword_counts()])
    except ConcurrentChange:  # MOD-09
        return keywords_answer(model.directory, read_sidecar(model.directory), 409,
                               "The keywords were changed elsewhere (another tab or an edit by hand). "
                               "Nothing was saved; these are the current keywords.")
    except (OSError, SidecarError) as exc:
        return not_saved(model.directory, exc)
    web.state.add(model.directory)
    return keywords_answer(model.directory, record)


def keywords_page(web: Web, request: Request, library: Library, status_code: int = 200,
                  message: str | None = None, error: str | None = None):
    return web.render(request, "keywords.html", status_code=status_code, entries=keyword_list(library),
                      message=message, error=error)


@router.get("/keywords")
def keywords_get(request: Request, web: WebDep):
    library, response = web.library_or_page(request)
    if response:
        return response
    return keywords_page(web, request, library)


async def change_keyword_everywhere(web: Web, request: Request, library: Library, change, done):
    """KEY-11: what was done, in how many models, and the models that could not be changed (Q-416)."""
    error = None
    try:
        report = done()  # before the change, while the library still has the other keyword
        changed = await run_in_threadpool(change)
    except ValueError as exc:
        return keywords_page(web, request, library, 400, error=str(exc))
    except KeywordChangeIncomplete as exc:
        changed, error = exc.changed, str(exc)
    for directory in changed:
        web.state.add(directory)
    message = f"{report} {plural(len(changed), 'model')}." if changed or not error else None
    return keywords_page(web, request, library, 500 if error else 200, message=message, error=error)


@router.post("/keywords/rename")
async def keywords_rename(request: Request, web: WebDep):
    library, response = web.library_or_page(request)
    if response:
        return response
    form = await request.form()
    old, new = str(form.get("old", "")), str(form.get("new", ""))
    return await change_keyword_everywhere(web,
        request, library, lambda: rename_keyword(library, old, new),
        lambda: f"Renamed “{old}” to “{new_name(library, old, new)}” in")


@router.post("/keywords/remove")
async def keywords_remove(request: Request, web: WebDep):
    """SPEC-007 KEY-10; the confirmation is asked on the page (confirm.js)."""
    library, response = web.library_or_page(request)
    if response:
        return response
    form = await request.form()
    name = " ".join(str(form.get("name", "")).split())
    return await change_keyword_everywhere(web, request, library, lambda: remove_keyword(library, name),
                                           lambda: f"Removed “{name}” from")
