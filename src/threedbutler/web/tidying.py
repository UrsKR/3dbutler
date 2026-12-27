"""Tidying file names (specs/areas/file-names.md)."""

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse
from starlette.concurrency import run_in_threadpool

from ..groups import read_own_record, read_record
from ..renaming import RenameFailed, apply_rename
from ..tidying import plan_tidy, plan_tidy_file
from .context import EntryDep, LibraryDep, Web, WebDep
from .entry_page import entry_page

router = APIRouter()


def tidy_page(web: Web, request: Request, entry, plan, status_code: int = 200, error: str | None = None):
    """SPEC-034 D-3; for a model or a group (GRP-16)."""
    return web.render(request, "tidy.html", status_code=status_code, model=entry, plan=plan, error=error,
                      base=entry.url)


@router.get("/models/{entry_id}/tidy")
@router.get("/groups/{entry_id}/tidy")
def tidy_get(request: Request, web: WebDep, entry: EntryDep):
    return tidy_page(web, request, entry, plan_tidy(entry.directory, read_own_record(entry)))


@router.post("/models/{entry_id}/tidy")
@router.post("/groups/{entry_id}/tidy")
async def tidy_post(request: Request, web: WebDep, entry: EntryDep):
    form = await request.form()
    record = read_own_record(entry)
    plan = plan_tidy(entry.directory, record)
    if plan.conflicts:
        return tidy_page(web, request, entry, plan, 400)
    if str(form.get("signature", "")) != plan.signature:  # TDY-03: only what the user saw
        return tidy_page(web, request, entry, plan, 409, "The files have changed since the names were shown. "
                                                         "Please check the new names.")
    try:
        directory = await run_in_threadpool(apply_rename, plan, record)
    except RenameFailed as exc:  # LIB-16
        return tidy_page(web, request, entry, plan, 500, str(exc))
    web.state.add(directory)
    return RedirectResponse(entry.url, status_code=303)


@router.post("/models/{entry_id}/tidy-file")
@router.post("/groups/{entry_id}/tidy-file")
async def tidy_file(request: Request, web: WebDep, library: LibraryDep, entry: EntryDep):
    """TDY-04, TDY-05: "Tidy name" in the row of a file of a model or of a group itself (GRP-16)."""
    def refused(status_code: int, error: str):
        return entry_page(web, request, library, entry, status_code, error)

    form = await request.form()
    name, new_name = str(form.get("name", "")), str(form.get("new_name", ""))
    record = read_record(entry.directory)
    plan = plan_tidy_file(entry.directory, record, name)
    if plan is None:
        return web.render(request, "not_found.html", status_code=404)
    if plan.files[0].new != new_name:  # TDY-05: only the name the user confirmed
        return refused(409, f"The tidy name of {name} has changed to “{plan.files[0].new}”. Please try again.")
    if plan.conflicts:
        return refused(400, " ".join(plan.conflicts))
    try:
        await run_in_threadpool(apply_rename, plan, record)
    except RenameFailed as exc:
        return refused(500, str(exc).replace(f"The {plan.noun} could not be renamed", f"{name} could not be renamed"))
    web.state.add(entry.directory)
    return RedirectResponse(entry.url, status_code=303)
