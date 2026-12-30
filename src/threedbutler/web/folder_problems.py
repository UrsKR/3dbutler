"""Fixing the folder problems that the overview lists (specs/areas/sorting.md)."""

from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse
from starlette.concurrency import run_in_threadpool

from ..folder_fixes import FixError, create_model_folders, delete_empty_folder, plan_model_folders
from ..ignoring import ask_again, ignore_files
from ..library import CREATE_MODELS, DELETE_FOLDER, LibraryNotFound
from ..settings import SettingsError
from ..text import inner_path, listed, plural
from .addresses import local_target
from .context import LibraryDep, Web, WebDep
from .splitting import SEE_SETTINGS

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


def ignore_confirmation(library, problem) -> str:
    """ZIP-22, FIX-04."""
    them = "it" if len(problem.archives) == 1 else "them"
    return (f"Ignore {listed(problem.archives)} in {problem_label(library, problem)}? 3D Butler neither shows nor reports "
            f"{them} any more.{SEE_SETTINGS}")


def ignored_text(count: int) -> str:
    """ZIP-21, ZIP-22, CLN-29."""
    return f"{plural(count, 'archive')} {'is' if count == 1 else 'are'} ignored now.{SEE_SETTINGS}"


def empty_folders(library) -> list:
    return [p for p in library.problems if p.fix == DELETE_FOLDER]


def delete_all_confirmation(library) -> str:
    folders = empty_folders(library)
    names = ", ".join(inner_path(p.path, library.root) for p in folders)
    return f"Delete {plural(len(folders), 'empty folder')} for good? {names}. It cannot be restored."


Messages = list[tuple[str, str]]


def reveal(web: Web, library, problem) -> Messages:
    """FIX-06."""
    try:
        web.opener.reveal(problem.path)
    except OSError as exc:
        what = problem_label(library, problem)
        return [("warning", f"{what} could not be opened in the file manager: {exc.strerror or exc}")]
    return []


def create_models(library, problem) -> tuple[Messages, list[Path]]:
    """FIX-01; also the folders in which new models are adopted."""
    try:
        created = create_model_folders(problem.path)
    except FixError as exc:
        return [("warning", str(exc))], []
    names = ", ".join(c.name for c in created)
    return ([("notice", f"Created {plural(len(created), 'model folder')}: {names}.")],
            created if problem.path == library.root else [problem.path])


def delete_folder(library, problem) -> Messages:
    """FIX-02."""
    try:
        delete_empty_folder(library.root, problem.path)
    except FixError as exc:
        return [("warning", str(exc))]
    return [("notice", f"Deleted the empty folder {inner_path(problem.path, library.root)}.")]


def delete_all_empty(library) -> Messages:
    """FIX-03."""
    folders = empty_folders(library)
    refused: Messages = []
    for problem in folders:
        try:
            delete_empty_folder(library.root, problem.path)
        except FixError as exc:
            refused.append(("warning", str(exc)))
    deleted = len(folders) - len(refused)
    return ([("notice", f"Deleted {plural(deleted, 'empty folder')}.")] if deleted else []) + refused


def ignore_archives(library, problem) -> Messages:
    """ZIP-22."""
    try:
        ignore_files(problem.path, problem.archives)
    except OSError as exc:
        return [("warning", f"The archives in {problem_label(library, problem)} could not be ignored: {exc.strerror or exc}")]
    return [("notice", ignored_text(len(problem.archives)))]


def is_noted(library, key: str, name: str, separate: bool) -> bool:
    """The list on the page shows this note: a folder kept separate, or an ignored file or folder."""
    if separate:
        return key in {inner_path(folder, library.root) for folder in library.separate}
    return (key, name) in {(inner_path(folder, library.root), n) for folder, n in library.ignored}


async def forget_note(library, key: str, name: str, separate: bool) -> tuple[Messages, list[Path]]:
    """CLN-29; also the folders in which new models are adopted."""
    folder = library.root / key
    try:
        await run_in_threadpool(ask_again, folder, name, separate)
    except OSError as exc:
        return [("warning", f"The note for {name or key} could not be changed: {exc.strerror or exc}")], []
    return [], [] if folder == library.root else [folder]


def back_to_problems(target: str, query: str = "") -> RedirectResponse:
    return RedirectResponse(f"{target}{'&' if '?' in target else '?'}{query}problems=1#problems", status_code=303)


@router.post("/problems/fix")
async def problems_fix(request: Request, web: WebDep, library: LibraryDep):
    """FIX-01 to FIX-03, FIX-06; only for problems the list reports, with the fix they offer."""
    form = await request.form()
    action, key = str(form.get("action", "")), str(form.get("path", ""))
    target = local_target(str(form.get("next", "")))
    here = [p for p in library.problems if inner_path(p.path, library.root) == key]
    problem = here[-1] if here else None
    with_archives = next((p for p in here if p.archives), None)
    note = (key, str(form.get("name", "")), form.get("kind") == "separate")
    messages: Messages
    concerned: list[Path] = []  # new folders are adopted only there (Q-438)
    if action == "reveal" and problem and problem.folder_exists:
        web.state.fix_messages = reveal(web, library, problem)
        return back_to_problems(target)
    if action == "create-models" and problem and problem.fix == CREATE_MODELS:
        messages, concerned = create_models(library, problem)
    elif action == "delete-folder" and problem and problem.fix == DELETE_FOLDER:
        messages = delete_folder(library, problem)
    elif action == "delete-empty-all" and empty_folders(library):
        messages = delete_all_empty(library)
    elif action == "ignore-archives" and with_archives:
        messages = ignore_archives(library, with_archives)
    elif action == "ask-again" and is_noted(library, *note):
        messages, concerned = await forget_note(library, *note)
    else:
        return web.render(request, "not_found.html", status_code=404)
    try:  # FIX-05: the list shows the new state; new model folders are adopted (ADD-01)
        web.state.rescan(adopt=True, within=concerned)
        web.prune_thumbnails()
    except (LibraryNotFound, SettingsError, OSError):
        pass
    web.state.fix_messages = messages
    if target == "/settings":  # the list of ignored files and folders
        return RedirectResponse("/settings?rescanned=1#ignored", status_code=303)
    return back_to_problems(target, "rescanned=1&")
