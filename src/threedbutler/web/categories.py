"""Changing the category of a model or group, and renaming categories (specs/areas/categories.md)."""

from urllib.parse import urlencode

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from ..categories import RenameRefused, level_folder, relocate_level, relocation_status
from ..category_paths import PathRefused, describe_path, parse_levels
from ..moving import LEAVE_GROUP, MoveRefused, move_model, move_status, stays
from .addresses import category_filter, path_choices
from .context import LibraryDep, LibraryForScriptDep, Web, WebDep
from .grouping import after_leaving

router = APIRouter()


@router.get("/categories")
def categories_page(request: Request, web: WebDep, library: LibraryDep, was: str = "", now: str = ""):
    """DEP-23, DEP-24; DEP-26: with the change that was just saved, both paths joined with "/"."""
    old, new = (" / ".join(category_filter({"cat": path})) for path in (was, now))
    return web.render(request, "categories.html", library=library, entries=library.category_tree().levels(),
                      category_paths=path_choices(library), message=f"“{old}” is now “{new}”." if old and new else None)


async def change_category(web: Web, request: Request, entry, old_group=None):
    """DEP-16, DEP-19: move a model or a group (with its members, GRP-17) to the typed path; the
    answer gives the new path and the page to show, or the reason it was refused."""
    library = web.state.library()
    form = await request.form()
    new_path = str(form.get("new_path", ""))
    if old_group and stays(library.root, new_path, old_group.directory):  # Q-302: still in its group
        return JSONResponse({"path": entry.location, "url": entry.url})
    try:
        target = await run_in_threadpool(move_model, library.root, entry.directory, new_path)
    except MoveRefused as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    web.state.add(target)
    params = after_leaving(web, library, old_group, target)
    moved = web.state.library().get_group(entry.record.id) if entry.is_group else web.state.library().get(entry.record.id)
    url = entry.url + (f"?{urlencode(params)}" if params else "")
    return JSONResponse({"path": moved.location if moved else "", "url": url})


@router.post("/models/{model_id}/category")
async def model_category_post(request: Request, web: WebDep, library: LibraryForScriptDep, model_id: str):
    model = library.get(model_id)
    if model is None:
        return JSONResponse({"error": "The model no longer exists. Please rescan the library."}, status_code=404)
    return await change_category(web, request, model, library.group_of(model))


@router.post("/groups/{group_id}/category")
async def group_category_post(request: Request, web: WebDep, library: LibraryForScriptDep, group_id: str):
    group = library.get_group(group_id)
    if group is None:
        return JSONResponse({"error": "The group no longer exists. Please rescan the library."}, status_code=404)
    return await change_category(web, request, group)


@router.get("/categories/describe")
def category_describe(request: Request, web: WebDep, path: str = "", level: str = "", model: str = "", group: str = ""):
    """DEP-13: what a typed path will use and create, or why it would be refused; with level (its
    folders joined with "/"), what renaming or moving that level to the path will do, in a word (DEP-15)."""
    library, response = web.library_or_page(request)
    if response:
        return JSONResponse({"text": "", "error": "The library is not available."}, status_code=503)
    if model or group:  # DEP-16: moving a model or a group
        entry = library.get(model) if model else library.get_group(group)
        if entry is None:
            return JSONResponse({"text": "", "error": "No longer exists"})
        member_of = library.get_group(entry.group) if model and entry.group else None
        text, error = move_status(library.root, entry.directory, path,
                                  member_of.directory if member_of else None)
        warning = {"warning": True} if text == LEAVE_GROUP else {}  # TRL-11: shown in red
        return JSONResponse({"text": text, "error": error, **warning})
    if not level:
        text, error = describe_path(library.root, path)
        return JSONResponse({"text": text, "error": error})
    text, error = relocation_status(library.root, parse_levels(level), path)
    return JSONResponse({"text": text, "error": error})


@router.post("/categories/rename")
async def category_rename_post(request: Request, web: WebDep, library: LibraryForScriptDep):
    """DEP-14: saving the panel of the Categories page (DEP-08, DEP-09, CAT-05); the answer names the page
    with the old and the new path (DEP-26), or the reason it was refused."""
    form = await request.form()
    old_levels = category_filter(form)
    new_path = str(form.get("new_path", ""))
    try:
        old = level_folder(library.root, old_levels)
    except RenameRefused as exc:
        return JSONResponse({"error": str(exc)}, status_code=404)
    try:
        target = await run_in_threadpool(relocate_level, library.root, old_levels, parse_levels(new_path))
    except (RenameRefused, PathRefused) as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    if target == old:
        return JSONResponse({"url": "/categories"})
    for card in list(library.cards):  # the index is updated without a full rescan; a group with its members
        if card.directory.is_relative_to(old):
            web.state.add(target / card.directory.relative_to(old))
    library.moved(old, target)
    was, now = ("/".join(folder.relative_to(library.root).parts) for folder in (old, target))
    return JSONResponse({"url": "/categories?" + urlencode({"was": was, "now": now})})
