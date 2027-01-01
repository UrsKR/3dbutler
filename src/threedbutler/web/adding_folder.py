""""Add folder / archive" with one model or one group (specs/areas/adding.md)."""

import contextlib
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse, Response
from starlette.concurrency import run_in_threadpool

from ..bulk_import import Progress, check_bulk_source
from ..category_paths import label, propose_path, proposed_category, resolve_levels
from ..download_details import folder_category
from ..filetypes import is_model_file
from ..folder_import import import_folder, preview_folder, typed_folder, values_of
from ..import_details import one_model
from ..import_rows import BulkCandidate, find, rows
from ..importer import ImportRejected, plan_target
from ..known_models import New, new_model, what_becomes
from ..library import Library, Reason, download_folder, list_files
from ..sidecar import read_sidecar
from ..sorting import GROUP, IGNORE, ONE, SEVERAL
from ..text import one_line
from ..unpacking import is_archive
from .adding import chosen_group, known_group, name_hint, question
from .adding_list import bulk_page, file_type, list_values, progress_of, start_import
from .addresses import categories_of, path_choices
from .context import LibraryDep, Web, WebDep
from .state import Source

router = APIRouter()


def not_into_group(path: str) -> str:
    """DLG-23: only a single model can be imported into a group (no nested groups, Q-115)."""
    return (f"The folder {path} cannot be imported into a group: only a folder that becomes one model can. "
            "Groups are not nested, and a list of folders is imported without a group.")


def values_or_proposal(library: Library, source: Source, values: dict | None) -> dict:
    """The user's title and category. Without a category of the user, the folders above propose one (DEP-12, ADD-64), and
    if they do not, the files of a download (PCA-05)."""
    found = {"title": None, "category": None} | (values or {})
    if found["category"] is None:
        above = label(propose_path(source.folder)) if source.category is None else source.category
        found["category"] = above or label(
            proposed_category(library.root, folder_category(source.folder), categories_of(library)))
    return found


def chosen_folder(library: Library, source: Source, values: dict | None, answer: str | None,
                  group: str) -> BulkCandidate | None:
    """CLN-18: the folder entered at the top of the page, if the user is asked what it is, with the
    user's values or the proposal; None for a clear one. Raises ImportRejected, ValueError or OSError."""
    folder = source.folder
    check_bulk_source(library.root, folder)
    found = find(folder)[0]
    if len(found) != 1 or found[0].folder != folder or not (
            found[0].reason or found[0].group or not has_model_files(folder)):
        return None
    title, category = values_of(folder, **values_or_proposal(library, source, values))
    if values is None and found[0].reason is Reason.MODELS:
        title = one_line(folder.name)  # Q-341
    row = next(rows(library.root, folder, found, (), (*category, title)), None)
    if row is None:
        return None
    row.title, row.path = title, category
    row.answers = [ONE] if group else [a for a in row.answers if a != IGNORE]  # DLG-23; "Cancel" is on the page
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
                       answer: str | None = None, refused: bool = False):
    """Without a path: only the folder field. With a path: the preview (DLG-31), the question what the folder is
    (CLN-18), or the refusal. group: the group to import into (DLG-23).
    refused: the error is about the path itself, which is not looked at again."""
    def read(values: dict | None, group: str):
        source = web.state.source(path)
        row = chosen_folder(library, source, values, answer, group)
        return row, row or preview_folder(library.root, source.folder, **values_or_proposal(library, source, values),
                                          group_dir=chosen_group(library, group))

    row, entry, target, shown = None, None, None, error
    large = archive_to_ask_about(web, path) if path and not error else None
    if path and not large and not refused:
        try:
            row, entry = read(values, group)
            target = entry.target if row is None or row.answer else None
        except ImportRejected as exc:  # ADD-46
            shown, status_code = error or str(exc), 400
        except ValueError as exc:  # e.g. empty title: the same page again, with the user's values (DLG-24)
            shown, status_code = error or str(exc), 400
            usable = values and {"title": values["title"].strip() or "-",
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
                      large=large, archive=is_archive(Path(path).expanduser()),
                      category_paths=path_choices(library))  # DEP-06


def archive_to_ask_about(web: Web, path: str) -> dict | None:
    """ADD-71: how much a large archive needs and what is free; None if there is nothing to ask. What is wrong with it is
    said when it is unpacked."""
    archive = Path(path).expanduser()
    try:
        return web.state.unpacker.question(archive) if is_archive(archive) else None
    except (ImportRejected, OSError):
        return None


def folder_values(data) -> dict | None:
    """The user's values for the previewed folder; None asks for the proposal (DEP-12)."""
    if "title" not in data or typed_folder(str(data.get("previewed", ""))) != typed_folder(str(data.get("path", ""))):
        return None
    # A disabled category field (a group was chosen, DLG-23) is not sent: the proposal stays.
    return {"title": str(data.get("title", "")), "category": str(data["category"]) if "category" in data else None}


def has_model_files(folder: Path) -> bool:
    """ADD-48: a folder with model files directly in it, or a download from Thingiverse (TDL-02), becomes one model;
    otherwise the list."""
    try:
        return any(is_model_file(f.name) for f in list_files(folder)) or download_folder(folder) is not None
    except OSError:
        return True  # the single-model preview explains why it cannot be read (ADD-46 a)


def shows_list(web: Web, library: Library, source: Source) -> bool:
    """ADD-48, CLN-18: the folder is neither a model nor unclear itself, or is being worked through."""
    if progress_of(web, source.folder):
        return True
    try:
        if not source.folder.is_dir() or has_model_files(source.folder):
            return False
        return chosen_folder(library, source, None, None, "") is None
    except (ValueError, OSError):
        return True  # the list explains it


@router.get("/models/import-folder")
def import_folder_get(request: Request, web: WebDep, library: LibraryDep):
    params = request.query_params
    path = typed_folder(params.get("path", ""))
    group = params.get("group", "")
    if web.state.import_running():
        return RedirectResponse("/models/bulk-import/progress", status_code=303)
    if group or params.get("all"):  # "Show all folders again"
        web.state.import_progress = None
    if path and params.get("unpack") != "1" and archive_to_ask_about(web, path):
        return import_folder_page(web, request, library, path, None, group=group)
    try:
        source = web.state.source(path) if path else None
    except (ImportRejected, OSError) as exc:  # ADD-67
        return import_folder_page(web, request, library, path, None, 400, getattr(exc, "strerror", None) or str(exc),
                                  group, refused=True)
    if source and shows_list(web, library, source):
        if group:  # DLG-23
            return import_folder_page(web, request, library, path, None, 400, not_into_group(path), group)
        page = bulk_page(web, request, path, list_values(params, path))
        if request.headers.get("x-dialog") and page.status_code == 200:  # ADD-48: a page of its own
            return Response(status_code=204, headers={"X-Location": f"{request.url.path}?{request.url.query}"})
        return page
    return import_folder_page(web, request, library, path, folder_values(params), group=group,
                              answer=params.get("answer"))


def new_ones(web: Web, library: Library, path: str, values: dict, answer: str | None, group: str) -> list[New]:
    """ADD-54: what the folder becomes. Raises what chosen_folder and preview_folder raise."""
    source = web.state.source(path)
    row = chosen_folder(library, source, values, answer, group)
    if row:
        return what_becomes(row, row.answer)
    preview = preview_folder(library.root, source.folder, **values_or_proposal(library, source, values), group_dir=chosen_group(library, group))
    return [new_model(preview.title, preview.source, [f.name for f in preview.files], preview.details)]


@router.post("/models/import-folder/known")
async def known_folder(request: Request, web: WebDep, library: LibraryDep):
    """ADD-55: the question before the folder is added; none for a folder that will be refused."""
    form = await request.form()
    values, answer = folder_values(form), str(form["answer"]) if "answer" in form else None
    if values is None:
        return Response(status_code=204)
    try:
        new = await run_in_threadpool(new_ones, web, library, typed_folder(str(form.get("path", ""))), values, answer,
                                      str(form.get("group", "")))
    except (ValueError, OSError):  # includes ImportRejected
        return Response(status_code=204)
    return question(web, request, library, new, several=answer in (SEVERAL, GROUP))


@router.post("/models/import-folder")
async def import_folder_post(request: Request, web: WebDep, library: LibraryDep):
    form = await request.form()
    path = typed_folder(str(form.get("path", "")))
    group = str(form.get("group", ""))
    answer = str(form["answer"]) if "answer" in form else None
    if not path:
        return import_folder_page(web, request, library, path, None, 400, "Please choose a folder or a ZIP archive.", group)
    values = folder_values(form)
    if values is None:  # ADD-40: nothing is written for a folder whose preview was not shown
        return import_folder_page(web, request, library, path, None, group=group)
    try:
        source = await run_in_threadpool(web.state.source, path)
    except (ImportRejected, OSError) as exc:  # ADD-67
        return import_folder_page(web, request, library, path, values, 400, getattr(exc, "strerror", None) or str(exc),
                                  group, refused=True)
    folder = source.folder
    try:
        row = await run_in_threadpool(chosen_folder, library, source, values, answer, group)
        if group and (answer not in (None, ONE) or row is None and not has_model_files(folder)):  # DLG-23
            return import_folder_page(web, request, library, path, values, 400, not_into_group(path), group, answer)
        if row and not row.answer:  # CLN-18
            return import_folder_page(web, request, library, path, values, 400, "Please choose what the folder is.", group)
        if row and row.answer != ONE:  # runs as the list import does (ADD-28)
            if web.state.import_running():
                return RedirectResponse("/models/bulk-import/progress", status_code=303)
            return start_import(web, library, [row], [], 0, Progress(folder, base=(*row.path, row.title)))
        details = row.plan.details if row else one_model(folder)
        details.spell({k.casefold(): k for k, _ in library.keyword_counts()})  # KEY-04a
        model_dir = await run_in_threadpool(import_folder, library.root, folder, **values_or_proposal(library, source, values), details=details,
                                            group_dir=chosen_group(library, group), whole=row is not None)
    except ValueError as exc:  # includes ImportRejected
        return import_folder_page(web, request, library, path, values, 400, str(exc), group, answer)
    except OSError as exc:  # e.g. unreadable file or full disk; nothing remains (ADD-45)
        return import_folder_page(web, request, library, path, values, 400,
                                  f"The folder could not be imported: {exc.strerror or exc}", group, answer)
    web.state.add(model_dir)
    if not web.state.import_running():
        web.state.unpacker.discard()  # ADD-66
    return RedirectResponse(f"/models/{read_sidecar(model_dir).id}", status_code=303)
