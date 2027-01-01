""""Add model" (specs/areas/adding.md)."""

import json

from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse, RedirectResponse
from starlette.concurrency import run_in_threadpool

from ..category_paths import parse_levels
from ..download_details import link_of, read, title_in
from ..filetypes import FILE_TYPES, is_model_file
from ..importer import UploadedFile, import_model, plan_target, refuse_records
from ..keywords import apply_spellings
from ..known_models import KnownModels, New
from ..library import Library
from ..linkfiles import is_link_file, link_in
from ..naming import sanitize_name
from ..sidecar import read_sidecar
from ..sorting import SEVERAL
from ..text import one_line
from .addresses import path_choices
from .context import LibraryDep, Web, WebDep
from .grouping import group_choices

router = APIRouter()


def name_hint(library: Library, title: str, category: str | None, answer: str | None, group: str) -> str:
    """DLG-33: says so if the folder of a new model or group gets another name than the title. Empty for
    what would be refused, and for "Several unrelated models", where the title becomes a category."""
    title = one_line(title)
    if not title or answer == SEVERAL:
        return ""
    try:
        wanted = sanitize_name(title)
        name = plan_target(library.root, title, parse_levels(category), chosen_group(library, group))[0].name
    except (ValueError, OSError):
        return ""
    if name != wanted:
        return f"The folder will be called “{name}”, because “{wanted}” already exists."
    if name != title:
        return f"The folder will be called “{name}”, because the title is not possible as a folder name."
    return ""


@router.get("/models/folder-name")
def folder_name(request: Request, web: WebDep, title: str = "", category: str = "", answer: str = "", group: str = ""):
    """DLG-33: the hint while the user types."""
    library, response = web.library_or_page(request)
    return JSONResponse({"hint": "" if response else name_hint(library, title, category, answer, group)})


def only_archive(names: list[str]) -> str:
    """ADD-70: the first archive, if there is no model file with it."""
    if any(is_model_file(name) for name in names):
        return ""
    return next((name for name in names if name.lower().endswith(".zip")), "")


def new_model_page(web: Web, request: Request, library: Library, status_code: int = 200, error=None, values=None,
                   archive: str = ""):
    values = values or {}
    group, group_label = known_group(library, values.get("group", ""))
    return web.render(request, "new_model.html", status_code=status_code, error=error, values=values, group=group, archive=archive,
                      category_paths=path_choices(library), group_label=group_label, model_endings=" ".join(FILE_TYPES),
                      name_hint=name_hint(library, values.get("title", ""), values.get("category"), None, group))


def known_group(library: Library, group_id: str) -> tuple[str, str]:
    """DLG-23: the group a form was opened from, with its label; empty if there is none."""
    return next((choice for choice in group_choices(library) if choice[0] == group_id), ("", ""))


def chosen_group(library: Library, group_id: str):
    """DLG-23: the group folder to create a model in, None for none; raises ValueError for an unknown id."""
    if not group_id:
        return None
    group = library.get_group(group_id)
    if group is None:
        raise ValueError("The chosen group no longer exists. Please choose where the model belongs.")
    return group.directory


@router.get("/models/new")
def new_model(request: Request, web: WebDep, library: LibraryDep):
    return new_model_page(web, request, library, values={"group": request.query_params.get("group", "")})


def question(web: Web, request: Request, library: Library, new: list[New], several: bool = False) -> Response:
    """ADD-55: what to ask before the new models are added; no content if there is nothing to ask. For confirm.js."""
    found = KnownModels(library).like(new)
    if not found:
        return Response(status_code=204)
    return web.render(request, "_known_question.html", known=found, several=several)


def named_file(text: str) -> tuple[str, int] | None:
    """The name and size of a chosen file, as confirm.js sends them."""
    try:
        name, size = json.loads(text)
    except ValueError:
        return None
    return (name, size) if isinstance(name, str) and isinstance(size, int) else None


@router.post("/models/new/known")
async def known_model(request: Request, web: WebDep, library: LibraryDep):
    """ADD-55, RDM-10: only the names and sizes of the files are sent, and those that can hold a link themselves."""
    async with request.form() as form:
        files = filter(None, (named_file(str(text)) for text in form.getlist("file")))
        links = str(form.get("source_urls", "")).splitlines()
        uploads = [f for f in form.getlist("files") if hasattr(f, "filename") and f.filename]
        links += [link_in(f.filename, await f.read()) or "" for f in uploads if is_link_file(f.filename)]
        if not any(link.strip() for link in links):
            links = [await run_in_threadpool(lambda: link_of(read(f.filename, f.file) for f in uploads)) or ""]
        return question(web, request, library, [New(str(form.get("title", "")), files, links)])


@router.post("/models/new/found")
async def found_in_files(request: Request):
    """RDM-11, RDM-15: the title and the source link that the chosen files give, for new-model.js; empty if there is none."""
    async with request.form() as form:
        uploads = [f for f in form.getlist("files") if hasattr(f, "filename") and f.filename]
        found = await run_in_threadpool(lambda: [read(f.filename, f.file) for f in uploads])
        return JSONResponse({"title": title_in(found) or "", "link": link_of(found) or ""})


@router.post("/models")
async def create_model(request: Request, web: WebDep, library: LibraryDep):
    form = await request.form()
    values = {k: str(form.get(k, "")) for k in ("title", "keywords", "description", "source_urls", "source_proposed", "group")}
    values["category"] = str(form.get("category", "")).strip()  # DEP-06
    uploads = [f for f in form.getlist("files") if hasattr(f, "filename") and f.filename]
    try:
        refuse_records([f.filename for f in uploads])  # DLG-26, Q-427
        archive = only_archive([f.filename for f in uploads])
        if archive:
            return new_model_page(web, request, library, 400, values=values, archive=archive)
        model_dir = await run_in_threadpool(
            import_model, library.root, values["title"],
            [UploadedFile(f.filename, f.file) for f in uploads],
            category=values["category"], description=values["description"],
            keywords=apply_spellings([values["keywords"]], [k for k, _ in library.keyword_counts()]),  # KEY-04a
            source_urls=values["source_urls"].splitlines(),
            find_link=not values["source_proposed"],  # RDM-15: proposed already, and changed or removed by the user
            group_dir=chosen_group(library, values["group"]))
    except ValueError as error:  # includes ImportRejected
        return new_model_page(web, request, library, 400, str(error), values)
    except OSError as error:  # e.g. a full disk; nothing remains (ADD-45)
        return new_model_page(web, request, library, 400, f"The model could not be added: {error.strerror or error}",
                              values)
    finally:
        for upload in uploads:
            await upload.close()
    web.state.rescan()
    return RedirectResponse(f"/models/{read_sidecar(model_dir).id}", status_code=303)
