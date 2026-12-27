"""The page "Edit files": part names, adding and deleting files (specs/areas/editing-in-place.md)."""

from functools import partial
from urllib.parse import urlencode

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse
from starlette.concurrency import run_in_threadpool

from ..deleting import DeleteFailed, delete_file, remove_if_empty
from ..editing import ConcurrentChange, change_part_names, read_field
from ..files import add_files, left_out
from ..folder_fixes import plan_member_folders
from ..groups import forget_member, noun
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
from .context import Web, WebDep

router = APIRouter()


def after_adding(entry, uploads):
    """Back to "Edit files", which names the files that were left out (Q-409)."""
    names = left_out(f.filename for f in uploads)
    return RedirectResponse(f"{entry.url}/edit" + (f"?{urlencode({'left_out': names}, doseq=True)}" if names else ""),
                            status_code=303)


@router.post("/groups/{group_id}/files")
async def group_add_files(request: Request, web: WebDep, group_id: str):
    """GRP-16: files of the group itself; never into a member."""
    group, response = web.group_or_page(request, group_id)
    if response:
        return response
    form = await request.form()
    selected = [f for f in form.getlist("files") if hasattr(f, "filename") and f.filename]
    if not selected:
        return group_edit_page(web, request, group, 400, "Please choose at least one file to add.")
    try:
        await run_in_threadpool(add_files, group.directory, [UploadedFile(f.filename, f.file) for f in selected])
    except OSError as exc:
        return group_edit_page(web, request, group, 500, f"The files could not be added: {exc.strerror or exc}")
    finally:
        for upload in selected:
            await upload.close()
    web.state.add(group.directory)
    return after_adding(group, selected)


def group_edit_page(web: Web, request: Request, group, status_code: int = 200, error: str | None = None, **typed):
    """GRP-16: the group's own files with part names (never single-part)."""
    files = sorted_files(group.files)
    return files_page(web, request, group, "group", files, status_code, error, **typed,
                      rule_zero=lambda parts: rule_zero_note(*missing_part_names(files, parts), group.title, "group"),
                      member_folders=bool(plan_member_folders(group.directory)))  # SPEC-043 OWN-01


@router.get("/groups/{group_id}/edit")
def group_edit(request: Request, web: WebDep, group_id: str):
    group, response = web.group_or_page(request, group_id)
    if response:
        return response
    return group_edit_page(web, request, group)


@router.post("/groups/{group_id}/edit")
async def group_save(request: Request, web: WebDep, group_id: str):
    group, response = web.group_or_page(request, group_id)
    if response:
        return response
    return await save_part_names(web, request, group, partial(group_edit_page, web))


@router.post("/groups/{group_id}/delete-file")
async def group_delete_file(request: Request, web: WebDep, group_id: str):
    """GRP-16: one of the group's own files; GRP-26: a group with nothing left goes."""
    group, response = web.group_or_page(request, group_id)
    if response:
        return response
    form = await request.form()
    try:
        await run_in_threadpool(delete_file, group.directory, str(form.get("name", "")))
    except DeleteFailed as exc:
        web.state.add(group.directory)
        group = web.state.library().get_group(group_id)
        return group_edit_page(web, request, group, 400, str(exc))
    if not group.members and remove_if_empty(web.state.library().root, group.directory):
        web.state.remove_group(group_id)
        return RedirectResponse("/?" + urlencode({"group_removed": group.record.title}), status_code=303)
    web.state.add(group.directory)
    return RedirectResponse(f"/groups/{group_id}/edit", status_code=303)


@router.post("/models/{model_id}/files")
async def model_add_files(request: Request, web: WebDep, model_id: str):
    library, response = web.library_or_page(request)
    if response:
        return response
    model = library.get(model_id)
    if model is None:
        return web.render(request, "not_found.html", status_code=404)
    form = await request.form()
    selected = [f for f in form.getlist("files") if hasattr(f, "filename") and f.filename]
    if not selected:
        return edit_page(web, request, model, 400, "Please choose at least one file to add.")
    try:
        await run_in_threadpool(add_files, model.directory, [UploadedFile(f.filename, f.file) for f in selected])
    except OSError as exc:
        return edit_page(web, request, model, 500, f"The files could not be added: {exc.strerror or exc}")
    finally:
        for upload in selected:
            await upload.close()
    web.state.add(model.directory)
    return after_adding(model, selected)


def left_out_names(request: Request) -> dict:
    """FIL-05a: the names of the files that were not added, those of 3D Butler itself apart."""
    names = request.query_params.getlist("left_out")
    return {"left_out": [n for n in names if not is_record_name(n)],
            "left_out_records": [n for n in names if is_record_name(n)]}


def files_page(web: Web, request: Request, entry, noun: str, files, status_code: int, error: str | None, *, rule_zero,
               changes: PartChanges | None = None, stamp: str | None = None, part_problems: dict | None = None,
               conflict: bool = False, single: bool = False, **extra):
    """Part names and files of a model or group; changes and stamp: what the user sent, shown again."""
    record = entry.record
    parts = part_names(record.file_info)
    if changes:
        parts |= changes.names
    return web.render(request, "edit_files.html", **left_out_names(request),
                      status_code=status_code, entry=entry, noun=noun, files=files,
                      values={"parts": parts},
                      typed=changes is not None, fingerprint=stamp or read_field(entry.directory, "title")[1], error=error, conflict=conflict,
                      part_files=[] if single else files, single=single,
                      rule_zero=rule_zero(parts), part_problems=part_problems or {},
                      tidy=tidy_offered(files, record, plan_tidy(entry.directory, record)), **extra)  # TDY-01


async def save_part_names(web: Web, request: Request, entry, page):
    """page shows the entry's page again with what was typed (DET-05)."""
    form = await request.form()
    stamp = str(form.get("fingerprint", ""))
    changes = PartChanges(  # SPEC-027 D-1
        [f.name for f in entry.files],
        dict(zip((str(v) for v in form.getlist("part_file")), (str(v) for v in form.getlist("part_name")),
                 strict=False)))
    try:
        change_part_names(entry.directory, stamp, changes)
    except InvalidPartNames as exc:  # PRT-09, SPEC-027 D-3
        return page(request, entry, 400, str(exc), changes=changes, stamp=stamp, part_problems=exc.problems)
    except ConcurrentChange:  # MOD-09
        return page(request, entry, 409, f"This {noun(entry.record)} was changed elsewhere since you opened this "
                                         "page (another tab or an edit by hand). Nothing was saved.",
                    changes=changes, stamp=stamp, conflict=True)
    web.state.add(entry.directory)
    return RedirectResponse(entry.url, status_code=303)


def edit_page(web: Web, request: Request, model, status_code: int = 200, error: str | None = None, **typed):
    files = sorted_files(model.files)
    single = is_single_part(files)  # PRT-11, SPEC-027 D-6
    return files_page(web, request, model, "model", files, status_code, error, **typed, single=single,
                      rule_zero=lambda parts: rename_note(files, parts, model.title),
                      sub_folders=any(in_sub_folder(f.name) for f in files))  # SPEC-059 SUB-06


@router.get("/models/{model_id}/edit")
def edit_model(request: Request, web: WebDep, model_id: str):
    library, response = web.library_or_page(request)
    if response:
        return response
    model = library.get(model_id)
    if model is None:
        return web.render(request, "not_found.html", status_code=404)
    return edit_page(web, request, model)


@router.post("/models/{model_id}/edit")
async def save_model(request: Request, web: WebDep, model_id: str):
    library, response = web.library_or_page(request)
    if response:
        return response
    model = library.get(model_id)
    if model is None:
        return web.render(request, "not_found.html", status_code=404)
    if is_single_part(model.files):  # PRT-11, SPEC-027 D-6: part names stay as stored
        return RedirectResponse(model.url, status_code=303)
    return await save_part_names(web, request, model, partial(edit_page, web))


@router.post("/models/{model_id}/delete-file")
async def delete_file_post(request: Request, web: WebDep, model_id: str):
    library, response = web.library_or_page(request)
    if response:
        return response
    model = library.get(model_id)
    if model is None:
        return web.render(request, "not_found.html", status_code=404)
    form = await request.form()
    name = str(form.get("name", ""))
    try:
        await run_in_threadpool(delete_file, model.directory, name)
    except DeleteFailed as exc:
        web.state.add(model.directory)  # the sidecar may be unchanged, the file list not
        model = library.get(model_id)
        return edit_page(web, request, model, 400, str(exc))
    web.state.add(model.directory)
    group = library.get_group(model.group) if model.group else None
    if group:
        forget_member(group.directory, model.directory.name, name)  # MEM-07 (Q-415)
        web.state.add(group.directory)
    return RedirectResponse(f"/models/{model_id}/edit", status_code=303)
