"""Splitting a model into several (specs/areas/sorting.md)."""

from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse
from starlette.concurrency import run_in_threadpool

from ..filetypes import is_model_file
from ..groups import read_group_record
from ..parts import direct_files
from ..sorting import IGNORE
from ..splitting import (
    DISSOLVE,
    SEPARATE,
    FilesChanged,
    Split,
    SplitModel,
    SplitRefused,
    can_split,
    cannot_dissolve,
    propose_split,
    split_model,
)
from ..splitting import GROUP as AS_GROUP
from ..splitting import stamp as split_stamp
from ..subfolders import in_sub_folder
from ..text import plural
from .addresses import path_query
from .context import Web, WebDep
from .details import details_page

router = APIRouter()

SEE_SETTINGS = " You can change this in the settings."  # SPEC-050 CLN-06


def parent_name(web: Web, folder: Path) -> str:
    """SPL-12: where the models of a dissolved folder go."""
    return "the library folder" if folder.parent == web.state.library().root else f"“{folder.parent.name}”"


def wanted_result(value, folder: Path, *others: str) -> str:
    """The choice in the address, if it is possible for the folder."""
    return value if value in others or (value == DISSOLVE and not cannot_dissolve(folder)) else SEPARATE


def split_page(web: Web, request: Request, model, split: Split, by: str, seen: str, status_code: int = 200,
               error: str | None = None):
    page = f"/models/{model.record.id}"
    return web.render(request, "split.html", status_code=status_code, title=model.record.title,
                      directory=model.directory, action=f"{page}/split", base="?", back=page, split=split, by=by, stamp=seen,
                      is_model_file=is_model_file, error=error, has_details=True, parent=parent_name(web, model.directory),
                      cannot_dissolve=cannot_dissolve(model.directory),
                      sub_folders=any(in_sub_folder(f.name) for f in model.files))


def splittable_or_page(web: Web, request: Request, model_id: str):
    """SPL-01: the model, or the page that says why it cannot be split."""
    library, response = web.library_or_page(request)
    if response:
        return None, response
    model = library.get(model_id)
    if model is None or not model.directory.is_dir():
        return None, web.render(request, "not_found.html", status_code=404)
    if model.group:
        return None, details_page(web, request, library, model, 400, "A member of a group cannot be split.")
    if not can_split(f.name for f in direct_files(model.files)):
        return None, details_page(web, request, library, model, 400, "The names of the model's files are too much "
                                                                "alike to split it into several models.")
    return model, None


def split_messages(split: Split, outcome) -> list[tuple[str, str]]:
    if split.result == DISSOLVE and outcome.left:
        where = f"the folder “{outcome.left.name}”"
        return [("warning", f"{name} could not be deleted and is still in {where}.") for name in outcome.not_deleted
                ] or [("warning", f"The models were moved, but {where} could not be removed.")]
    ignored = sum(1 for choice in split.rest.values() if choice == IGNORE)
    text = f"{plural(ignored, 'file')} {'is' if ignored == 1 else 'are'} ignored now.{SEE_SETTINGS}"
    return ([("notice", text)] if ignored else []) + [
        ("warning", f"{name} could not be deleted and is still in the folder.") for name in outcome.not_deleted]


def dissolved(web: Web, folder: Path, split: Split, outcome) -> list[tuple[str, str]]:
    """SPL-12."""
    if split.result != DISSOLVE or outcome.left:
        return []
    return [("notice", f"{folder.name} was dissolved. Its models are in {parent_name(web, folder)} now.")]


def split_from(form) -> tuple[Split, str]:
    """The split as the page shows it, and how its proposal was made."""
    def values(name: str) -> list[str]:
        return [str(v) for v in form.getlist(name)]

    by = "word" if form.get("by") == "word" else "name"
    models = {key: SplitModel(title.strip(), []) for key, title in
              zip(values("model"), values("title"), strict=False)}
    rest = {}
    for name, to in zip(values("file"), values("to"), strict=False):
        if to in models:
            models[to].files.append(name)
        else:
            rest[name] = to
    split = Split(str(form.get("result", "")), [m for m in models.values() if m.files], rest)
    return split, by


@router.get("/models/{model_id}/split")
def split_get(request: Request, web: WebDep, model_id: str):
    model, response = splittable_or_page(web, request, model_id)
    if response:
        return response
    by = "word" if request.query_params.get("by") == "word" else "name"
    result = wanted_result(request.query_params.get("result"), model.directory, AS_GROUP)
    return split_page(web, request, model, propose_split(model.directory, by, result), by,
                      split_stamp(model.directory))


@router.post("/models/{model_id}/split")
async def split_post(request: Request, web: WebDep, model_id: str):
    """SPL-06: does exactly what the page shows."""
    model, response = splittable_or_page(web, request, model_id)
    if response:
        return response
    form = await request.form()
    split, by = split_from(form)
    seen = str(form.get("stamp", ""))
    try:
        outcome = await run_in_threadpool(split_model, model.directory, split, seen)
    except FilesChanged as exc:
        web.state.rescan()
        fresh = propose_split(model.directory, by, wanted_result(split.result, model.directory, AS_GROUP))
        return split_page(web, request, model, fresh, by, split_stamp(model.directory), 409,
                          f"{exc} Please check the new proposal.")
    except SplitRefused as exc:
        return split_page(web, request, model, split, by, seen, 400, str(exc))
    web.state.rescan()
    web.thumbnails.prune(web.thumbnail_ids())  # PRV-13
    if split.result == AS_GROUP:
        return RedirectResponse(f"/groups/{read_group_record(outcome.directory).id}", status_code=303)
    web.state.fix_messages = [*dissolved(web, model.directory, split, outcome), *split_messages(split, outcome)]
    level = outcome.directory.relative_to(web.state.library().root).parts
    return RedirectResponse(path_query(level) if level else "/", status_code=303)
