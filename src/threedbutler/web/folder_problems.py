"""Fixing the folder problems that the overview lists (specs/areas/library.md)."""

from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse
from starlette.concurrency import run_in_threadpool

from ..folder_fixes import FixError, create_model_folders, delete_empty_folder, plan_model_folders
from ..ignoring import ask_again
from ..library import CREATE_MODELS, DELETE_FOLDER, LibraryNotFound
from ..settings import SettingsError
from ..text import inner_path, plural
from .addresses import local_target
from .context import WebDep

router = APIRouter()


def problem_label(library, problem) -> str:
    return "the library folder" if problem.path == library.root else inner_path(problem.path, library.root)


def create_label(problem) -> str:
    """FIX-01, NFR-11: the button fits the number of model folders."""
    count = len(plan_model_folders(problem.path))
    return "Create model folder" if count == 1 else f"Create {plural(count, 'model folder')}"


def create_confirmation(library, problem) -> str:
    """FIX-04: the models to create, with their files."""
    plan = plan_model_folders(problem.path)
    parts = [f"{name} with {', '.join(sorted(files))}" for name, files in plan]
    where = problem_label(library, problem)
    if len(plan) == 1:
        return f"Create the model folder {parts[0]} in {where}?"
    return f"Create {plural(len(plan), 'model folder')} in {where}: {'; '.join(parts)}?"


def empty_folders(library) -> list:
    return [p for p in library.problems if p.fix == DELETE_FOLDER]


def delete_all_confirmation(library) -> str:
    folders = empty_folders(library)
    names = ", ".join(inner_path(p.path, library.root) for p in folders)
    return f"Delete {plural(len(folders), 'empty folder')} for good? {names}. It cannot be restored."


@router.post("/problems/fix")
async def problems_fix(request: Request, web: WebDep):
    """FIX-01 to FIX-03, FIX-06; only for problems the list reports, with the fix they offer."""
    library, response = web.library_or_page(request)
    if response:
        return response
    form = await request.form()
    action, key = str(form.get("action", "")), str(form.get("path", ""))
    target = local_target(str(form.get("next", "")))
    reported = {inner_path(p.path, library.root): p for p in library.problems}
    problem = reported.get(key)
    messages: list[tuple[str, str]] = []
    concerned: list[Path] = []  # new folders are adopted only there (Q-438)
    if action == "reveal" and problem and problem.folder_exists:
        try:
            web.opener.reveal(problem.path)
        except OSError as exc:
            what = problem_label(library, problem)
            messages.append(("warning", f"{what} could not be opened in the file manager: {exc.strerror or exc}"))
        web.state.fix_messages = messages
        return RedirectResponse(target + ("&" if "?" in target else "?") + "problems=1#problems", status_code=303)
    if action == "create-models" and problem and problem.fix == CREATE_MODELS:
        try:
            created = create_model_folders(problem.path)
            concerned = created if problem.path == library.root else [problem.path]
            names = ", ".join(c.name for c in created)
            messages.append(("notice", f"Created {plural(len(created), 'model folder')}: {names}."))
        except FixError as exc:
            messages.append(("warning", str(exc)))
    elif action == "delete-folder" and problem and problem.fix == DELETE_FOLDER:
        try:
            delete_empty_folder(library.root, problem.path)
            messages.append(("notice", f"Deleted the empty folder {inner_path(problem.path, library.root)}."))
        except FixError as exc:
            messages.append(("warning", str(exc)))
    elif action == "delete-empty-all" and empty_folders(library):
        deleted = 0
        for each in empty_folders(library):
            try:
                delete_empty_folder(library.root, each.path)
                deleted += 1
            except FixError as exc:
                messages.append(("warning", str(exc)))
        if deleted:
            messages.insert(0, ("notice", f"Deleted {plural(deleted, 'empty folder')}."))
    elif action == "ask-again":  # SPEC-060 SPL-11, SPEC-050 CLN-06, CLN-12
        name, separate = str(form.get("name", "")), form.get("kind") == "separate"
        if separate:
            noted = key in {inner_path(folder, library.root) for folder in library.separate}
        else:
            noted = (key, name) in {(inner_path(folder, library.root), n) for folder, n in library.ignored}
        if not noted:
            return web.render(request, "not_found.html", status_code=404)
        try:
            await run_in_threadpool(ask_again, library.root / key, name, separate)
            concerned = [] if library.root / key == library.root else [library.root / key]
        except OSError as exc:
            messages.append(("warning", f"The note for {name or key} could not be changed: {exc.strerror or exc}"))
    else:
        return web.render(request, "not_found.html", status_code=404)
    try:  # FIX-05: the list shows the new state; new model folders are adopted (ADD-01)
        web.state.rescan(adopt=True, within=concerned)
        web.thumbnails.prune(web.thumbnail_ids())
    except (LibraryNotFound, SettingsError, OSError):
        pass
    web.state.fix_messages = messages
    if target == "/settings":  # the list of ignored files and folders
        return RedirectResponse("/settings?rescanned=1#ignored", status_code=303)
    return RedirectResponse(target + ("&" if "?" in target else "?") + "rescanned=1&problems=1#problems",
                            status_code=303)
