"""Part names, adding and deleting files in the file table of a model or group (specs/areas/details.md). Only edit.js asks here."""

from urllib.parse import urlencode

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from ..deleting import DeleteFailed, delete_file, remove_if_empty
from ..editing import ConcurrentChange, change_part_names, read_field
from ..files import add_files, left_out
from ..groups import forget_member, read_record
from ..ignoring import is_record_name
from ..importer import UploadedFile
from ..parts import (
    InvalidPartNames,
    PartChanges,
    follows_part_names,
    is_single_part,
    missing_part_names,
    naming_note,
    part_names,
    rename_note,
    sorted_files,
)
from ..sidecar import SidecarError
from ..subfolders import in_sub_folder
from .context import EntryForScriptDep, LibraryForScriptDep, WebDep
from .record_errors import not_saved, reason

router = APIRouter()

CHANGED_ELSEWHERE = ("Changed elsewhere meanwhile (another tab or an edit by hand). Nothing was saved. Copy your "
                     "part names, then cancel and edit them again.")


def refused(status_code: int, error: str, **more) -> JSONResponse:
    return JSONResponse({"error": error, **more}, status_code=status_code)


@router.get("/models/{entry_id}/part-names")
@router.get("/groups/{entry_id}/part-names")
def part_names_get(entry: EntryForScriptDep):
    """FED-02, FED-04: the present part names, and what PRT-08 says; counted: the files that the note is about, if it
    follows the input."""
    try:
        stamp = read_field(entry.directory, "title")[1]
        record = read_record(entry.directory)
    except (OSError, SidecarError) as exc:
        return refused(500, f"The details could not be read: {reason(entry.directory, exc)}")
    files = sorted_files(entry.files)
    names = {name: part for name, part in part_names(record.file_info).items() if part and name in {f.name for f in files}}
    if entry.is_group:  # GRP-16
        note = naming_note(*missing_part_names(files, names), entry.title, "group")
    else:
        note = rename_note(files, names, entry.title)
    hint = ("Files in sub-folders keep their names. Their part name is the name of the sub-folder until you change it."  # SUB-03
            if any(in_sub_folder(f.name) for f in files) else None)
    counted = follows_part_names(files)
    return JSONResponse({"fingerprint": stamp, "names": names, "note": note, "hint": hint, "counted": counted})


@router.post("/models/{entry_id}/part-names")
@router.post("/groups/{entry_id}/part-names")
async def part_names_post(request: Request, web: WebDep, entry: EntryForScriptDep):
    """FED-05, FED-06."""
    if not entry.is_group and is_single_part(entry.files):  # PRT-11: part names stay as stored
        return refused(409, CHANGED_ELSEWHERE)
    form = await request.form()
    typed = zip((str(v) for v in form.getlist("part_file")), (str(v) for v in form.getlist("part_name")), strict=False)
    try:
        change_part_names(entry.directory, str(form.get("fingerprint", "")),
                          PartChanges([f.name for f in entry.files], dict(typed)))  # PRT-01
    except InvalidPartNames as exc:  # PRT-09
        return refused(400, "Nothing was saved. See the reasons below the fields.", problems=exc.problems)
    except ConcurrentChange:  # MOD-09
        return refused(409, CHANGED_ELSEWHERE)
    except (OSError, SidecarError) as exc:
        return not_saved(entry.directory, exc)
    web.state.add(entry.directory)
    return JSONResponse({"saved": True})


def not_added(names: list[str]) -> list[str]:
    """FIL-05a, FED-11: what is said about the files that were left out; those of 3D Butler itself apart."""
    texts = []
    if hidden := [n for n in names if not is_record_name(n)]:
        kind = "it is a hidden or system file" if len(hidden) == 1 else "they are hidden or system files"
        texts.append(f"Not added, because {kind}: {', '.join(hidden)}")
    if records := [n for n in names if is_record_name(n)]:
        kind = "it is a file" if len(records) == 1 else "they are files"
        texts.append(f"Not added, because {kind} of 3D Butler itself: {', '.join(records)}")
    return texts


@router.post("/models/{entry_id}/files")
@router.post("/groups/{entry_id}/files")
async def add_files_post(request: Request, web: WebDep, entry: EntryForScriptDep):
    """FIL-05, GRP-16, FED-11: files of the model, or of the group itself and never of a member."""
    form = await request.form()
    selected = [f for f in form.getlist("files") if hasattr(f, "filename") and f.filename]
    if not selected:
        return refused(400, "Please choose at least one file to add.")
    try:
        await run_in_threadpool(add_files, entry.directory, [UploadedFile(f.filename, f.file) for f in selected])
    except OSError as exc:
        return refused(500, f"The files could not be added: {exc.strerror or exc}")
    finally:
        for upload in selected:
            await upload.close()
    web.state.add(entry.directory)
    return JSONResponse({"left_out": not_added(left_out(f.filename for f in selected))})


@router.post("/models/{entry_id}/delete-file")
@router.post("/groups/{entry_id}/delete-file")
async def delete_file_post(request: Request, web: WebDep, library: LibraryForScriptDep, entry: EntryForScriptDep):
    """FED-08: a file of the model or one of the group's own (GRP-16)."""
    form = await request.form()
    name = str(form.get("name", ""))
    try:
        await run_in_threadpool(delete_file, entry.directory, name)
    except DeleteFailed as exc:
        web.state.add(entry.directory)  # the record may be unchanged, the file list not
        return refused(400, str(exc))
    if entry.is_group and not entry.members and remove_if_empty(library.root, entry.directory):  # GRP-26
        web.state.remove_group(entry.id)
        return JSONResponse({"next": "/?" + urlencode({"group_removed": entry.title})})
    web.state.add(entry.directory)
    group = library.group_of(entry)
    if group:
        forget_member(group.directory, entry.directory.name, name)  # MEM-07 (Q-415)
        web.state.add(group.directory)
    return JSONResponse({"deleted": True})
