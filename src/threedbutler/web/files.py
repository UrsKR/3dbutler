"""Opening files, showing folders and choosing the thumbnail file (specs/areas/details.md, previews.md)."""

from urllib.parse import urlencode

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse
from starlette.concurrency import run_in_threadpool

from ..groups import read_record, write_record
from ..preview import can_be_thumbnail, preview_types_text, stored_picture
from ..sidecar import now_iso
from ..system import is_program_file
from .context import EntryDep, LibraryDep, WebDep
from .entry_page import entry_page

router = APIRouter()


@router.post("/models/{entry_id}/file-action")
@router.post("/groups/{entry_id}/file-action")
async def file_action(request: Request, web: WebDep, library: LibraryDep, entry: EntryDep):
    """FIL-09 to FIL-11: open a file of the model, or of the group or a member; show the folder."""
    def refused(status_code: int, error: str):
        return entry_page(web, request, library, entry, status_code, error)

    form = await request.form()
    action, name = str(form.get("action", "")), str(form.get("name", ""))
    if not entry.is_group and action not in ("open", "reveal"):
        return refused(400, f"Unknown action {action!r}.")
    if not entry.is_group and action == "reveal" and name:  # FIL-09: the folder only, no per-file show
        return refused(400, "Only the model folder can be shown in the file manager.")
    if action == "reveal" and not name:
        target = entry.directory
    elif action == "open" and name in {f.name for f in entry.all_files}:  # FIL-11
        if is_program_file(name):
            return refused(400, f"{name} is a program file and is not opened by 3D Butler.")
        target = entry.directory / name
    else:
        return web.render(request, "not_found.html", status_code=404)
    try:
        await run_in_threadpool(web.opener.open if action == "open" else web.opener.reveal, target)
    except OSError as exc:
        what = "could not be opened" if action == "open" else "could not be opened in the file manager"
        return refused(500, f"{target.name} {what}: {exc.strerror or exc}")
    return RedirectResponse(entry.url, status_code=303)


@router.post("/models/{entry_id}/thumbnail-file")
@router.post("/groups/{entry_id}/thumbnail-file")
async def choose_thumbnail_file(request: Request, web: WebDep, library: LibraryDep, entry: EntryDep):
    """DET-09, GRP-14: an STL, 3MF or OBJ or an image of the model, or of the group or a member;
    empty for the automatic choice. Saved at once; only this field is written, read fresh from the record (DET-09, MOD-09)."""
    form = await request.form()
    name = str(form.get("name", ""))
    shown = str(form.get("shown", "")) or name
    grouping = str(form.get("group", "type"))  # DET-18: how the files of a model are grouped
    known = name in {f.name for f in entry.all_files}  # nothing else is read
    gcode_picture_file = known and name.lower().endswith(".gcode") and stored_picture(entry.directory / name)  # DET-09
    if name and not (known and (can_be_thumbnail(name) or gcode_picture_file)):
        return entry_page(web, request, library, entry, 400, f"{name} is not an {preview_types_text()} file or an "
                                                             f"image of this {entry.record.NOUN}.", grouping=grouping)
    try:
        record = read_record(entry.directory)
        record.preview_file = name or None
        record.updated_at = now_iso()
        write_record(entry.directory, record)
    except OSError as exc:
        return entry_page(web, request, library, entry, 500,
                          f"The thumbnail file could not be saved: {exc.strerror or exc}", shown, grouping)
    web.state.add(entry.directory)
    if entry.is_group:
        query = {"preview": shown} if shown else {}
    else:
        query = {"preview": shown} | ({"group": grouping} if grouping == "part" else {})
    return RedirectResponse(entry.url + (f"?{urlencode(query)}" if query else ""), status_code=303)
