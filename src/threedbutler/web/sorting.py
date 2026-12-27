""""What is this folder?" (specs/areas/sorting.md)."""

from pathlib import Path
from urllib.parse import urlencode

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse
from starlette.concurrency import run_in_threadpool

from ..filetypes import is_model_file
from ..library import Question, Reason
from ..sidecar import SIDECAR_NAME
from ..sorting import GROUP as MAKE_GROUP
from ..sorting import (
    IGNORE,
    ONE,
    SEVERAL,
    AnswerRefused,
    look,
    losses,
)
from ..sorting import answer as give_answer
from ..splitting import (
    DISSOLVE,
    SEPARATE,
    FilesChanged,
    Split,
    SplitRefused,
    cannot_dissolve,
    propose_split,
    split_model,
)
from ..splitting import stamp as split_stamp
from ..text import inner_path
from .context import Web, WebDep
from .splitting import (
    SEE_SETTINGS,
    dissolved,
    parent_name,
    split_from,
    split_messages,
    wanted_result,
)

router = APIRouter()


def questions_of(library) -> dict[str, Question]:
    """The unclear folders by their path in the library, in the order in which they are asked about."""
    return {inner_path(q.path, library.root): q for q in library.questions}


def order(key: str) -> list[str]:
    return key.casefold().split("/")


def sort_page(web: Web, request: Request, library, key: str | None, status_code: int = 200, error: str | None = None,
              chosen: str | None = None):
    """CLN-02: the question about the folder, or the end of the list."""
    questions = questions_of(library)
    view = look(library.root, questions[key]) if key else None
    messages, web.state.fix_messages = web.state.fix_messages, []
    keys = list(questions)
    return web.render(request, "sort.html", status_code=status_code, library=library, key=key, view=view, error=error,
                      messages=messages, total=len(keys), position=keys.index(key) + 1 if key else 0,
                      chosen=view.preselected if view and chosen is None else chosen, losses=losses)


@router.get("/sort")
def sort_get(request: Request, web: WebDep, at: str = "", after: str = ""):
    library, response = web.library_or_page(request)
    if response:
        return response
    keys = list(questions_of(library))
    if at and at not in keys:
        return web.render(request, "not_found.html", status_code=404)
    try:
        return sort_page(web, request, library, at or next((k for k in keys if order(k) > order(after) or not after), None))
    except OSError:  # gone since the library was read
        web.state.rescan()
        return RedirectResponse("/", status_code=303)


@router.post("/sort")
async def sort_post(request: Request, web: WebDep):
    """CLN-03, CLN-04, CLN-07: carries out the answer, or shows first what it splits or loses."""
    library, response = web.library_or_page(request)
    if response:
        return response
    form = await request.form()
    key, what, stamp = (str(form.get(name, "")) for name in ("path", "answer", "stamp"))
    questions = questions_of(library)
    if key not in questions:
        return web.render(request, "not_found.html", status_code=404)
    try:
        view = look(library.root, questions[key])
        if what not in view.answers:
            return sort_page(web, request, library, key, 400, "Please choose what the folder is.")
        if what == ONE and view.question.reason is Reason.MODELS:
            return RedirectResponse("/combine?" + urlencode({"path": key}), status_code=303)
        if what == SEVERAL and view.question.reason not in (Reason.KINDS, Reason.MODELS):
            return RedirectResponse("/sort/split?" + urlencode({"path": key}), status_code=303)
        if view.stamp == stamp and losses(view, what) and not form.get("confirmed"):
            return web.render(request, "sort_confirm.html", answer=what, key=key, view=view, lost=losses(view, what))
    except OSError:
        web.state.rescan()
        return RedirectResponse("/sort", status_code=303)
    try:
        await run_in_threadpool(give_answer, library.root, questions[key], what, library.adoption_label, stamp)
    except AnswerRefused as exc:
        web.state.rescan()
        if key not in questions_of(web.state.library()):
            web.state.fix_messages = [("warning", str(exc))]
            return RedirectResponse("/sort", status_code=303)
        return sort_page(web, request, web.state.library(), key, 409, f"{exc} Please check the folder again.", what)
    now = {ONE: "one model", MAKE_GROUP: "a group", IGNORE: "ignored", SEVERAL: "a category with separate models"}
    text = f"{view.question.path.name} is {now[what]} now."
    if what == SEVERAL and view.question.reason is Reason.MODELS:
        text = f"The models in {view.question.path.name} stay separate."
    if what in (IGNORE, SEVERAL):
        text += SEE_SETTINGS
    web.state.fix_messages = [("notice", text)]
    web.state.rescan(adopt=what == SEVERAL, within=[view.question.path])  # its sub-folders are adopted like new folders
    web.thumbnails.prune(web.thumbnail_ids())  # PRV-13
    return RedirectResponse("/sort?" + urlencode({"after": key}), status_code=303)


@router.get("/sort/confirm")
def sort_confirm(request: Request, web: WebDep, path: str = "", answer: str = ""):
    """CLN-07 as a page of its own, shown in a dialog over the question (SPEC-061 DLG-01)."""
    library, response = web.library_or_page(request)
    if response:
        return response
    question = questions_of(library).get(path)
    try:
        view = look(library.root, question) if question else None
        if view and answer in view.answers and (lost := losses(view, answer)):
            return web.render(request, "sort_confirm.html", answer=answer, key=path, view=view, lost=lost)
    except OSError:
        pass
    return web.render(request, "not_found.html", status_code=404)


@router.post("/sort/reveal")
async def sort_reveal(request: Request, web: WebDep):
    library, response = web.library_or_page(request)
    if response:
        return response
    key = str((await request.form()).get("path", ""))
    question = questions_of(library).get(key)
    if question is None:
        return web.render(request, "not_found.html", status_code=404)
    try:
        web.opener.reveal(question.path)
    except OSError as exc:
        web.state.fix_messages = [("warning", f"{key} could not be opened in the file manager: {exc.strerror or exc}")]
    return RedirectResponse("/sort?" + urlencode({"at": key}), status_code=303)


def folder_to_split(web: Web, request: Request, key: str):
    """CLN-03: an unclear folder with files of its own that may hold several models, or the page to show."""
    library, response = web.library_or_page(request)
    if response:
        return None, response
    question = questions_of(library).get(key)
    try:
        if question and question.reason not in (Reason.KINDS, Reason.MODELS) and SEVERAL in look(library.root, question).answers:
            return question.path, None
    except OSError:
        pass
    return None, web.render(request, "not_found.html", status_code=404)


def folder_split_page(web: Web, request: Request, key: str, folder: Path, split: Split, by: str, seen: str,
                      status_code: int = 200, error: str | None = None):
    return web.render(request, "split.html", status_code=status_code, split=split, by=by, stamp=seen, error=error,
                      title=folder.name, directory=folder, action="/sort/split", folder_key=key,
                      base="/sort/split?" + urlencode({"path": key}) + "&", back="/sort?" + urlencode({"at": key}),
                      is_model_file=is_model_file, sub_folders=True, parent=parent_name(web, folder),
                      cannot_dissolve=cannot_dissolve(folder), has_details=(folder / SIDECAR_NAME).is_file())


@router.get("/sort/split")
def sort_split_get(request: Request, web: WebDep, path: str = ""):
    folder, response = folder_to_split(web, request, path)
    if response:
        return response
    by = "word" if request.query_params.get("by") == "word" else "name"
    result = wanted_result(request.query_params.get("result"), folder)
    return folder_split_page(web, request, path, folder, propose_split(folder, by, result), by, split_stamp(folder))


@router.post("/sort/split")
async def sort_split_post(request: Request, web: WebDep):
    """CLN-03: "Several models", with the split the page shows; the rescan adopts the sub-folders."""
    form = await request.form()
    key = str(form.get("path", ""))
    folder, response = folder_to_split(web, request, key)
    if response:
        return response
    split, by = split_from(form)
    if split.result != DISSOLVE:  # SPL-12; a group is an answer of its own
        split.result = SEPARATE
    seen = str(form.get("stamp", ""))
    try:
        outcome = await run_in_threadpool(split_model, folder, split, seen, web.state.library().adoption_label, 1)
    except FilesChanged as exc:
        web.state.rescan()
        fresh = propose_split(folder, by, wanted_result(split.result, folder))
        return folder_split_page(web, request, key, folder, fresh, by, split_stamp(folder), 409,
                                 f"{exc} Please check the new proposal.")
    except SplitRefused as exc:
        return folder_split_page(web, request, key, folder, split, by, seen, 400, str(exc))
    web.state.rescan(adopt=True, within=outcome.moved if split.result == DISSOLVE else [folder])
    web.thumbnails.prune(web.thumbnail_ids())  # PRV-13
    category = [("notice", f"{folder.name} is a category with separate models now.")]
    web.state.fix_messages = [*(category if split.result == SEPARATE else dissolved(web, folder, split, outcome)),
                              *split_messages(split, outcome)]
    return RedirectResponse("/sort?" + urlencode({"after": key}), status_code=303)
