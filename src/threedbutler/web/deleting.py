"""Deleting models and groups (specs/areas/library.md)."""

from urllib.parse import urlencode

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse
from starlette.concurrency import run_in_threadpool

from ..deleting import (
    DeleteFailed,
    delete_group,
    delete_model,
    forget_model,
    not_shown,
    remove_if_empty,
)
from ..groups import forget_member
from ..library import LibraryNotFound
from ..settings import SettingsError
from .context import Web, WebDep

router = APIRouter()


def group_delete_page(web: Web, request: Request, group, status_code: int = 200, error: str | None = None):
    members = [m.directory for m in group.member_models]
    hidden, others = not_shown(group.directory, len(group.all_files), members)  # TRS-02
    return web.render(request, "delete_group.html", status_code=status_code, group=group, error=error,
                      not_shown=hidden, others=others)


@router.get("/groups/{group_id}/delete")
def group_delete_get(request: Request, web: WebDep, group_id: str):
    group, response = web.group_or_page(request, group_id)
    if response:
        return response
    return group_delete_page(web, request, group)


@router.post("/groups/{group_id}/delete")
async def group_delete_post(request: Request, web: WebDep, group_id: str):
    """GRP-18: the group folder with all members, after confirmation."""
    group, response = web.group_or_page(request, group_id)
    if response:
        return response
    form = await request.form()
    if str(form.get("confirm", "")) != "yes":
        return group_delete_page(web, request, group, 400, "Please confirm the deletion.")
    try:
        await run_in_threadpool(delete_group, web.state.library().root, group.directory)
    except DeleteFailed as exc:  # TRS-04
        web.state.rescan()
        return group_delete_page(web, request, group, 500, str(exc))
    web.state.remove_group(group_id)
    try:  # PRV-13
        web.thumbnails.prune(web.thumbnail_ids())
    except (LibraryNotFound, SettingsError, OSError):
        pass
    return RedirectResponse("/?" + urlencode({"deleted": group.record.title}), status_code=303)


def delete_page(web: Web, request: Request, model, status_code: int = 200, error: str | None = None):
    hidden, others = not_shown(model.directory, len(model.files))  # TRS-02
    return web.render(request, "delete_model.html", status_code=status_code, model=model, error=error,
                      not_shown=hidden, others=others)


@router.get("/models/{model_id}/delete")
def delete_get(request: Request, web: WebDep, model_id: str):
    library, response = web.library_or_page(request)
    if response:
        return response
    model = library.get(model_id)
    if model is None:
        return web.render(request, "not_found.html", status_code=404)
    return delete_page(web, request, model)


@router.post("/models/{model_id}/delete")
async def delete_post(request: Request, web: WebDep, model_id: str):
    library, response = web.library_or_page(request)
    if response:
        return response
    model = library.get(model_id)
    if model is None:
        return web.render(request, "not_found.html", status_code=404)
    form = await request.form()
    choice = str(form.get("choice", ""))
    if choice not in ("all", "forget"):
        return delete_page(web, request, model, 400, "Please choose what to delete.")
    try:
        if choice == "forget":  # SPEC-061 DLG-13
            await run_in_threadpool(forget_model, model.directory)
        else:
            await run_in_threadpool(delete_model, library.root, model.directory)
    except DeleteFailed as exc:  # TRS-04
        web.state.rescan()
        return delete_page(web, request, model, 500, str(exc))
    group = library.get_group(model.group) if model.group else None
    if group:
        forget_member(group.directory, model.directory.name)  # MEM-07 (Q-413)
    if choice == "all":
        web.state.remove(model_id)
        if group:
            web.state.add(group.directory)
    else:
        web.state.rescan()  # the settings list it now
        library = web.state.library()
    key = "deleted" if choice == "all" else "forgotten"
    params = {key: model.record.title}
    group = library.get_group(model.group) if model.group else None
    if group and not group.members:  # SPEC-014 GRP-26: the last member is gone
        if remove_if_empty(library.root, group.directory):
            web.state.remove_group(group.record.id)
            params["group_removed"] = group.record.title
        else:
            web.state.rescan()  # reported as "Group without members"
    try:  # TRS-02b, PRV-13
        web.thumbnails.prune(web.thumbnail_ids())
    except (LibraryNotFound, SettingsError, OSError):
        pass
    return RedirectResponse("/?" + urlencode(params), status_code=303)
