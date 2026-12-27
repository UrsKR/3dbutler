"""Tidying file names (specs/areas/file-names.md)."""

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse
from starlette.concurrency import run_in_threadpool

from ..groups import read_group_record, read_record
from ..renaming import RenameFailed, apply_rename
from ..sidecar import read_sidecar
from ..tidying import plan_tidy, plan_tidy_file
from .context import Web, WebDep
from .details import details_page
from .groups import group_page

router = APIRouter()


@router.get("/groups/{group_id}/tidy")
def group_tidy_get(request: Request, web: WebDep, group_id: str):
    group, response = web.group_or_page(request, group_id)
    if response:
        return response
    return tidy_page(web, request, group, plan_tidy(group.directory, read_group_record(group.directory)))


@router.post("/groups/{group_id}/tidy")
async def group_tidy_post(request: Request, web: WebDep, group_id: str):
    group, response = web.group_or_page(request, group_id)
    if response:
        return response
    form = await request.form()
    record = read_group_record(group.directory)
    plan = plan_tidy(group.directory, record)
    if plan.conflicts:
        return tidy_page(web, request, group, plan, 400)
    if str(form.get("signature", "")) != plan.signature:
        return tidy_page(web, request, group, plan, 409, "The files have changed since the names were shown. "
                                                     "Please check the new names.")
    try:
        directory = await run_in_threadpool(apply_rename, plan, record)
    except RenameFailed as exc:
        return tidy_page(web, request, group, plan, 500, str(exc))
    web.state.add(directory)
    return RedirectResponse(f"/groups/{group_id}", status_code=303)


@router.post("/groups/{group_id}/tidy-file")
async def group_tidy_file(request: Request, web: WebDep, group_id: str):
    group, response = web.group_or_page(request, group_id)
    if response:
        return response
    return await tidy_one_file(web, request, group, lambda *args: group_page(web, request, group, *args))


def tidy_page(web: Web, request: Request, entry, plan, status_code: int = 200, error: str | None = None):
    """SPEC-034 D-3; for a model or a group (GRP-16)."""
    return web.render(request, "tidy.html", status_code=status_code, model=entry, plan=plan, error=error,
                      base=entry.url)


async def tidy_one_file(web: Web, request: Request, entry, page):
    """TDY-04, TDY-05: "Tidy name" in the row of a file of a model or of a group itself (GRP-16); page shows the
    entry's page with a status and an error."""
    form = await request.form()
    name, new_name = str(form.get("name", "")), str(form.get("new_name", ""))
    record = read_record(entry.directory)
    plan = plan_tidy_file(entry.directory, record, name)
    if plan is None:
        return web.render(request, "not_found.html", status_code=404)
    if plan.files[0].new != new_name:  # TDY-05: only the name the user confirmed
        return page(409, f"The tidy name of {name} has changed to “{plan.files[0].new}”. Please try again.")
    if plan.conflicts:
        return page(400, " ".join(plan.conflicts))
    try:
        await run_in_threadpool(apply_rename, plan, record)
    except RenameFailed as exc:
        return page(500, str(exc).replace(f"The {plan.noun} could not be renamed", f"{name} could not be renamed"))
    web.state.add(entry.directory)
    return RedirectResponse(entry.url, status_code=303)


@router.get("/models/{model_id}/tidy")
def tidy_get(request: Request, web: WebDep, model_id: str):
    library, response = web.library_or_page(request)
    if response:
        return response
    model = library.get(model_id)
    if model is None:
        return web.render(request, "not_found.html", status_code=404)
    return tidy_page(web, request, model, plan_tidy(model.directory, read_sidecar(model.directory)))


@router.post("/models/{model_id}/tidy")
async def tidy_post(request: Request, web: WebDep, model_id: str):
    library, response = web.library_or_page(request)
    if response:
        return response
    model = library.get(model_id)
    if model is None:
        return web.render(request, "not_found.html", status_code=404)
    form = await request.form()
    record = read_sidecar(model.directory)
    plan = plan_tidy(model.directory, record)
    if plan.conflicts:
        return tidy_page(web, request, model, plan, 400)
    if str(form.get("signature", "")) != plan.signature:  # TDY-03: only what the user saw
        return tidy_page(web, request, model, plan, 409, "The files have changed since the names were shown. "
                                                     "Please check the new names.")
    try:
        directory = await run_in_threadpool(apply_rename, plan, record)
    except RenameFailed as exc:  # LIB-16
        return tidy_page(web, request, model, plan, 500, str(exc))
    web.state.add(directory)
    return RedirectResponse(f"/models/{model_id}", status_code=303)


@router.post("/models/{model_id}/tidy-file")
async def tidy_file(request: Request, web: WebDep, model_id: str):
    library, response = web.library_or_page(request)
    if response:
        return response
    model = library.get(model_id)
    if model is None:
        return web.render(request, "not_found.html", status_code=404)
    return await tidy_one_file(web, request, model, lambda *args: details_page(web, request, library, model, *args))
