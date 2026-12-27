"""The page of a group (specs/areas/groups.md)."""

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse
from starlette.concurrency import run_in_threadpool

from ..filetypes import format_name, is_image
from ..folder_fixes import FixError, create_member_folders, plan_member_folders, staying_files
from ..library import FileEntry
from ..parts import shown_part_names
from ..preview import (
    can_be_thumbnail,
    file_in_view,
    is_previewable,
    picture_program,
    preview_format,
    too_large,
)
from ..system import is_program_file
from ..tidying import tidied_along, tidy_names
from .addresses import path_choices
from .context import Web, WebDep
from .edit_files import group_edit_page
from .previews import print_blocks, thumbnail_file, with_stored_gcode_picture

router = APIRouter()


def group_page(web: Web, request: Request, group, status_code: int = 200, error: str | None = None,
               preview: str | None = None):
    files = group.all_files
    gcode_pictures = with_stored_gcode_picture(group.directory, files)
    source, picture, chosen = thumbnail_file(group)
    shown = file_in_view(files, preview, source or picture, gcode_pictures)  # PRV-11, DET-03
    shows_picture = shown is not None and not can_be_thumbnail(shown.name)
    members = [(m, [FileEntry(f"{m.directory.name}/{f.name}", f.category, f.size, f.modified) for f in m.files])
               for m in group.member_models]
    # SPEC-045 PNF-02: per member, and the group's own files like a member (Q-284)
    labels = shown_part_names(group.files, group.record.file_info)
    for m in group.member_models:
        labels |= {f"{m.directory.name}/{name}": part
                   for name, part in shown_part_names(m.files, m.record.file_info).items()}
    blocks = print_blocks(group.directory, [*group.files, *(f for _, found in members for f in found)])
    return web.render(request, "group.html", labels=labels, print_blocks=blocks,
                      tidy=tidy_names(group.directory, group.record), tidied_along=tidied_along(group.directory),  # GRP-16
                      status_code=status_code, group=group, members=members, error=error,
                      category_paths=path_choices(web.state.library()),  # DEP-16
                      group_removed=request.query_params.get("group_removed"),  # SPEC-035 MEM-01 (Q-135)
                      shown=None if shows_picture else shown, shown_picture=shown if shows_picture else None,
                      thumbnail_file=source or picture, thumbnail_chosen=chosen,  # PRV-14, PRV-15
                      gcode_pictures=gcode_pictures, picture_program=picture_program,
                      format_name=format_name, is_program_file=is_program_file, is_image=is_image,
                      is_previewable=is_previewable, preview_format=preview_format, too_large=too_large)


@router.get("/groups/{group_id}")
def group_details(request: Request, web: WebDep, group_id: str):
    group, response = web.group_or_page(request, group_id)
    if response:
        return response
    return group_page(web, request, group, preview=request.query_params.get("preview"))


@router.get("/groups/{group_id}/member-folders")
def group_member_folders_preview(request: Request, web: WebDep, group_id: str):
    """SPEC-043 OWN-06, SPEC-063 INE-17: the members to be created, and what stays with the group."""
    group, response = web.group_or_page(request, group_id)
    if response:
        return response
    plan = plan_member_folders(group.directory)
    if not plan:
        return group_edit_page(web, request, group, 400, "The group has no model files of its own.")
    return web.render(request, "member_folders.html", group=group, plan=plan,
                      staying=staying_files(group.directory, plan))


@router.post("/groups/{group_id}/member-folders")
async def group_member_folders(request: Request, web: WebDep, group_id: str):
    """SPEC-043: the group's own model files into new member folders; after the preview (OWN-06)."""
    group, response = web.group_or_page(request, group_id)
    if response:
        return response
    if not plan_member_folders(group.directory):
        return group_edit_page(web, request, group, 400,
                               "The group has no model files of its own.")
    try:
        await run_in_threadpool(create_member_folders, group.directory)
    except FixError as exc:  # OWN-07: the page shows the state on disk
        web.state.add(group.directory)
        group = web.state.library().get_group(group_id)
        return group_edit_page(web, request, group, 500, str(exc))
    web.state.add(group.directory)
    return RedirectResponse(f"/groups/{group_id}", status_code=303)
