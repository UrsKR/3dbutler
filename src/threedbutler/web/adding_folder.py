""""Add folder" with one model or one group (specs/areas/adding.md)."""

import contextlib
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse, Response
from starlette.concurrency import run_in_threadpool

from ..bulk_import import Progress, check_bulk_source
from ..category_paths import resolve_levels
from ..filetypes import is_model_file
from ..folder_import import import_folder, preview_folder, typed_folder, values_of
from ..import_details import one_model
from ..import_rows import BulkCandidate, find, rows
from ..importer import ImportRejected, plan_target
from ..library import Library, Reason, list_files
from ..sidecar import read_sidecar
from ..sorting import IGNORE, ONE, SEVERAL
from ..text import one_line
from .adding import chosen_group, known_group, name_hint
from .adding_list import bulk_page, file_type, list_values, progress_of, start_import
from .addresses import path_choices
from .context import Web, WebDep

router = APIRouter()


def not_into_group(path: str) -> str:
    """SPEC-035 MEM-04: only a single model can be imported into a group (no nested groups, Q-115)."""
    return (f"The folder {path} cannot be imported into a group: only a folder that becomes one model can. "
            "Groups are not nested, and a list of folders is imported without a group.")


def chosen_folder(library: Library, path: str, values: dict | None, answer: str | None,
                  group: str) -> BulkCandidate | None:
    """SPEC-050 CLN-18: the folder entered at the top of the page, if the user is asked what it is, with the
    user's values or the proposal; None for a clear one. Raises ImportRejected, ValueError or OSError."""
    source = Path(path).expanduser()
    check_bulk_source(library.root, source)
    found = find(source)[0]
    if len(found) != 1 or found[0].folder != source or not (
            found[0].reason or found[0].group or not has_model_files(path)):
        return None
    title, category = values_of(source, **(values or {"title": None, "category": None, "subcategory": None}))
    if values is None and found[0].reason is Reason.MODELS:
        title = one_line(source.name)  # Q-341
    row = next(rows(library.root, source, found, (), (*category, title)), None)
    if row is None:
        return None
    row.title, row.path = title, category
    row.answers = [ONE] if group else [a for a in row.answers if a != IGNORE]  # MEM-04; "Cancel" is on the page
    if answer is not None or row.answer not in row.answers:
        row.answer = answer if answer in row.answers else ""
    if not title:
        raise ValueError("Please enter a title.")
    row.target = folder_target(library, title, category, row.answer, group)
    row.levels = [] if group else resolve_levels(library.root, category)
    return row


def folder_target(library: Library, title: str, levels: tuple[str, ...], answer: str | None, group: str) -> Path:
    """What will be created for a chosen folder; with "Several models" the title becomes a level."""
    if answer == SEVERAL:
        return resolve_levels(library.root, (*levels, title))[-1].folder
    return plan_target(library.root, title, levels, chosen_group(library, group))[0]


def import_folder_page(web: Web, request: Request, library: Library, path: str, values: dict | None,
                       status_code: int = 200, error: str | None = None, group: str = "",
                       answer: str | None = None):
    """Without a path: only the folder field. With a path: the preview (ADD-41), the question what the folder is
    (SPEC-050 CLN-18), or the refusal. group: the group to import into (SPEC-035 MEM-04)."""
    def read(values: dict | None, group: str):
        row = chosen_folder(library, path, values, answer, group)
        return row, row or preview_folder(library.root, Path(path).expanduser(), **(values or {}),
                                          group_dir=chosen_group(library, group))

    row, entry, target, shown = None, None, None, error
    if path:
        try:
            row, entry = read(values, group)
            target = entry.target if row is None or row.answer else None
        except ImportRejected as exc:  # ADD-46
            shown, status_code = error or str(exc), 400
        except ValueError as exc:  # e.g. empty title: the same page again, with the user's values (DLG-36)
            shown, status_code = error or str(exc), 400
            usable = values and {"title": values["title"].strip() or "-", "subcategory": None,
                                 "category": None if values["category"] is None else ""}
            with contextlib.suppress(ValueError, OSError):
                row, entry = read(usable, "")
        except OSError as exc:
            shown, status_code = error or f"The folder could not be read: {exc.strerror or exc}", 400
    group, group_label = known_group(library, group)
    typed = values if target is None and values else {}
    title = typed.get("title", entry.title if entry else "")
    category = typed.get("category")
    if entry and category is None:
        category = entry.path_text
    return web.render(request, "import_folder.html", status_code=status_code, path=path, entry=entry, row=row,
                      preview=None if row else entry, error=shown, file_type=file_type, listing=None,
                      title=title, category=category,
                      name_hint=name_hint(library, title, category, row and row.answer, group) if target else "",
                      last=web.state.bulk_job, group=group, group_label=group_label,
                      category_paths=path_choices(library))  # SPEC-048 DEP-06


def folder_values(data) -> dict | None:
    """The user's values for the previewed folder; None asks for the proposal (ADD-42)."""
    if "title" not in data or typed_folder(str(data.get("previewed", ""))) != typed_folder(str(data.get("path", ""))):
        return None
    # A disabled category field (a group was chosen, SPEC-035 MEM-04) is not sent: the proposal stays.
    # One field holds the whole path (SPEC-048 DEP-06); "subcategory" is still read from older forms.
    return {"title": str(data.get("title", "")),
            **{k: str(data[k]) if k in data else None for k in ("category", "subcategory")}}


def has_model_files(path: str) -> bool:
    """ADD-48: a folder with model files directly in it becomes one model; otherwise the list."""
    try:
        return any(is_model_file(f.name) for f in list_files(Path(path).expanduser()))
    except OSError:
        return True  # the single-model preview explains why it cannot be read (ADD-46 a)


def shows_list(web: Web, library: Library, path: str) -> bool:
    """ADD-48, SPEC-050 CLN-18: the folder is neither a model nor unclear itself, or is being worked through."""
    if progress_of(web, path):
        return True
    try:
        if not Path(path).expanduser().is_dir() or has_model_files(path):
            return False
        return chosen_folder(library, path, None, None, "") is None
    except (ValueError, OSError):
        return True  # the list explains it


@router.get("/models/import-folder")
def import_folder_get(request: Request, web: WebDep):
    library, response = web.library_or_page(request)
    if response:
        return response
    params = request.query_params
    path = typed_folder(params.get("path", ""))
    group = params.get("group", "")
    if web.state.import_running():
        return RedirectResponse("/models/bulk-import/progress", status_code=303)
    if group or params.get("all"):  # "Show all folders again"
        web.state.import_progress = None
    if path and shows_list(web, library, path):
        if group:  # SPEC-035 MEM-04
            return import_folder_page(web, request, library, path, None, 400, not_into_group(path), group)
        page = bulk_page(web, request, path, list_values(params, path))
        if request.headers.get("x-dialog") and page.status_code == 200:  # SPEC-061 DLG-34: a page of its own
            return Response(status_code=204, headers={"X-Location": f"{request.url.path}?{request.url.query}"})
        return page
    return import_folder_page(web, request, library, path, folder_values(params), group=group,
                              answer=params.get("answer"))


@router.post("/models/import-folder")
async def import_folder_post(request: Request, web: WebDep):
    library, response = web.library_or_page(request)
    if response:
        return response
    form = await request.form()
    path = typed_folder(str(form.get("path", "")))
    group = str(form.get("group", ""))
    answer = str(form["answer"]) if "answer" in form else None
    if not path:
        return import_folder_page(web, request, library, path, None, 400, "Please choose a folder.", group)
    values = folder_values(form)
    if values is None:  # ADD-41: nothing is written for a folder whose preview was not shown
        return import_folder_page(web, request, library, path, None, group=group)
    source = Path(path).expanduser()
    try:
        row = await run_in_threadpool(chosen_folder, library, path, values, answer, group)
        if group and (answer not in (None, ONE) or row is None and not has_model_files(path)):  # MEM-04
            return import_folder_page(web, request, library, path, values, 400, not_into_group(path), group, answer)
        if row and not row.answer:  # SPEC-050 CLN-18
            return import_folder_page(web, request, library, path, values, 400, "Please choose what the folder is.", group)
        if row and row.answer != ONE:  # runs as the list import does (GRP-31)
            if web.state.import_running():
                return RedirectResponse("/models/bulk-import/progress", status_code=303)
            return start_import(web, library, [row], [], 0, Progress(source, base=(*row.path, row.title)))
        details = row.plan.details if row else one_model(source)
        details.spell({k.casefold(): k for k, _ in library.keyword_counts()})  # KEY-04a
        model_dir = await run_in_threadpool(import_folder, library.root, source, **values, details=details,
                                            group_dir=chosen_group(library, group), whole=row is not None)
    except ValueError as exc:  # includes ImportRejected
        return import_folder_page(web, request, library, path, values, 400, str(exc), group, answer)
    except OSError as exc:  # e.g. unreadable file or full disk; nothing remains (ADD-45)
        return import_folder_page(web, request, library, path, values, 400,
                                  f"The folder could not be imported: {exc.strerror or exc}", group, answer)
    web.state.add(model_dir)
    return RedirectResponse(f"/models/{read_sidecar(model_dir).id}", status_code=303)
