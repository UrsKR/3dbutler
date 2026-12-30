""""What is this folder?" (specs/areas/sorting.md)."""

from pathlib import Path
from urllib.parse import urlencode

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse
from starlette.concurrency import run_in_threadpool

from ..archive_folders import (
    NothingChosen,
    answer_archives,
    delete_archives,
    free_room,
    outcome,
)
from ..filetypes import is_model_file
from ..ignoring import kept_separate
from ..library import Question, Reason
from ..sidecar import SIDECAR_NAME
from ..sorting import GROUP as MAKE_GROUP
from ..sorting import (
    IGNORE,
    ONE,
    SEVERAL,
    UNPACK,
    AnswerRefused,
    FolderChanged,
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
from .context import LibraryDep, Web, WebDep
from .folder_problems import ignored_text
from .splitting import (
    SEE_SETTINGS,
    dissolved,
    parent_name,
    split_from,
    split_messages,
    wanted_result,
)

router = APIRouter()
TO_SPLIT = (Reason.OWN_FILES, Reason.INNER_MODEL)  # the files are split first (CLN-03)


def questions_of(library) -> dict[str, Question]:
    """The unclear folders by their path in the library, in the order in which they are asked about."""
    return {inner_path(q.path, library.root): q for q in library.questions}


def order(key: str) -> list[str]:
    return key.casefold().split("/")


def sort_page(web: Web, request: Request, library, key: str | None, status_code: int = 200, error: str | None = None,
              chosen: str | None = None, ticked: list[str] | None = None, delete: bool = False):
    """CLN-02: the question about the folder, or the end of the list. ticked and delete: what was chosen for its archives
    before; None is the proposal (ZIP-13)."""
    questions = questions_of(library)
    view = look(library.root, questions[key]) if key else None
    messages, web.state.fix_messages = web.state.fix_messages, []
    keys = list(questions)
    archives = {}
    if view and view.archives:
        archives = {"ticked": [a.name for a in view.archives if a.flaw is None] if ticked is None else ticked, "delete": delete,
                    "free": free_room(view.question.path), "outcome": outcome(view)}
    return web.render(request, "sort.html", status_code=status_code, library=library, key=key, view=view, error=error,
                      messages=messages, total=len(keys), position=keys.index(key) + 1 if key else 0,
                      chosen=view.preselected if view and chosen is None else chosen, losses=losses, **archives)


@router.get("/sort")
def sort_get(request: Request, web: WebDep, library: LibraryDep, at: str = "", after: str = ""):
    keys = list(questions_of(library))
    if at and at not in keys:
        return web.render(request, "not_found.html", status_code=404)
    try:
        return sort_page(web, request, library, at or next((k for k in keys if order(k) > order(after) or not after), None))
    except OSError:  # gone since the library was read
        web.state.rescan()
        return RedirectResponse("/", status_code=303)


@router.post("/sort")
async def sort_post(request: Request, web: WebDep, library: LibraryDep):
    """CLN-03, CLN-04, CLN-07: carries out the answer, or shows first what it splits or loses."""
    form = await request.form()
    key, what, stamp = (str(form.get(name, "")) for name in ("path", "answer", "stamp"))
    questions = questions_of(library)
    if key not in questions:
        return web.render(request, "not_found.html", status_code=404)
    archives = questions[key].reason is Reason.ARCHIVES
    ticked, delete = [str(name) for name in form.getlist("archive")] if archives else None, bool(form.get("delete"))
    try:
        view = look(library.root, questions[key])
        if what not in view.answers:
            return sort_page(web, request, library, key, 400, "Please choose what the folder is.", ticked=ticked, delete=delete)
        if what == ONE and view.question.reason is Reason.MODELS:
            return RedirectResponse("/combine?" + urlencode({"path": key}), status_code=303)
        if what == SEVERAL and view.question.reason in TO_SPLIT:
            return RedirectResponse("/sort/split?" + urlencode({"path": key}), status_code=303)
        if view.stamp == stamp and losses(view, what) and not form.get("confirmed"):
            return web.render(request, "sort_confirm.html", answer=what, key=key, view=view, lost=losses(view, what))
    except OSError:
        web.state.rescan()
        return RedirectResponse("/sort", status_code=303)
    if archives and what != IGNORE:
        return await unpack_and_answer(web, request, library, questions[key], key, what, stamp, ticked, delete)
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
    web.prune_thumbnails()
    return RedirectResponse("/sort?" + urlencode({"after": key}), status_code=303)


async def unpack_and_answer(web: Web, request: Request, library, question: Question, key: str, what: str, stamp: str,
                            ticked: list[str], delete: bool):
    """ZIP-12, ZIP-13, ZIP-18."""
    folder = question.path
    try:
        unpacked, ignored = await run_in_threadpool(answer_archives, library.root, question, what, ticked,
                                                    library.adoption_label, stamp, not delete)
    except (AnswerRefused, OSError) as exc:
        web.state.rescan()
        fresh, error = web.state.library(), str(exc) if isinstance(exc, AnswerRefused) else f"{folder.name} could not be read."
        if key not in questions_of(fresh):
            web.state.fix_messages = [("warning", error)]
            return RedirectResponse("/sort", status_code=303)
        if isinstance(exc, FolderChanged):  # the ticks may stand for other archives now
            return sort_page(web, request, fresh, key, 409, f"{error} Please check the folder again.", what)
        return sort_page(web, request, fresh, key, 400 if isinstance(exc, NothingChosen) else 409, error, what, ticked, delete)
    left = await run_in_threadpool(delete_archives, unpacked) if delete else []
    web.state.rescan(adopt=what in (SEVERAL, UNPACK), within=[folder])
    web.prune_thumbnails()
    open_again = key in questions_of(web.state.library())  # ZIP-12: the content is unclear
    if open_again:
        text = f"Unpacked {unpacked[0].name}."
    elif what == ONE or (folder / SIDECAR_NAME).is_file():
        text = f"{folder.name} is one model now."
    elif what == MAKE_GROUP:
        text = f"{folder.name} is a group now."
    else:
        text = f"{folder.name} is a category with separate models now."
        text += f" {ignored_text(len(unpacked))}" if ignored else SEE_SETTINGS if kept_separate(folder) else ""
    web.state.fix_messages = [("notice", text), *(("warning", reason) for reason in left)]
    return RedirectResponse("/sort?" + urlencode({"at" if open_again else "after": key}), status_code=303)


@router.get("/sort/confirm")
def sort_confirm(request: Request, web: WebDep, library: LibraryDep, path: str = "", answer: str = ""):
    """CLN-07 as a page of its own, shown in a dialog over the question (DLG-01)."""
    question = questions_of(library).get(path)
    try:
        view = look(library.root, question) if question else None
        if view and answer in view.answers and (lost := losses(view, answer)):
            return web.render(request, "sort_confirm.html", answer=answer, key=path, view=view, lost=lost)
    except OSError:
        pass
    return web.render(request, "not_found.html", status_code=404)


@router.post("/sort/reveal")
async def sort_reveal(request: Request, web: WebDep, library: LibraryDep):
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
        if question and question.reason in TO_SPLIT and SEVERAL in look(library.root, question).answers:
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
    if split.result != DISSOLVE:  # SPL-04; a group is an answer of its own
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
    web.prune_thumbnails()
    category = [("notice", f"{folder.name} is a category with separate models now.")]
    web.state.fix_messages = [*(category if split.result == SEPARATE else dissolved(web, folder, split, outcome)),
                              *split_messages(split, outcome)]
    return RedirectResponse("/sort?" + urlencode({"after": key}), status_code=303)
