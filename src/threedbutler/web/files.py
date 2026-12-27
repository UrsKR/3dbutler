"""Opening files, showing folders and choosing the thumbnail file (specs/areas/details.md, previews.md)."""

from urllib.parse import urlencode

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse
from starlette.concurrency import run_in_threadpool

from ..groups import read_group_record, write_group_record
from ..preview import can_be_thumbnail, preview_types_text, stored_picture
from ..sidecar import now_iso, read_sidecar, write_sidecar
from ..system import is_program_file
from .context import WebDep
from .details import details_page
from .groups import group_page

router = APIRouter()


@router.post("/groups/{group_id}/file-action")
async def group_file_action(request: Request, web: WebDep, group_id: str):
    """FIL-09, FIL-10 for groups: open a file of the group or a member; show the group folder."""
    group, response = web.group_or_page(request, group_id)
    if response:
        return response
    form = await request.form()
    action, name = str(form.get("action", "")), str(form.get("name", ""))
    if action == "reveal" and not name:
        target = group.directory
    elif action == "open" and name in {f.name for f in group.all_files}:
        if is_program_file(name):
            return group_page(web, request, group, 400, f"{name} is a program file and is not opened by 3D Butler.")
        target = group.directory / name
    else:
        return web.render(request, "not_found.html", status_code=404)
    try:
        await run_in_threadpool(web.opener.open if action == "open" else web.opener.reveal, target)
    except OSError as exc:
        what = "could not be opened" if action == "open" else "could not be opened in the file manager"
        return group_page(web, request, group, 500, f"{target.name} {what}: {exc.strerror or exc}")
    return RedirectResponse(f"/groups/{group_id}", status_code=303)


@router.post("/groups/{group_id}/thumbnail-file")
async def group_thumbnail_file(request: Request, web: WebDep, group_id: str):
    """GRP-14, DET-09 for groups: an STL, 3MF or OBJ or an image (SPEC-046 IMG-02) of the group or of a member;
    empty for the automatic choice."""
    group, response = web.group_or_page(request, group_id)
    if response:
        return response
    form = await request.form()
    name = str(form.get("name", ""))
    shown = str(form.get("shown", "")) or name
    gcode_picture_file = name.lower().endswith(".gcode") and stored_picture(group.directory / name)  # GCO-11
    if name and not ((can_be_thumbnail(name) or gcode_picture_file) and name in {f.name for f in group.all_files}):
        return group_page(web, request, group, 400,
                          f"{name} is not an {preview_types_text()} file or an image of this group.")
    try:
        record = read_group_record(group.directory)
        record.preview_file = name or None
        record.updated_at = now_iso()
        write_group_record(group.directory, record)
    except OSError as exc:
        return group_page(web, request, group, 500, f"The thumbnail file could not be saved: {exc.strerror or exc}",
                          preview=shown)
    web.state.add(group.directory)
    target = f"/groups/{group_id}" + (f"?{urlencode({'preview': shown})}" if shown else "")
    return RedirectResponse(target, status_code=303)


@router.post("/models/{model_id}/thumbnail-file")
async def choose_thumbnail_file(request: Request, web: WebDep, model_id: str):
    """DET-09, D-7: saved at once; only this field is written, read fresh from the sidecar."""
    library, response = web.library_or_page(request)
    if response:
        return response
    model = library.get(model_id)
    if model is None:
        return web.render(request, "not_found.html", status_code=404)
    form = await request.form()
    name = str(form.get("name", ""))
    shown = str(form.get("shown", "")) or name
    group = str(form.get("group", "type"))  # DET-18
    gcode_picture_file = name.lower().endswith(".gcode") and stored_picture(model.directory / name)  # GCO-10
    if name and not ((can_be_thumbnail(name) or gcode_picture_file) and name in {f.name for f in model.files}):
        return details_page(web, request, library, model, 400,
                            f"{name} is not an {preview_types_text()} file or an image of this model.", group)
    try:
        record = read_sidecar(model.directory)
        record.preview_file = name or None
        record.updated_at = now_iso()
        write_sidecar(model.directory, record)
    except OSError as exc:
        return details_page(web, request, library, model, 500,
                            f"The thumbnail file could not be saved: {exc.strerror or exc}", group, shown)
    web.state.add(model.directory)
    query = {"preview": shown} | ({"group": group} if group == "part" else {})
    return RedirectResponse(f"/models/{model_id}?{urlencode(query)}", status_code=303)


@router.post("/models/{model_id}/file-action")
async def file_action(request: Request, web: WebDep, model_id: str):
    library, response = web.library_or_page(request)
    if response:
        return response
    model = library.get(model_id)
    if model is None:
        return web.render(request, "not_found.html", status_code=404)
    form = await request.form()
    action, name = str(form.get("action", "")), str(form.get("name", ""))
    if action not in ("open", "reveal"):
        return details_page(web, request, library, model, 400, f"Unknown action {action!r}.")
    if action == "reveal" and name:  # FIL-09: the model directory only, no per-file show
        return details_page(web, request, library, model, 400, "Only the model folder can be shown in the file manager.")
    if name:
        names = {f.name for f in model.files}  # FIL-11: only files of the model
        if name not in names:
            return web.render(request, "not_found.html", status_code=404)
        target = model.directory / name
    elif action == "reveal":
        target = model.directory
    else:
        return web.render(request, "not_found.html", status_code=404)
    if action == "open" and is_program_file(name):
        return details_page(web, request, library, model, 400, f"{name} is a program file and is not opened by 3D Butler.")
    try:
        await run_in_threadpool(web.opener.open if action == "open" else web.opener.reveal, target)
    except OSError as exc:
        what = "could not be opened" if action == "open" else "could not be opened in the file manager"
        return details_page(web, request, library, model, 500, f"{target.name} {what}: {exc.strerror or exc}")
    return RedirectResponse(f"/models/{model_id}", status_code=303)
