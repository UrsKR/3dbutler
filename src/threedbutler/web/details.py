"""The page of a model (specs/areas/details.md)."""

import re

from fastapi import APIRouter, Request
from fastapi.responses import PlainTextResponse, Response

from ..archives import listings, shown_in_archive
from ..filetypes import FileCategory, format_name, is_image
from ..library import Library
from ..linkfiles import is_web_url
from ..parts import (
    direct_files,
    group_by_part,
    is_single_part,
    part_names,
    short_names,
    shown_part_names,
    sorted_files,
)
from ..preview import (
    can_be_thumbnail,
    file_in_view,
    is_previewable,
    picture_program,
    preview_format,
    too_large,
)
from ..splitting import can_split
from ..system import is_program_file
from ..tidying import plan_tidy, tidied_along, tidy_names, tidy_offered
from .addresses import path_choices
from .context import LibraryDep, ModelDep, Web, WebDep
from .formats import WEB_DIR
from .previews import print_blocks, thumbnail_file, with_stored_gcode_picture

router = APIRouter()

# DET-04: sections of the file list, in display order
FILE_SECTIONS = [(FileCategory.CAD, "cad", "CAD files"), (FileCategory.PRINTABLE, "printable", "Printable files"),
                 ("images", "images", "Images"), (FileCategory.OTHER, "other", "Other files")]  # DET-04


def in_section(entry, section) -> bool:
    """DET-04: images are other files with a group of their own, before the others."""
    if section == "images":
        return entry.category is FileCategory.OTHER and is_image(entry.name)
    if section is FileCategory.OTHER:
        return entry.category is FileCategory.OTHER and not is_image(entry.name)
    return entry.category is section


@router.get("/license-buttons/standard-license/{initial}.svg")
def standard_license_button(initial: str):
    """LCS-12: the Standard License button with the foundry's initial in the circle."""
    if not re.fullmatch(r"[A-Z0-9]", initial):
        return PlainTextResponse("Not found", status_code=404)
    plain = (WEB_DIR / "static" / "standard-license.svg").read_text(encoding="utf-8")
    start = plain.index('<text id="initial"')
    end = plain.index("></text>", start) + 1
    return Response(plain[:end] + initial + plain[end:], media_type="image/svg+xml")


@router.get("/models/{model_id}")
def model_details(request: Request, web: WebDep, library: LibraryDep, model: ModelDep):
    return details_page(web, request, library, model, group=request.query_params.get("group", "type"),
                        preview=request.query_params.get("preview"))


def details_page(web: Web, request: Request, library: Library, model, status_code: int = 200, error: str | None = None,
                 group: str = "type", preview: str | None = None):
    single = is_single_part(model.files)  # PRT-11: no part names shown
    names = {} if single else part_names(model.record.file_info)
    has_parts = any(names.get(f.name) for f in model.files)
    labels = shown_part_names(model.files, model.record.file_info)  # PNF-01
    if has_parts and group == "part":  # PRT-03
        sections = [("part", heading, files) for heading, files in group_by_part(model.files, names)]
    else:
        group = "type"
        sections = [(css, heading, sorted_files(f for f in model.files if in_section(f, category)))
                    for category, css, heading in FILE_SECTIONS]
    gcode_pictures = with_stored_gcode_picture(model.directory, model.files)
    source, picture, chosen = thumbnail_file(model)
    shown = file_in_view(model.files, preview, source or picture, gcode_pictures)  # PRV-11, DET-03
    archives = listings(model.directory, model.files)
    archive, inside = shown_in_archive(archives, preview) or (None, None)  # ZIP-02
    shown = inside.entry if inside else shown
    shows_picture = shown is not None and not can_be_thumbnail(shown.name)
    messages, web.state.fix_messages = web.state.fix_messages, []  # ZIP-20
    return web.render(request, "model.html", status_code=status_code, model=model, page_guide_due=web.guide_due("page_guide_seen"),
                      group_removed=request.query_params.get("group_removed"),  # GRP-26
                      asked_for=preview if inside or any(f.name == preview for f in model.files) else None,  # DET-18
                      member_of=library.group_of(model),  # GRP-15
                      category_paths=path_choices(library),  # DEP-16
                      suggestions=[name for name, _ in library.keyword_counts()],  # INE-12
                      sections=[s for s in sections if s[2]], part_names=names, group=group,
                      has_parts=has_parts, labels=labels, part_column=has_parts and not labels,  # PNF-04
                      short_names=short_names(model.files, names) if has_parts and not labels else {},  # SUB-02
                      is_web_url=is_web_url, format_name=format_name, is_program_file=is_program_file,
                      error=error, messages=messages, archives=archives, shown_archive=archive, shown_inside=inside,
                      shown=None if shows_picture else shown, shown_picture=shown if shows_picture else None,
                      thumbnail_file=source or picture, thumbnail_chosen=chosen,  # PRV-14, PRV-15
                      gcode_pictures=gcode_pictures,
                      picture_program=picture_program,
                      is_image=is_image, is_previewable=is_previewable, preview_format=preview_format, too_large=too_large,
                      tidy=tidy_names(model.directory, model.record), tidied_along=tidied_along(model.directory),  # TDY-04, TDY-05
                      names_editable=bool(model.files) and not single,  # FED-01
                      tidy_all=tidy_offered(model.files, model.record, plan_tidy(model.directory, model.record)),  # TDY-01
                      splittable=not model.group and can_split(f.name for f in direct_files(model.files)),  # SPL-01
                      print_blocks=print_blocks(model.directory, sorted_files(model.files)))  # GCO-02, GCO-07
