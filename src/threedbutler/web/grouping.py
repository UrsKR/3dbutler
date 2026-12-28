"""Moving a model into or out of a group (specs/areas/groups.md)."""

from pathlib import Path
from urllib.parse import urlencode

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse
from starlette.concurrency import run_in_threadpool

from ..deleting import remove_if_empty
from ..groups import forget_member, read_group_record
from ..library import Library
from ..moving import MoveRefused, move_into_group, start_group
from .context import GroupDep, LibraryDep, ModelDep, Web, WebDep

router = APIRouter()


def group_choices(library: Library, exclude: str | None = None) -> list[tuple[str, str]]:
    """MEM-02, DLG-23: the groups to choose from, e.g. ("<id>", "Shelf (Home / Slatwall)")."""
    return [(g.record.id, f"{g.record.title} ({g.location or 'Uncategorized'})")
            for g in library.groups if g.record.id != exclude]


def grouping_page(web: Web, request: Request, library: Library, model, values: dict, status_code: int = 200,
                  error: str | None = None):
    """MEM-08: the group targets of a model (MEM-01 to MEM-03); its category is
    changed in place (DEP-16)."""
    values = {"target": "", "group": "", "group_title": model.title, **values}
    return web.render(request, "group_model.html", status_code=status_code, model=model, values=values, error=error,
                      base=model.url, groups=group_choices(library, model.group),  # MEM-06: no group in a group
                      member_of=library.group_of(model))  # MEM-03


def after_leaving(web: Web, library: Library, old_group, target: Path) -> dict:
    """MEM-03, MEM-07, GRP-26: a member that left its group; the group is removed when it has no members left.
    Returns the parameters for the page that follows."""
    params = {}
    if old_group and target.parent != old_group.directory:
        forget_member(old_group.directory, target.name)  # MEM-07
        if not old_group.members:  # GRP-26
            if remove_if_empty(library.root, old_group.directory):
                web.state.remove_group(old_group.record.id)
                params["group_removed"] = old_group.record.title
            else:
                web.state.rescan()  # reported as "Group without members"
        else:
            web.state.add(old_group.directory)
    return params


def outside_groups(library: Library, text: str = "") -> list:
    """MEM-11: the models that are in no group, found as on the overview."""
    return [entry for entry in library.search(text) if not entry.is_group]


def library_page(web: Web, request: Request, library: Library, group, text: str, chosen: str = "",
                 status_code: int = 200, error: str | None = None):
    return web.render(request, "add_from_library.html", status_code=status_code, group=group, url=f"{group.url}/add",
                      models=outside_groups(library, text), text=text, chosen=chosen, error=error)


@router.get("/groups/{group_id}/add")
def add_to_group(request: Request, web: WebDep, library: LibraryDep, group: GroupDep):
    """MEM-09: a model of the library or a new one."""
    return web.render(request, "add_to_group.html", group=group, url=f"{group.url}/add",
                      available=bool(outside_groups(library)))


@router.get("/groups/{group_id}/add/library")
def add_from_library(request: Request, web: WebDep, library: LibraryDep, group: GroupDep, q: str = ""):
    return library_page(web, request, library, group, q)


@router.post("/groups/{group_id}/add/library")
async def add_from_library_post(request: Request, web: WebDep, library: LibraryDep, group: GroupDep):
    """MEM-13."""
    form = await request.form()
    text, chosen = str(form.get("q", "")), str(form.get("model", ""))
    model = library.get(chosen)
    try:
        if model is None or model.group:
            raise MoveRefused("Please choose one of the models.")
        target = await run_in_threadpool(move_into_group, library.root, model.directory, group.directory)
    except MoveRefused as exc:
        return library_page(web, request, library, group, text, chosen, 400, str(exc))
    web.state.add(target)
    return RedirectResponse(group.url, status_code=303)  # MEM-14


@router.get("/models/{model_id}/group")
def grouping_get(request: Request, web: WebDep, library: LibraryDep, model: ModelDep):
    return grouping_page(web, request, library, model, {})


@router.post("/models/{model_id}/group")
async def grouping_post(request: Request, web: WebDep, library: LibraryDep, model: ModelDep):
    form = await request.form()
    values = {name: str(form.get(name, "")) for name in ("target", "group", "group_title")}
    old_group = library.group_of(model)
    try:
        new_group = None
        if values["target"] == "new-group":  # MEM-01; for a member next to its group (Q-135)
            new_group = await run_in_threadpool(start_group, library.root, model.directory, values["group_title"])
            target = new_group / model.directory.name
        elif values["target"] == "group":  # MEM-02, MEM-03
            group = library.get_group(values["group"])
            if group is None:
                raise MoveRefused("Please choose one of the groups.")
            target = await run_in_threadpool(move_into_group, library.root, model.directory, group.directory)
        else:
            raise MoveRefused("Please choose where the model goes.")
    except (MoveRefused, ValueError) as exc:
        return grouping_page(web, request, library, model, values, 400, str(exc))
    web.state.add(new_group or target)
    params = after_leaving(web, library, old_group, target)
    page = f"/groups/{read_group_record(new_group).id}" if new_group else f"/models/{model.id}"
    return RedirectResponse(page + (f"?{urlencode(params)}" if params else ""), status_code=303)
