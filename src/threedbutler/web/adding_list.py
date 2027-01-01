""""Add folder / archive" with a list of models and groups, added in the background (specs/areas/adding.md)."""

import contextlib
import threading
from pathlib import Path
from urllib.parse import urlencode

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse, Response
from starlette.concurrency import run_in_threadpool

from ..bulk_import import BulkJob, Progress, preview_bulk
from ..discovery import LABEL
from ..filetypes import model_types_text, type_key, type_label
from ..folder_import import typed_folder
from ..known_models import KnownModels
from ..library import Library, LibraryNotFound
from ..sorting import IGNORE
from .addresses import categories_of, path_choices
from .context import LibraryDep, Web, WebDep
from .state import Source

router = APIRouter()


def file_type(name: str) -> str:
    key = type_key(name)
    return type_label(key) if key else "other file"


def list_values(data, path: str) -> dict:
    """The list's settings (Q-119 B), or the one group's values (GRP-28; None: proposed as in DEP-12)."""
    if data.get("as_group") == "1":
        if data.get("grouped") == path and "title" in data:
            return {"as_group": True, **{k: str(data.get(k, "")) for k in ("title", "category")}}
        return {"as_group": True}
    return {"category": str(data.get("category", ""))}


def progress_of(web: Web, folder: Path) -> Progress | None:
    """CLN-14: what is done of this source, if it is the one worked on."""
    progress = web.state.import_progress
    return progress if progress and progress.source == folder else None


def group_values(source: Source, values: dict) -> dict:
    """ADD-64: the proposed category of a group that is made of an archive."""
    return {"category": source.category, **values} if values.get("as_group") else values


def answers_of(form) -> dict[str, str]:
    """CLN-14: the answers of the rows, by relative path."""
    return {name.removeprefix("answer:"): str(value) for name, value in form.multi_items()
            if name.startswith("answer:")}


def list_context(web: Web, path: str, values: dict, listing) -> dict:
    return {"path": path, "category": (values.get("category") or "").strip(), "listing": listing,
            "category_paths": path_choices(web.state.library())}  # DEP-06


def bulk_page(web: Web, request: Request, path: str, values: dict, status_code: int = 200, error: str | None = None,
              listing=None):
    if path and not error and listing is None:
        try:
            source = web.state.source(path)
            folder, wanted = source.folder, group_values(source, values)
            library = web.state.library()
            known = KnownModels(library)
            listing = preview_bulk(library.root, folder, **wanted, progress=progress_of(web, folder), known=known, categories=categories_of(library))
            if progress_of(web, folder) and not listing.rows:  # all done: from the start
                web.state.import_progress = None
                listing = preview_bulk(library.root, folder, **wanted, known=known, categories=categories_of(library))
        except ValueError as exc:  # includes ImportRejected
            error, status_code = str(exc), 400
        except OSError as exc:
            error, status_code = f"The folder could not be read: {exc.strerror or exc}", 400
        if listing and not listing.rows and not listing.skipped:  # ADD-46 c
            listing, status_code = None, 400
            error = (f"{path} contains no model file ({model_types_text()}), neither directly in it "
                     "nor in a folder below it.")
    return web.render(request, "import_folder.html", status_code=status_code, error=error, last=web.state.bulk_job,
                      entry=None, group="", file_type=file_type,
                      **list_context(web, path, values, listing))


def run_import(web: Web, job: BulkJob) -> None:
    job.run()
    progress = job.progress
    with contextlib.suppress(Exception):  # ADD-66: at the latest, the copy goes with the next folder or start
        if not preview_bulk(job.root, progress.source, progress=progress).rows:
            web.state.unpacker.discard()


def start_import(web: Web, library: Library, items: list, skipped: list, not_selected: int, progress: Progress):
    """ADD-28: one import at a time, in the background."""
    web.state.import_progress = progress
    spelling = {k.casefold(): k for k, _ in library.keyword_counts()}
    job = BulkJob(library.root, items, label=spelling.get(LABEL.casefold(), LABEL),  # ADD-08, KEY-04a
                  on_imported=web.state.add, skipped=skipped, not_selected=not_selected, progress=progress, spelling=spelling)
    web.state.bulk_job = job
    threading.Thread(target=run_import, args=(web, job), name="3dbutler-bulk-import", daemon=True).start()
    return RedirectResponse("/models/bulk-import/progress", status_code=303)


@router.get("/models/bulk-import")
def bulk_get(request: Request, web: WebDep):
    """ADD-48: there is one "Add folder / archive" page; this address only forwards to it."""
    if web.state.import_running():
        return RedirectResponse("/models/bulk-import/progress", status_code=303)
    query = urlencode([(k, v) for k, v in request.query_params.multi_items()])
    return RedirectResponse("/models/import-folder" + (f"?{query}" if query else ""), status_code=303)


@router.post("/models/bulk-import")
async def bulk_post(request: Request, web: WebDep, library: LibraryDep):
    if web.state.import_running():
        return RedirectResponse("/models/bulk-import/progress", status_code=303)
    form = await request.form()
    path = typed_folder(str(form.get("path", "")))
    values = list_values(form, path)
    selected = {str(v) for v in form.getlist("selected")}
    try:  # computed again: only folders the user saw and selected are imported (ADD-21)
        source = await run_in_threadpool(web.state.source, path)
        folder = source.folder
        progress = progress_of(web, folder) or Progress(folder)
        listing = await run_in_threadpool(preview_bulk, library.root, folder, **group_values(source, values), answers=answers_of(form),
                                          selected=selected, progress=progress, known=KnownModels(library), categories=categories_of(library))
    except ValueError as exc:
        return bulk_page(web, request, path, values, 400, str(exc))
    except OSError as exc:
        return bulk_page(web, request, path, values, 400, f"The folder could not be read: {exc.strerror or exc}")
    if form.get("update"):  # "Update list": with the user's ticks and answers
        return bulk_page(web, request, path, values, listing=listing)
    chosen = [r for r in listing.rows if r.selected and r.imports]
    unwanted = {r.relative for r in listing.rows if r.selected and r.answer == IGNORE}
    if not chosen and not unwanted:
        return bulk_page(web, request, path, values, 400, "Please select at least one folder and say what it is.",
                         listing=listing)
    # CLN-14: what the list shows next time
    progress.done |= unwanted
    progress.unticked = {r.relative for r in listing.rows if not r.selected}
    progress.values = {} if listing.as_group else values
    if not chosen:
        web.state.import_progress = progress
        if len(unwanted) == len(listing.rows):
            web.state.import_progress = None
            web.state.fix_messages = [("notice", f"Nothing is left to import from {folder.name}.")]
            return RedirectResponse("/", status_code=303)
        return bulk_page(web, request, path, progress.values)
    items = chosen
    if listing.as_group:  # GRP-28: the selected folders become the members
        members = {r.source for r in chosen}
        listing.as_group.members = [m for m in listing.as_group.members if m.source in members]
        items = [listing.as_group]
    return start_import(web, library, items, listing.skipped, len(progress.unticked), progress)


@router.get("/models/bulk-import/progress")
def bulk_progress(request: Request, web: WebDep):
    """ADD-28; the status part is fetched again every second while the import runs (htmx). When it is finished,
    the page also lists the folders that are left (CLN-14)."""
    job = web.state.bulk_job
    if job is None:
        return RedirectResponse("/models/bulk-import", status_code=303)
    finished = job.finished  # read once: it may change while the page is built
    if not finished:
        template = "_bulk_status.html" if request.headers.get("hx-request") else "bulk_progress.html"
        return web.render(request, template, job=job, finished=False, listing=None)
    if request.headers.get("hx-request"):  # the whole page, so that the scripts of the list run
        return Response(headers={"HX-Refresh": "true"})
    listing, progress = None, web.state.import_progress
    if progress and progress is job.progress:
        try:
            library = web.state.library()
            listing = preview_bulk(library.root, progress.source, **progress.values, progress=progress,
                                   known=KnownModels(library), categories=categories_of(library))
        except (ValueError, OSError, LibraryNotFound):  # e.g. a disk that was taken out; "Add folder / archive" explains it
            listing = None
        if listing and not listing.rows:
            listing, web.state.import_progress = None, None
    context = list_context(web, web.state.unpacker.shown(progress.source), progress.values, listing) if listing else {"listing": None}
    return web.render(request, "bulk_progress.html", job=job, finished=True, **context)
