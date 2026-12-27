""""Add model" (specs/areas/adding.md)."""

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, RedirectResponse
from starlette.concurrency import run_in_threadpool

from ..category_paths import parse_levels
from ..filetypes import FILE_TYPES
from ..importer import UploadedFile, import_model, plan_target, refuse_records
from ..keywords import apply_spellings
from ..library import Library
from ..naming import sanitize_name
from ..sidecar import read_sidecar
from ..sorting import SEVERAL
from ..text import one_line
from .addresses import path_choices, typed_path
from .context import Web, WebDep
from .grouping import group_choices

router = APIRouter()


def name_hint(library: Library, title: str, category: str | None, answer: str | None, group: str) -> str:
    """SPEC-061 DLG-33: says so if the folder of a new model or group gets another name than the title. Empty for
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


def new_model_page(web: Web, request: Request, library: Library, status_code: int = 200, error=None, values=None):
    values = values or {}
    group, group_label = known_group(library, values.get("group", ""))
    return web.render(request, "new_model.html", status_code=status_code, error=error, values=values, group=group,
                      category_paths=path_choices(library), group_label=group_label, model_endings=" ".join(FILE_TYPES),
                      name_hint=name_hint(library, values.get("title", ""), values.get("category"), None, group))


def known_group(library: Library, group_id: str) -> tuple[str, str]:
    """SPEC-061 DLG-23, DLG-35: the group a form was opened from, with its label; empty if there is none."""
    return next((choice for choice in group_choices(library) if choice[0] == group_id), ("", ""))


def chosen_group(library: Library, group_id: str):
    """MEM-04: the group folder to create a model in, None for none; raises ValueError for an unknown id."""
    if not group_id:
        return None
    group = library.get_group(group_id)
    if group is None:
        raise ValueError("The chosen group no longer exists. Please choose where the model belongs.")
    return group.directory


@router.get("/models/new")
def new_model(request: Request, web: WebDep):
    library, response = web.library_or_page(request)
    if response:
        return response
    return new_model_page(web, request, library, values={"group": request.query_params.get("group", "")})


@router.post("/models")
async def create_model(request: Request, web: WebDep):
    library, response = web.library_or_page(request)
    if response:
        return response
    form = await request.form()
    values = {k: str(form.get(k, "")) for k in ("title", "keywords", "description", "source_urls", "group")}
    values["category"] = typed_path(form)  # SPEC-048 DEP-06
    uploads = [f for f in form.getlist("files") if hasattr(f, "filename") and f.filename]
    try:
        refuse_records([f.filename for f in uploads])  # DLG-26, Q-427
        model_dir = await run_in_threadpool(
            import_model, library.root, values["title"],
            [UploadedFile(f.filename, f.file) for f in uploads],
            category=values["category"], description=values["description"],
            keywords=apply_spellings([values["keywords"]], [k for k, _ in library.keyword_counts()]),  # KEY-04a
            source_urls=values["source_urls"].splitlines(),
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
