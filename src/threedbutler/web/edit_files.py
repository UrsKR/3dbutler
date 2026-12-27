"""The page "Edit files": part names, adding and deleting files (specs/areas/editing-in-place.md)."""

from urllib.parse import urlencode

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse
from starlette.concurrency import run_in_threadpool

from ..deleting import DeleteFailed, delete_file, remove_if_empty
from ..editing import ConcurrentChange, change_part_names, read_field
from ..files import add_files, left_out
from ..folder_fixes import plan_member_folders
from ..groups import forget_member
from ..importer import UploadedFile
from ..library import is_record_name
from ..parts import (
    InvalidPartNames,
    PartChanges,
    is_single_part,
    missing_part_names,
    part_names,
    rename_note,
    rule_zero_note,
    sorted_files,
)
from ..subfolders import in_sub_folder
from ..tidying import plan_tidy, tidy_offered
from .context import EntryDep, LibraryDep, Web, WebDep

router = APIRouter()


def edit_page(web: Web, request: Request, entry, status_code: int = 200, error: str | None = None, *,
              changes: PartChanges | None = None, stamp: str | None = None, part_problems: dict | None = None,
              conflict: bool = False):
    """Part names and files of a model, or a group's own files (GRP-16); changes and stamp: what the user sent,
    shown again (DET-05)."""
    record, files = entry.record, sorted_files(entry.files)
    parts = part_names(record.file_info)
    if changes:
        parts |= changes.names
    if entry.is_group:
        single = False
        kind = {"rule_zero": rule_zero_note(*missing_part_names(files, parts), entry.title, "group"),
                "member_folders": bool(plan_member_folders(entry.directory))}  # SPEC-043 OWN-01
    else:
        single = is_single_part(files)  # PRT-11, SPEC-027 D-6
        kind = {"rule_zero": rename_note(files, parts, entry.title),
                "sub_folders": any(in_sub_folder(f.name) for f in files)}  # SPEC-059 SUB-06
    left_out_files = request.query_params.getlist("left_out")  # FIL-05a: those of 3D Butler itself apart
    return web.render(request, "edit_files.html", status_code=status_code, entry=entry, noun=record.NOUN, files=files,
                      left_out=[n for n in left_out_files if not is_record_name(n)],
                      left_out_records=[n for n in left_out_files if is_record_name(n)],
                      values={"parts": parts}, typed=changes is not None,
                      fingerprint=stamp or read_field(entry.directory, "title")[1], error=error, conflict=conflict,
                      part_files=[] if single else files, single=single, part_problems=part_problems or {},
                      tidy=tidy_offered(files, record, plan_tidy(entry.directory, record)), **kind)  # TDY-01


@router.get("/models/{entry_id}/edit")
@router.get("/groups/{entry_id}/edit")
def edit_get(request: Request, web: WebDep, entry: EntryDep):
    return edit_page(web, request, entry)


@router.post("/models/{entry_id}/edit")
@router.post("/groups/{entry_id}/edit")
async def edit_post(request: Request, web: WebDep, entry: EntryDep):
    """Saves the part names."""
    if not entry.is_group and is_single_part(entry.files):  # PRT-11, SPEC-027 D-6: part names stay as stored
        return RedirectResponse(entry.url, status_code=303)
    form = await request.form()
    stamp = str(form.get("fingerprint", ""))
    changes = PartChanges(  # SPEC-027 D-1
        [f.name for f in entry.files],
        dict(zip((str(v) for v in form.getlist("part_file")), (str(v) for v in form.getlist("part_name")),
                 strict=False)))
    try:
        change_part_names(entry.directory, stamp, changes)
    except InvalidPartNames as exc:  # PRT-09, SPEC-027 D-3
        return edit_page(web, request, entry, 400, str(exc), changes=changes, stamp=stamp, part_problems=exc.problems)
    except ConcurrentChange:  # MOD-09
        return edit_page(web, request, entry, 409,
                         f"This {entry.record.NOUN} was changed elsewhere since you opened this page (another tab or "
                         "an edit by hand). Nothing was saved.", changes=changes, stamp=stamp, conflict=True)
    web.state.add(entry.directory)
    return RedirectResponse(entry.url, status_code=303)


@router.post("/models/{entry_id}/files")
@router.post("/groups/{entry_id}/files")
async def add_files_post(request: Request, web: WebDep, entry: EntryDep):
    """FIL-05, GRP-16: files of the model, or of the group itself and never of a member. Back to "Edit files", which
    names the files that were left out (Q-409)."""
    form = await request.form()
    selected = [f for f in form.getlist("files") if hasattr(f, "filename") and f.filename]
    if not selected:
        return edit_page(web, request, entry, 400, "Please choose at least one file to add.")
    try:
        await run_in_threadpool(add_files, entry.directory, [UploadedFile(f.filename, f.file) for f in selected])
    except OSError as exc:
        return edit_page(web, request, entry, 500, f"The files could not be added: {exc.strerror or exc}")
    finally:
        for upload in selected:
            await upload.close()
    web.state.add(entry.directory)
    names = left_out(f.filename for f in selected)
    query = f"?{urlencode({'left_out': names}, doseq=True)}" if names else ""
    return RedirectResponse(f"{entry.url}/edit{query}", status_code=303)


@router.post("/models/{entry_id}/delete-file")
@router.post("/groups/{entry_id}/delete-file")
async def delete_file_post(request: Request, web: WebDep, library: LibraryDep, entry: EntryDep):
    """A file of the model or one of the group's own (GRP-16)."""
    form = await request.form()
    name = str(form.get("name", ""))
    try:
        await run_in_threadpool(delete_file, entry.directory, name)
    except DeleteFailed as exc:
        web.state.add(entry.directory)  # the record may be unchanged, the file list not
        fresh = library.get_group(entry.id) if entry.is_group else library.get(entry.id)
        return edit_page(web, request, fresh, 400, str(exc))
    if entry.is_group and not entry.members and remove_if_empty(library.root, entry.directory):  # GRP-26
        web.state.remove_group(entry.id)
        return RedirectResponse("/?" + urlencode({"group_removed": entry.title}), status_code=303)
    web.state.add(entry.directory)
    group = library.group_of(entry)
    if group:
        forget_member(group.directory, entry.directory.name, name)  # MEM-07 (Q-415)
        web.state.add(group.directory)
    return RedirectResponse(f"{entry.url}/edit", status_code=303)
