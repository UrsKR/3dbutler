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
from .context import LibraryDep, ModelDep, Web, WebDep

router = APIRouter()


def group_choices(library: Library, exclude: str | None = None) -> list[tuple[str, str]]:
    """SPEC-035 MEM-02, MEM-04: the groups to choose from, e.g. ("<id>", "Shelf (Home / Slatwall)")."""
    return [(g.record.id, f"{g.record.title} ({g.location or 'Uncategorized'})")
            for g in library.groups if g.record.id != exclude]


def grouping_page(web: Web, request: Request, library: Library, model, values: dict, status_code: int = 200,
                  error: str | None = None):
    """SPEC-048 DEP-17: the group targets of a model (SPEC-035 MEM-01 to MEM-03, MEM-08); its category is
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
        if values["target"] == "new-group":  # SPEC-035 MEM-01; for a member next to its group (Q-135)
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
