"""Changing one field in place, and renaming (specs/areas/editing-in-place.md)."""

from urllib.parse import urlencode

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, RedirectResponse
from starlette.concurrency import run_in_threadpool

from ..editing import (
    GROUP_FIELDS,
    MODEL_FIELDS,
    ConcurrentChange,
    InvalidSourceLinks,
    change_field,
    read_field,
)
from ..groups import noun, read_record
from ..library import Library
from ..renaming import RenameFailed, apply_rename, plan_rename
from ..sidecar import SidecarError
from ..text import one_line
from .context import Web, WebDep
from .record_errors import not_saved, reason

router = APIRouter()

CHANGED_ELSEWHERE = ("Changed elsewhere meanwhile (another tab or an edit by hand). Nothing was saved. Copy your "
                     "text, then cancel and open the field again.")


def field_entry(library: Library, kind: str, entry_id: str, field: str):
    """The model or group whose field may be edited in place, or None."""
    if kind == "models" and field in MODEL_FIELDS:
        return library.get(entry_id)
    return library.get_group(entry_id) if kind == "groups" and field in GROUP_FIELDS else None


def title_plan(entry, title: str, stamp: str):
    """INE-08: the record and the plan of its new title. Raises ValueError when no name is left (MOD-02) and
    ConcurrentChange (MOD-09)."""
    title = one_line(title)  # DET-05
    if read_field(entry.directory, "title")[1] != stamp:
        raise ConcurrentChange(entry.directory)
    record = read_record(entry.directory)
    if not title:
        raise ValueError(f"A {noun(record)} needs a title.")
    return record, plan_rename(entry.directory, record, title)


async def title_change(web: Web, entry, title: str, stamp: str):
    """Saved at once if no folder or file changes its name; otherwise the address of the preview (LIB-14a)."""
    try:
        record, plan = title_plan(entry, title, stamp)
    except ConcurrentChange:
        return JSONResponse({"error": CHANGED_ELSEWHERE}, status_code=409)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    except (OSError, SidecarError) as exc:
        return not_saved(entry.directory, exc)
    if one_line(title) == record.title:
        return JSONResponse({"saved": True})
    if plan.changes or plan.conflicts:
        query = urlencode({"title": one_line(title), "fingerprint": stamp})
        return JSONResponse({"preview": f"{entry.url}/rename?{query}"})
    try:
        web.state.add(await run_in_threadpool(apply_rename, plan, record))
    except RenameFailed as exc:
        return JSONResponse({"error": str(exc)}, status_code=500)
    return JSONResponse({"saved": True})


def rename_page(web: Web, request: Request, entry, title: str, stamp: str, status_code: int = 200, error: str | None = None):
    try:
        _, plan = title_plan(entry, title, stamp)
    except (ConcurrentChange, ValueError, OSError, SidecarError) as exc:
        plan, error, status_code = None, str(exc), 400
        if isinstance(exc, ConcurrentChange):
            error, status_code = CHANGED_ELSEWHERE, 409
        elif isinstance(exc, (OSError, SidecarError)):
            error, status_code = reason(entry.directory, exc), 500
        if request.method == "GET":
            status_code = 200  # shown in the dialog (page-dialog.js)
    return web.render(request, "rename.html", status_code=status_code, entry=entry, plan=plan, title=title,
                      fingerprint=stamp, error=error)


@router.get("/{kind}/{entry_id}/rename")
def rename_preview(request: Request, web: WebDep, kind: str, entry_id: str, title: str = "", fingerprint: str = ""):
    library, response = web.library_or_page(request)
    if response:
        return response
    entry = field_entry(library, kind, entry_id, "title")
    if entry is None:
        return web.render(request, "not_found.html", status_code=404)
    return rename_page(web, request, entry, title, fingerprint)


@router.post("/{kind}/{entry_id}/rename")
async def rename_entry(request: Request, web: WebDep, kind: str, entry_id: str):
    """INE-08: carries out exactly what the preview showed (SPEC-001 D-1)."""
    library, response = web.library_or_page(request)
    if response:
        return response
    entry = field_entry(library, kind, entry_id, "title")
    if entry is None:
        return web.render(request, "not_found.html", status_code=404)
    form = await request.form()
    title, stamp = str(form.get("title", "")), str(form.get("fingerprint", ""))
    try:
        record, plan = title_plan(entry, title, stamp)
    except (ConcurrentChange, ValueError, OSError, SidecarError):
        return rename_page(web, request, entry, title, stamp)
    if plan.conflicts or str(form.get("signature", "")) != plan.signature:
        return rename_page(web, request, entry, title, stamp)
    try:
        web.state.add(await run_in_threadpool(apply_rename, plan, record))
    except RenameFailed as exc:  # LIB-16, SPEC-001 D-5
        return rename_page(web, request, entry, title, stamp, 500, str(exc))
    return RedirectResponse(entry.url, status_code=303)


@router.get("/{kind}/{entry_id}/fields/{field}")
def field_value(request: Request, web: WebDep, kind: str, entry_id: str, field: str):
    library, response = web.library_or_page(request)
    if response:
        return JSONResponse({"error": "The library is not available."}, status_code=503)
    entry = field_entry(library, kind, entry_id, field)
    if entry is None:
        return JSONResponse({"error": "No longer exists."}, status_code=404)
    try:
        value, stamp = read_field(entry.directory, field)
    except (OSError, SidecarError) as exc:
        return JSONResponse({"error": f"The details could not be read: {reason(entry.directory, exc)}"}, status_code=500)
    return JSONResponse({"value": value, "fingerprint": stamp})


@router.post("/{kind}/{entry_id}/fields/{field}")
async def field_change(request: Request, web: WebDep, kind: str, entry_id: str, field: str):
    library, response = web.library_or_page(request)
    if response:
        return JSONResponse({"error": "The library is not available."}, status_code=503)
    entry = field_entry(library, kind, entry_id, field)
    if entry is None:
        return JSONResponse({"error": "No longer exists."}, status_code=404)
    form = await request.form()
    if field == "title":  # INE-08
        return await title_change(web, entry, str(form.get("value", "")), str(form.get("fingerprint", "")))
    try:
        change_field(entry.directory, str(form.get("fingerprint", "")), field, str(form.get("value", "")))
    except InvalidSourceLinks as exc:  # DET-05b
        return JSONResponse({"error": str(exc)}, status_code=400)
    except ConcurrentChange:  # MOD-09
        return JSONResponse({"error": CHANGED_ELSEWHERE}, status_code=409)
    except (OSError, SidecarError) as exc:
        return not_saved(entry.directory, exc)
    web.state.add(entry.directory)
    return JSONResponse({"saved": True})
