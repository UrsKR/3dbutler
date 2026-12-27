"""Web user interface (FastAPI, server-rendered with htmx).

Step 1: overview (SPEC-005), settings and first start (SPEC-011), import dialog
(SPEC-004), minimal details page (OVR-03), local-only protection (NFR-07, ADR-0001).
"""

import contextlib
import re
import secrets
import threading
from functools import partial
from pathlib import Path
from urllib.parse import urlencode, urlparse

from fastapi import FastAPI, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.responses import (
    FileResponse,
    JSONResponse,
    PlainTextResponse,
    RedirectResponse,
    Response,
)
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.concurrency import run_in_threadpool

from .. import __version__
from ..bulk_import import BulkJob, Progress, check_bulk_source, preview_bulk
from ..category_paths import describe_path, parse_levels, resolve_levels
from ..combining import SINGLE, CombineRefused, ModelsChanged, combine
from ..combining import propose as propose_one
from ..creators import OWN_CREATION, is_own_creation
from ..deleting import (
    DeleteFailed,
    delete_file,
    delete_group,
    delete_model,
    forget_model,
    not_shown,
    remove_if_empty,
)
from ..discovery import LABEL
from ..editing import (
    GROUP_FIELDS,
    MODEL_FIELDS,
    ConcurrentChange,
    InvalidSourceLinks,
    change_field,
    change_part_names,
    read_field,
)
from ..files import add_files, left_out
from ..filetypes import (
    FILE_TYPES,
    FileCategory,
    format_name,
    is_image,
    is_model_file,
    model_types_text,
    type_key,
    type_label,
)
from ..folder_fixes import (
    FixError,
    create_member_folders,
    plan_member_folders,
    staying_files,
)
from ..folder_import import import_folder, preview_folder, typed_folder, values_of
from ..gcode import print_details
from ..groups import (
    forget_member,
    noun,
    read_group_record,
    read_record,
    write_group_record,
)
from ..import_details import one_model
from ..import_rows import BulkCandidate, find, rows
from ..importer import ImportRejected, UploadedFile, import_model, plan_target, refuse_records
from ..keywords import (
    apply_spellings,
)
from ..launchers import Launchers
from ..library import (
    FileEntry,
    Library,
    LibraryNotFound,
    Question,
    Reason,
    is_record_name,
    list_files,
)
from ..licenses import SUGGESTIONS as LICENSE_SUGGESTIONS
from ..licenses import foundry_initial
from ..licenses import recognise as recognise_license
from ..linkfiles import is_web_url
from ..naming import sanitize_name
from ..parts import (
    InvalidPartNames,
    PartChanges,
    direct_files,
    group_by_part,
    is_single_part,
    missing_part_names,
    part_names,
    rename_note,
    rule_zero_note,
    short_names,
    shown_part_names,
    sorted_files,
)
from ..picker import BrowserPicker, PathPicker
from ..preview import (
    InvalidThumbnail,
    ThumbnailCache,
    automatic_order_text,
    can_be_thumbnail,
    file_in_view,
    is_previewable,
    picture_program,
    preview_format,
    preview_types_text,
    stored_picture,
    too_large,
)
from ..renaming import RenameFailed, apply_rename, plan_rename
from ..settings import SettingsError, default_cache_dir
from ..sidecar import SIDECAR_NAME, SidecarError, now_iso, read_sidecar, write_sidecar
from ..sorting import GROUP as MAKE_GROUP
from ..sorting import IGNORE, ONE, SEVERAL, AnswerRefused, look, losses
from ..sorting import answer as give_answer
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
from ..system import Opener, SystemOpener, is_program_file
from ..text import inner_path, one_line, plural
from ..tidying import plan_tidy, plan_tidy_file, tidied_along, tidy_names, tidy_offered
from . import (
    application,
    categories,
    folder_problems,
    grouping,
    guidance,
    keywords,
    overview,
    settings,
)
from .addresses import path_choices, path_query, typed_path
from .combining import level_to_combine
from .context import Web
from .folder_problems import (
    create_confirmation,
    create_label,
    delete_all_confirmation,
    empty_folders,
    problem_label,
)
from .formats import WEB_DIR, card_count, day, filesize, static_url, timestamp
from .grouping import group_choices
from .overview import VIEW_COOKIE  # noqa: F401 (tests import it from here)
from .previews import (
    file_media_type,
    picture_url,
    thumbnail,
    thumbnail_file,
    with_stored_gcode_picture,
)
from .record_errors import not_saved, reason
from .state import AppState

LOCAL_HOSTS = {"127.0.0.1", "localhost", "[::1]"}
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


# DET-04, DET-16: sections of the file list, in display order
FILE_SECTIONS = [(FileCategory.CAD, "cad", "CAD files"), (FileCategory.PRINTABLE, "printable", "Printable files"),
                 ("images", "images", "Images"), (FileCategory.OTHER, "other", "Other files")]  # SPEC-046 IMG-07


def in_section(entry, section) -> bool:
    """DET-04 with SPEC-046 IMG-07: images are other files with a group of their own, before the others."""
    if section == "images":
        return entry.category is FileCategory.OTHER and is_image(entry.name)
    if section is FileCategory.OTHER:
        return entry.category is FileCategory.OTHER and not is_image(entry.name)
    return entry.category is section


SEE_SETTINGS = " You can change this in the settings."  # SPEC-050 CLN-06


def _host_name(host_header: str) -> str:
    if host_header.startswith("["):
        return host_header.split("]")[0] + "]"
    return host_header.rsplit(":", 1)[0]


def create_app(config_dir: Path, library_override: Path | None = None,
               picker: PathPicker | None = None, opener: Opener | None = None,
               cache_dir: Path | None = None, launchers: Launchers | None = None,
               packaged: bool = False) -> FastAPI:
    app = FastAPI(title="3D Butler", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.launchers = launchers or Launchers()  # SPEC-016 LCH-06, LCH-12: platform layer, replaceable in tests
    app.state.quit = None  # LCH-08: set by the server that runs this app (cli.AppServer)
    app.state.window_front = None  # SPEC-039 WIN-02: set while the app is shown in its own window (cli.run_window)
    app.state.packaged = packaged  # SPEC-038 APP-03: the downloaded application has no launcher to create
    picker = picker or BrowserPicker()  # ADR-0002: the one place where the picker is chosen
    opener = opener or SystemOpener()  # FIL-09, FIL-10: platform layer, replaceable in tests
    state = AppState(config_dir, library_override)
    thumbnails = ThumbnailCache(cache_dir or default_cache_dir())  # LIB-09, SPEC-009 D-1
    app.state.butler = state
    try:
        app.state.library_root = state.library_root()
    except SettingsError:
        app.state.library_root = library_override

    templates = Jinja2Templates(directory=WEB_DIR / "templates")
    templates.env.filters["filesize"] = filesize
    templates.env.filters["plural"] = plural  # NFR-11
    templates.env.filters["path_query"] = path_query  # SPEC-048 DEP-05
    templates.env.globals["describe_path"] = lambda text: describe_path(state.library().root, text)  # DEP-13
    templates.env.filters["inner_path"] = inner_path  # NFR-13
    templates.env.filters["license_info"] = recognise_license  # SPEC-036 LCS-01
    templates.env.filters["foundry_initial"] = foundry_initial  # SPEC-036 LCS-12
    templates.env.tests["own_creation"] = is_own_creation  # SPEC-031 OWN-01
    templates.env.globals["own_creation"] = OWN_CREATION  # SPEC-031 OWN-02, OWN-03
    templates.env.globals["license_suggestions"] = LICENSE_SUGGESTIONS  # SPEC-036 LCS-06
    templates.env.filters["timestamp"] = timestamp
    templates.env.filters["day"] = day
    app.state.templates = templates
    templates.env.globals["static"] = static_url
    templates.env.globals["version"] = __version__
    instance = secrets.token_hex(16)  # SPEC-016 LCH-14: tells a restarted 3D Butler from one out of reach
    templates.env.globals["instance"] = instance
    templates.env.globals.update(model_types=model_types_text(), preview_types=preview_types_text(),
                                 automatic_order=automatic_order_text())  # SPEC-020: texts follow the registry
    templates.env.globals["answer_names"] = {  # SPEC-050 CLN-03, SPEC-061 DLG-39: the same everywhere
        ONE: "One model", SEVERAL: "Several unrelated models", MAKE_GROUP: "A group of related models"}
    templates.env.globals["liveness_interval"] = 5000  # LCH-14: milliseconds between checks
    templates.env.globals["card_count"] = card_count
    templates.env.globals.update(problem_label=problem_label, create_label=create_label,
                                 create_confirmation=create_confirmation,
                                 empty_folders=empty_folders, delete_all_confirmation=delete_all_confirmation)

    web = Web(app=app, state=state, templates=templates, thumbnails=thumbnails, picker=picker, opener=opener,
              packaged=packaged, instance=instance)
    app.state.web = web
    templates.env.globals["thumbnail"] = lambda entry: thumbnail(web, entry)

    for area in (overview, folder_problems, settings, guidance, application, categories, grouping, keywords):
        app.include_router(area.router)
    app.mount("/static", StaticFiles(directory=WEB_DIR / "static"), name="static")

    @app.get("/license-buttons/standard-license/{initial}.svg")
    def standard_license_button(initial: str):
        """SPEC-036 LCS-12: the Standard License button with the foundry's initial in the circle."""
        if not re.fullmatch(r"[A-Z0-9]", initial):
            return PlainTextResponse("Not found", status_code=404)
        plain = (WEB_DIR / "static" / "standard-license.svg").read_text(encoding="utf-8")
        start = plain.index('<text id="initial"')
        end = plain.index("></text>", start) + 1
        return Response(plain[:end] + initial + plain[end:], media_type="image/svg+xml")

    @app.exception_handler(404)
    async def unknown_address(request: Request, exc):
        """GDE-18: the same page as for a model or group that is gone."""
        if request.url.path.startswith(("/api/", "/static/")):
            return await http_exception_handler(request, exc)
        return web.render(request, "not_found.html", status_code=404)

    @app.middleware("http")
    async def local_only(request: Request, call_next):
        """Reject foreign Host headers (DNS rebinding) and cross-site writes (CSRF)."""
        host = request.headers.get("host", "")
        if _host_name(host) not in LOCAL_HOSTS:
            return PlainTextResponse("3D Butler only answers requests for 127.0.0.1.", status_code=400)
        if request.method not in SAFE_METHODS:
            origin = request.headers.get("origin")
            if origin and urlparse(origin).netloc != host:
                return PlainTextResponse("Cross-site request refused.", status_code=403)
            if request.headers.get("sec-fetch-site") == "cross-site":
                return PlainTextResponse("Cross-site request refused.", status_code=403)
        response = await call_next(request)
        if response.status_code == 303 and request.method not in SAFE_METHODS and request.headers.get("x-dialog"):
            # SPEC-061: page-dialog.js decides; following the redirect would use up the messages of the next page
            return Response(status_code=204, headers={"X-Location": response.headers["location"]})
        return response

    # --- import dialog -------------------------------------------------------------------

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

    @app.get("/models/folder-name")
    def folder_name(request: Request, title: str = "", category: str = "", answer: str = "", group: str = ""):
        """DLG-33: the hint while the user types."""
        library, response = web.library_or_page(request)
        return JSONResponse({"hint": "" if response else name_hint(library, title, category, answer, group)})

    def new_model_page(request: Request, library: Library, status_code: int = 200, error=None, values=None):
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

    @app.get("/models/new")
    def new_model(request: Request):
        library, response = web.library_or_page(request)
        if response:
            return response
        return new_model_page(request, library, values={"group": request.query_params.get("group", "")})

    @app.post("/models")
    async def create_model(request: Request):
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
            return new_model_page(request, library, 400, str(error), values)
        except OSError as error:  # e.g. a full disk; nothing remains (ADD-45)
            return new_model_page(request, library, 400, f"The model could not be added: {error.strerror or error}",
                                  values)
        finally:
            for upload in uploads:
                await upload.close()
        state.rescan()
        return RedirectResponse(f"/models/{read_sidecar(model_dir).id}", status_code=303)

    # --- import folder (SPEC-004 ADD-40 to ADD-47) ---------------------------------------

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

    def import_folder_page(request: Request, library: Library, path: str, values: dict | None,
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
                          last=state.bulk_job, group=group, group_label=group_label,
                          category_paths=path_choices(library))  # SPEC-048 DEP-06

    def file_type(name: str) -> str:
        key = type_key(name)
        return type_label(key) if key else "other file"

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

    def shows_list(library: Library, path: str) -> bool:
        """ADD-48, SPEC-050 CLN-18: the folder is neither a model nor unclear itself, or is being worked through."""
        if progress_of(path):
            return True
        try:
            if not Path(path).expanduser().is_dir() or has_model_files(path):
                return False
            return chosen_folder(library, path, None, None, "") is None
        except (ValueError, OSError):
            return True  # the list explains it

    @app.get("/models/import-folder")
    def import_folder_get(request: Request):
        library, response = web.library_or_page(request)
        if response:
            return response
        params = request.query_params
        path = typed_folder(params.get("path", ""))
        group = params.get("group", "")
        if web.state.import_running():
            return RedirectResponse("/models/bulk-import/progress", status_code=303)
        if group or params.get("all"):  # "Show all folders again"
            state.import_progress = None
        if path and shows_list(library, path):
            if group:  # SPEC-035 MEM-04
                return import_folder_page(request, library, path, None, 400, not_into_group(path), group)
            page = bulk_page(request, path, list_values(params, path))
            if request.headers.get("x-dialog") and page.status_code == 200:  # SPEC-061 DLG-34: a page of its own
                return Response(status_code=204, headers={"X-Location": f"{request.url.path}?{request.url.query}"})
            return page
        return import_folder_page(request, library, path, folder_values(params), group=group,
                                  answer=params.get("answer"))

    @app.post("/models/import-folder")
    async def import_folder_post(request: Request):
        library, response = web.library_or_page(request)
        if response:
            return response
        form = await request.form()
        path = typed_folder(str(form.get("path", "")))
        group = str(form.get("group", ""))
        answer = str(form["answer"]) if "answer" in form else None
        if not path:
            return import_folder_page(request, library, path, None, 400, "Please choose a folder.", group)
        values = folder_values(form)
        if values is None:  # ADD-41: nothing is written for a folder whose preview was not shown
            return import_folder_page(request, library, path, None, group=group)
        source = Path(path).expanduser()
        try:
            row = await run_in_threadpool(chosen_folder, library, path, values, answer, group)
            if group and (answer not in (None, ONE) or row is None and not has_model_files(path)):  # MEM-04
                return import_folder_page(request, library, path, values, 400, not_into_group(path), group, answer)
            if row and not row.answer:  # SPEC-050 CLN-18
                return import_folder_page(request, library, path, values, 400, "Please choose what the folder is.", group)
            if row and row.answer != ONE:  # runs as the list import does (GRP-31)
                if web.state.import_running():
                    return RedirectResponse("/models/bulk-import/progress", status_code=303)
                return start_import(library, [row], [], 0, Progress(source, base=(*row.path, row.title)))
            details = row.plan.details if row else one_model(source)
            details.spell({k.casefold(): k for k, _ in library.keyword_counts()})  # KEY-04a
            model_dir = await run_in_threadpool(import_folder, library.root, source, **values, details=details,
                                                group_dir=chosen_group(library, group), whole=row is not None)
        except ValueError as exc:  # includes ImportRejected
            return import_folder_page(request, library, path, values, 400, str(exc), group, answer)
        except OSError as exc:  # e.g. unreadable file or full disk; nothing remains (ADD-45)
            return import_folder_page(request, library, path, values, 400,
                                      f"The folder could not be imported: {exc.strerror or exc}", group, answer)
        state.add(model_dir)
        return RedirectResponse(f"/models/{read_sidecar(model_dir).id}", status_code=303)

    # --- bulk import (SPEC-004 ADD-20 to ADD-25, ADD-27, ADD-28; Q-119 option B) ------------------

    def list_values(data, path: str) -> dict:
        """The list's settings (Q-119 B), or the one group's values (GRP-28; None: proposed as in ADD-42)."""
        if data.get("as_group") == "1":
            if data.get("grouped") == path and "title" in data:
                return {"as_group": True, **{k: str(data.get(k, "")) for k in ("title", "category", "subcategory")}}
            return {"as_group": True}
        return {"category": str(data.get("category", "")), "subcategory": str(data.get("subcategory", ""))}

    def progress_of(path: str) -> Progress | None:
        """CLN-14: what is done of this source, if it is the one worked on."""
        progress = state.import_progress
        return progress if progress and path and progress.source == Path(path).expanduser() else None

    def answers_of(form) -> dict[str, str]:
        """CLN-14: the answers of the rows, by relative path."""
        return {name.removeprefix("answer:"): str(value) for name, value in form.multi_items()
                if name.startswith("answer:")}

    def list_context(path: str, values: dict, listing) -> dict:
        category = " / ".join(p for p in (values.get("category"), values.get("subcategory")) if p and p.strip())
        return {"path": path, "category": category, "listing": listing,
                "category_paths": path_choices(state.library())}  # SPEC-048 DEP-06

    def bulk_page(request: Request, path: str, values: dict, status_code: int = 200, error: str | None = None,
                  listing=None):
        if path and not error and listing is None:
            try:
                source = Path(path).expanduser()
                listing = preview_bulk(state.library().root, source, **values, progress=progress_of(path))
                if progress_of(path) and not listing.rows:  # all done: from the start
                    state.import_progress = None
                    listing = preview_bulk(state.library().root, source, **values)
            except ValueError as exc:  # includes ImportRejected
                error, status_code = str(exc), 400
            except OSError as exc:
                error, status_code = f"The folder could not be read: {exc.strerror or exc}", 400
            if listing and not listing.rows and not listing.skipped:  # ADD-46 c
                listing, status_code = None, 400
                error = (f"The folder {path} contains no model file ({model_types_text()}), neither directly in it "
                         "nor in a folder below it.")
        return web.render(request, "import_folder.html", status_code=status_code, error=error, last=state.bulk_job,
                          entry=None, group="", file_type=file_type,
                          **list_context(path, values, listing))

    def start_import(library: Library, items: list, skipped: list, not_selected: int, progress: Progress):
        """ADD-28, GRP-31: one import at a time, in the background."""
        state.import_progress = progress
        spelling = {k.casefold(): k for k, _ in library.keyword_counts()}
        job = BulkJob(library.root, items, label=spelling.get(LABEL.casefold(), LABEL),  # ADD-27, KEY-04a
                      on_imported=state.add, skipped=skipped, not_selected=not_selected, progress=progress, spelling=spelling)
        state.bulk_job = job
        threading.Thread(target=job.run, name="3dbutler-bulk-import", daemon=True).start()
        return RedirectResponse("/models/bulk-import/progress", status_code=303)

    @app.get("/models/bulk-import")
    def bulk_get(request: Request):
        """ADD-48: there is one "Add folder" page; this address only forwards to it."""
        if web.state.import_running():
            return RedirectResponse("/models/bulk-import/progress", status_code=303)
        query = urlencode([(k, v) for k, v in request.query_params.multi_items()])
        return RedirectResponse("/models/import-folder" + (f"?{query}" if query else ""), status_code=303)

    @app.post("/models/bulk-import")
    async def bulk_post(request: Request):
        library, response = web.library_or_page(request)
        if response:
            return response
        if web.state.import_running():
            return RedirectResponse("/models/bulk-import/progress", status_code=303)
        form = await request.form()
        path = typed_folder(str(form.get("path", "")))
        values = list_values(form, path)
        selected = {str(v) for v in form.getlist("selected")}
        source = Path(path).expanduser()
        progress = progress_of(path) or Progress(source)
        try:  # computed again: only folders the user saw and selected are imported (ADD-22)
            listing = await run_in_threadpool(preview_bulk, library.root, source, **values, answers=answers_of(form),
                                              selected=selected, progress=progress)
        except ValueError as exc:
            return bulk_page(request, path, values, 400, str(exc))
        except OSError as exc:
            return bulk_page(request, path, values, 400, f"The folder could not be read: {exc.strerror or exc}")
        if form.get("update"):  # "Update list": with the user's ticks and answers
            return bulk_page(request, path, values, listing=listing)
        chosen = [r for r in listing.rows if r.selected and r.imports]
        unwanted = {r.relative for r in listing.rows if r.selected and r.answer == IGNORE}
        if not chosen and not unwanted:
            return bulk_page(request, path, values, 400, "Please select at least one folder and say what it is.",
                             listing=listing)
        # CLN-14: what the list shows next time
        progress.done |= unwanted
        progress.unticked = {r.relative for r in listing.rows if not r.selected}
        progress.values = {} if listing.as_group else values
        if not chosen:
            state.import_progress = progress
            if len(unwanted) == len(listing.rows):
                state.import_progress = None
                state.fix_messages = [("notice", f"Nothing is left to import from {source.name}.")]
                return RedirectResponse("/", status_code=303)
            return bulk_page(request, path, progress.values)
        items = chosen
        if listing.as_group:  # GRP-28: the selected folders become the members
            members = {r.source for r in chosen}
            listing.as_group.members = [m for m in listing.as_group.members if m.source in members]
            items = [listing.as_group]
        return start_import(library, items, listing.skipped, len(progress.unticked), progress)

    @app.get("/models/bulk-import/progress")
    def bulk_progress(request: Request):
        """ADD-28; the status part is fetched again every second while the import runs (htmx). When it is finished,
        the page also lists the folders that are left (SPEC-050 CLN-14)."""
        job = state.bulk_job
        if job is None:
            return RedirectResponse("/models/bulk-import", status_code=303)
        finished = job.finished  # read once: it may change while the page is built
        if not finished:
            template = "_bulk_status.html" if request.headers.get("hx-request") else "bulk_progress.html"
            return web.render(request, template, job=job, finished=False, listing=None)
        if request.headers.get("hx-request"):  # the whole page, so that the scripts of the list run
            return Response(headers={"HX-Refresh": "true"})
        listing, progress = None, state.import_progress
        if progress and progress is job.progress:
            try:
                listing = preview_bulk(state.library().root, progress.source, **progress.values, progress=progress)
            except (ValueError, OSError, LibraryNotFound):  # e.g. a disk that was taken out; "Add folder" explains it
                listing = None
            if listing and not listing.rows:
                listing, state.import_progress = None, None
        context = list_context(str(progress.source), progress.values, listing) if listing else {"listing": None}
        return web.render(request, "bulk_progress.html", job=job, finished=True, **context)

    # --- groups (SPEC-014 GRP-13, GRP-14) ------------------------------------------------------

    def group_or_404(request: Request, group_id: str):
        library, response = web.library_or_page(request)
        if response:
            return None, response
        group = library.get_group(group_id)
        if group is None:
            return None, web.render(request, "not_found.html", status_code=404)
        return group, None

    def group_page(request: Request, group, status_code: int = 200, error: str | None = None,
                   preview: str | None = None):
        files = group.all_files
        gcode_pictures = with_stored_gcode_picture(group.directory, files)
        source, picture, chosen = thumbnail_file(group)
        shown = file_in_view(files, preview, source or picture, gcode_pictures)  # PRV-11, DET-03
        shows_picture = shown is not None and not can_be_thumbnail(shown.name)
        members = [(m, [FileEntry(f"{m.directory.name}/{f.name}", f.category, f.size, f.modified) for f in m.files])
                   for m in group.member_models]
        # SPEC-045 PNF-02: per member, and the group's own files like a member (Q-284)
        labels = shown_part_names(group.files, group.record.file_info)
        for m in group.member_models:
            labels |= {f"{m.directory.name}/{name}": part
                       for name, part in shown_part_names(m.files, m.record.file_info).items()}
        blocks = print_blocks(group.directory, [*group.files, *(f for _, found in members for f in found)])
        return web.render(request, "group.html", labels=labels, print_blocks=blocks,
                          tidy=tidy_names(group.directory, group.record), tidied_along=tidied_along(group.directory),  # GRP-16
                          status_code=status_code, group=group, members=members, error=error,
                          category_paths=path_choices(state.library()),  # DEP-16
                          group_removed=request.query_params.get("group_removed"),  # SPEC-035 MEM-01 (Q-135)
                          shown=None if shows_picture else shown, shown_picture=shown if shows_picture else None,
                          thumbnail_file=source or picture, thumbnail_chosen=chosen,  # PRV-14, PRV-15
                          gcode_pictures=gcode_pictures, picture_program=picture_program,
                          format_name=format_name, is_program_file=is_program_file, is_image=is_image,
                          is_previewable=is_previewable, preview_format=preview_format, too_large=too_large)

    @app.get("/groups/{group_id}")
    def group_details(request: Request, group_id: str):
        group, response = group_or_404(request, group_id)
        if response:
            return response
        return group_page(request, group, preview=request.query_params.get("preview"))

    @app.get("/groups/{group_id}/files/{name:path}")
    def group_file(request: Request, group_id: str, name: str):
        """An STL, 3MF or OBJ file or an image (SPEC-046) of the group or of a member, for the view and the
        thumbnail."""
        group, response = group_or_404(request, group_id)
        if response:
            return response
        if not can_be_thumbnail(name) or name not in {f.name for f in group.all_files}:
            return web.render(request, "not_found.html", status_code=404)
        return FileResponse(group.directory / name, media_type=file_media_type(name),
                            headers={"Cache-Control": "no-cache"})

    @app.get("/groups/{group_id}/picture/{name:path}")
    def group_picture(request: Request, group_id: str, name: str):
        """GCO-11, GRP-14: the picture stored in a G-code or CAD file of the group or of a member."""
        group, response = group_or_404(request, group_id)
        if response:
            return response
        data = None
        if name in {f.name for f in group.all_files}:
            data = stored_picture(group.directory / name)
        if data is None:
            return PlainTextResponse("No such picture.", status_code=404)
        return Response(data, media_type="image/png", headers={"Cache-Control": "no-cache"})

    @app.post("/groups/{group_id}/file-action")
    async def group_file_action(request: Request, group_id: str):
        """FIL-09, FIL-10 for groups: open a file of the group or a member; show the group folder."""
        group, response = group_or_404(request, group_id)
        if response:
            return response
        form = await request.form()
        action, name = str(form.get("action", "")), str(form.get("name", ""))
        if action == "reveal" and not name:
            target = group.directory
        elif action == "open" and name in {f.name for f in group.all_files}:
            if is_program_file(name):
                return group_page(request, group, 400, f"{name} is a program file and is not opened by 3D Butler.")
            target = group.directory / name
        else:
            return web.render(request, "not_found.html", status_code=404)
        try:
            await run_in_threadpool(opener.open if action == "open" else opener.reveal, target)
        except OSError as exc:
            what = "could not be opened" if action == "open" else "could not be opened in the file manager"
            return group_page(request, group, 500, f"{target.name} {what}: {exc.strerror or exc}")
        return RedirectResponse(f"/groups/{group_id}", status_code=303)

    # --- editing groups (SPEC-014 GRP-14, GRP-16 to GRP-18, GRP-26) -------------------------------

    @app.post("/groups/{group_id}/thumbnail-file")
    async def group_thumbnail_file(request: Request, group_id: str):
        """GRP-14, DET-09 for groups: an STL, 3MF or OBJ or an image (SPEC-046 IMG-02) of the group or of a member;
        empty for the automatic choice."""
        group, response = group_or_404(request, group_id)
        if response:
            return response
        form = await request.form()
        name = str(form.get("name", ""))
        shown = str(form.get("shown", "")) or name
        gcode_picture_file = name.lower().endswith(".gcode") and stored_picture(group.directory / name)  # GCO-11
        if name and not ((can_be_thumbnail(name) or gcode_picture_file) and name in {f.name for f in group.all_files}):
            return group_page(request, group, 400,
                              f"{name} is not an {preview_types_text()} file or an image of this group.")
        try:
            record = read_group_record(group.directory)
            record.preview_file = name or None
            record.updated_at = now_iso()
            write_group_record(group.directory, record)
        except OSError as exc:
            return group_page(request, group, 500, f"The thumbnail file could not be saved: {exc.strerror or exc}",
                              preview=shown)
        state.add(group.directory)
        target = f"/groups/{group_id}" + (f"?{urlencode({'preview': shown})}" if shown else "")
        return RedirectResponse(target, status_code=303)

    def after_adding(entry, uploads):
        """Back to "Edit files", which names the files that were left out (Q-409)."""
        names = left_out(f.filename for f in uploads)
        return RedirectResponse(f"{entry.url}/edit" + (f"?{urlencode({'left_out': names}, doseq=True)}" if names else ""),
                                status_code=303)

    @app.post("/groups/{group_id}/files")
    async def group_add_files(request: Request, group_id: str):
        """GRP-16: files of the group itself; never into a member."""
        group, response = group_or_404(request, group_id)
        if response:
            return response
        form = await request.form()
        selected = [f for f in form.getlist("files") if hasattr(f, "filename") and f.filename]
        if not selected:
            return group_edit_page(request, group, 400, "Please choose at least one file to add.")
        try:
            await run_in_threadpool(add_files, group.directory, [UploadedFile(f.filename, f.file) for f in selected])
        except OSError as exc:
            return group_edit_page(request, group, 500, f"The files could not be added: {exc.strerror or exc}")
        finally:
            for upload in selected:
                await upload.close()
        state.add(group.directory)
        return after_adding(group, selected)

    def group_edit_page(request: Request, group, status_code: int = 200, error: str | None = None, **typed):
        """GRP-16: the group's own files with part names (never single-part)."""
        files = sorted_files(group.files)
        return files_page(request, group, "group", files, status_code, error, **typed,
                          rule_zero=lambda parts: rule_zero_note(*missing_part_names(files, parts), group.title, "group"),
                          member_folders=bool(plan_member_folders(group.directory)))  # SPEC-043 OWN-01

    @app.get("/groups/{group_id}/edit")
    def group_edit(request: Request, group_id: str):
        group, response = group_or_404(request, group_id)
        if response:
            return response
        return group_edit_page(request, group)

    @app.post("/groups/{group_id}/edit")
    async def group_save(request: Request, group_id: str):
        group, response = group_or_404(request, group_id)
        if response:
            return response
        return await save_part_names(request, group, group_edit_page)

    @app.post("/groups/{group_id}/delete-file")
    async def group_delete_file(request: Request, group_id: str):
        """GRP-16: one of the group's own files; GRP-26: a group with nothing left goes."""
        group, response = group_or_404(request, group_id)
        if response:
            return response
        form = await request.form()
        try:
            await run_in_threadpool(delete_file, group.directory, str(form.get("name", "")))
        except DeleteFailed as exc:
            state.add(group.directory)
            group = state.library().get_group(group_id)
            return group_edit_page(request, group, 400, str(exc))
        if not group.members and remove_if_empty(state.library().root, group.directory):
            state.remove_group(group_id)
            return RedirectResponse("/?" + urlencode({"group_removed": group.record.title}), status_code=303)
        state.add(group.directory)
        return RedirectResponse(f"/groups/{group_id}/edit", status_code=303)

    @app.get("/groups/{group_id}/member-folders")
    def group_member_folders_preview(request: Request, group_id: str):
        """SPEC-043 OWN-06, SPEC-063 INE-17: the members to be created, and what stays with the group."""
        group, response = group_or_404(request, group_id)
        if response:
            return response
        plan = plan_member_folders(group.directory)
        if not plan:
            return group_edit_page(request, group, 400, "The group has no model files of its own.")
        return web.render(request, "member_folders.html", group=group, plan=plan,
                          staying=staying_files(group.directory, plan))

    @app.post("/groups/{group_id}/member-folders")
    async def group_member_folders(request: Request, group_id: str):
        """SPEC-043: the group's own model files into new member folders; after the preview (OWN-06)."""
        group, response = group_or_404(request, group_id)
        if response:
            return response
        if not plan_member_folders(group.directory):
            return group_edit_page(request, group, 400,
                                   "The group has no model files of its own.")
        try:
            await run_in_threadpool(create_member_folders, group.directory)
        except FixError as exc:  # OWN-07: the page shows the state on disk
            state.add(group.directory)
            group = state.library().get_group(group_id)
            return group_edit_page(request, group, 500, str(exc))
        state.add(group.directory)
        return RedirectResponse(f"/groups/{group_id}", status_code=303)

    @app.get("/groups/{group_id}/tidy")
    def group_tidy_get(request: Request, group_id: str):
        group, response = group_or_404(request, group_id)
        if response:
            return response
        return tidy_page(request, group, plan_tidy(group.directory, read_group_record(group.directory)))

    @app.post("/groups/{group_id}/tidy")
    async def group_tidy_post(request: Request, group_id: str):
        group, response = group_or_404(request, group_id)
        if response:
            return response
        form = await request.form()
        record = read_group_record(group.directory)
        plan = plan_tidy(group.directory, record)
        if plan.conflicts:
            return tidy_page(request, group, plan, 400)
        if str(form.get("signature", "")) != plan.signature:
            return tidy_page(request, group, plan, 409, "The files have changed since the names were shown. "
                                                         "Please check the new names.")
        try:
            directory = await run_in_threadpool(apply_rename, plan, record)
        except RenameFailed as exc:
            return tidy_page(request, group, plan, 500, str(exc))
        state.add(directory)
        return RedirectResponse(f"/groups/{group_id}", status_code=303)

    @app.post("/groups/{group_id}/tidy-file")
    async def group_tidy_file(request: Request, group_id: str):
        group, response = group_or_404(request, group_id)
        if response:
            return response
        return await tidy_one_file(request, group, lambda *args: group_page(request, group, *args))

    def group_delete_page(request: Request, group, status_code: int = 200, error: str | None = None):
        members = [m.directory for m in group.member_models]
        hidden, others = not_shown(group.directory, len(group.all_files), members)  # TRS-02
        return web.render(request, "delete_group.html", status_code=status_code, group=group, error=error,
                          not_shown=hidden, others=others)

    @app.get("/groups/{group_id}/delete")
    def group_delete_get(request: Request, group_id: str):
        group, response = group_or_404(request, group_id)
        if response:
            return response
        return group_delete_page(request, group)

    @app.post("/groups/{group_id}/delete")
    async def group_delete_post(request: Request, group_id: str):
        """GRP-18: the group folder with all members, after confirmation."""
        group, response = group_or_404(request, group_id)
        if response:
            return response
        form = await request.form()
        if str(form.get("confirm", "")) != "yes":
            return group_delete_page(request, group, 400, "Please confirm the deletion.")
        try:
            await run_in_threadpool(delete_group, state.library().root, group.directory)
        except DeleteFailed as exc:  # TRS-04
            state.rescan()
            return group_delete_page(request, group, 500, str(exc))
        state.remove_group(group_id)
        try:  # PRV-13
            thumbnails.prune(web.thumbnail_ids())
        except (LibraryNotFound, SettingsError, OSError):
            pass
        return RedirectResponse("/?" + urlencode({"deleted": group.record.title}), status_code=303)

    # --- details (minimal, step 1) -------------------------------------------------------

    @app.get("/models/{model_id}")
    def model_details(request: Request, model_id: str):
        library, response = web.library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None:
            return web.render(request, "not_found.html", status_code=404)
        return details_page(request, library, model, group=request.query_params.get("group", "type"),
                            preview=request.query_params.get("preview"))

    def details_page(request: Request, library: Library, model, status_code: int = 200, error: str | None = None,
                     group: str = "type", preview: str | None = None):
        single = is_single_part(model.files)  # PRT-11, SPEC-027 D-6: no part names shown
        names = {} if single else part_names(model.record.file_info)
        has_parts = any(names.get(f.name) for f in model.files)
        labels = shown_part_names(model.files, model.record.file_info)  # SPEC-045 PNF-01
        if has_parts and group == "part":  # PRT-03, SPEC-027 D-2
            sections = [("part", heading, files) for heading, files in group_by_part(model.files, names)]
        else:
            group = "type"
            sections = [(css, heading, sorted_files(f for f in model.files if in_section(f, category)))
                        for category, css, heading in FILE_SECTIONS]
        gcode_pictures = with_stored_gcode_picture(model.directory, model.files)
        source, picture, chosen = thumbnail_file(model)
        shown = file_in_view(model.files, preview, source or picture, gcode_pictures)  # PRV-11, DET-03
        shows_picture = shown is not None and not can_be_thumbnail(shown.name)
        return web.render(request, "model.html", status_code=status_code, model=model, page_guide_due=web.guide_due("page_guide_seen"),
                          group_removed=request.query_params.get("group_removed"),  # SPEC-035 AC-4
                          asked_for=preview if any(f.name == preview for f in model.files) else None,  # DET-18
                          member_of=library.get_group(model.group) if model.group else None,  # SPEC-014 GRP-15
                          category_paths=path_choices(library),  # DEP-16
                          suggestions=[name for name, _ in library.keyword_counts()],  # SPEC-051 KWO-08
                          sections=[s for s in sections if s[2]], part_names=names, group=group,
                          has_parts=has_parts, labels=labels, part_column=has_parts and not labels,  # PNF-04
                          short_names=short_names(model.files, names) if has_parts and not labels else {},  # SUB-02
                          is_web_url=is_web_url, format_name=format_name, is_program_file=is_program_file,
                          error=error,
                          shown=None if shows_picture else shown, shown_picture=shown if shows_picture else None,
                          thumbnail_file=source or picture, thumbnail_chosen=chosen,  # PRV-14, PRV-15
                          gcode_pictures=gcode_pictures,
                          picture_url=partial(picture_url, web), picture_program=picture_program,
                          is_image=is_image, is_previewable=is_previewable, preview_format=preview_format, too_large=too_large,
                          tidy=tidy_names(model.directory, model.record), tidied_along=tidied_along(model.directory),  # TDY-04, TDY-05
                          splittable=not model.group and can_split(f.name for f in direct_files(model.files)),  # SPEC-060
                          print_blocks=print_blocks(model.directory, sorted_files(model.files)))  # SPEC-025 GCO-02, GCO-07

    # --- preview and thumbnails (SPEC-009 PRV-01 to PRV-05, PRV-11; D-1, D-2, D-8) -------------

    def print_blocks(directory: Path, files) -> dict:
        """GCO-02, GCO-07: file name -> (anchor, details) for each G-code file with details, in the given order."""
        found = ((f.name, print_details(directory / f.name)) for f in files)
        return {name: (f"print-details-{i}", details)
                for i, (name, details) in enumerate(((n, d) for n, d in found if d), start=1)}

    @app.get("/models/{model_id}/files/{name:path}")
    def model_file(request: Request, model_id: str, name: str):
        """The content of an STL, 3MF or OBJ file or an image (SPEC-046) of the model, for the view and the
        thumbnail."""
        library, response = web.library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None or not can_be_thumbnail(name) or name not in {f.name for f in model.files}:
            return web.render(request, "not_found.html", status_code=404)
        return FileResponse(model.directory / name, media_type=file_media_type(name),
                            headers={"Cache-Control": "no-cache"})

    @app.post("/models/{model_id}/thumbnail-file")
    async def choose_thumbnail_file(request: Request, model_id: str):
        """DET-09, D-7: saved at once; only this field is written, read fresh from the sidecar."""
        library, response = web.library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None:
            return web.render(request, "not_found.html", status_code=404)
        form = await request.form()
        name = str(form.get("name", ""))
        shown = str(form.get("shown", "")) or name
        group = str(form.get("group", "type"))  # DET-18
        gcode_picture_file = name.lower().endswith(".gcode") and stored_picture(model.directory / name)  # GCO-10
        if name and not ((can_be_thumbnail(name) or gcode_picture_file) and name in {f.name for f in model.files}):
            return details_page(request, library, model, 400,
                                f"{name} is not an {preview_types_text()} file or an image of this model.", group)
        try:
            record = read_sidecar(model.directory)
            record.preview_file = name or None
            record.updated_at = now_iso()
            write_sidecar(model.directory, record)
        except OSError as exc:
            return details_page(request, library, model, 500,
                                f"The thumbnail file could not be saved: {exc.strerror or exc}", group, shown)
        state.add(model.directory)
        query = {"preview": shown} | ({"group": group} if group == "part" else {})
        return RedirectResponse(f"/models/{model_id}?{urlencode(query)}", status_code=303)

    @app.get("/models/{model_id}/picture/{name:path}")
    def stored_picture_image(request: Request, model_id: str, name: str):
        """SPEC-012 FCP-02, FCP-03, SPEC-023 FUS-04: the picture stored in a CAD file of the model, read on
        demand."""
        library, response = web.library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None or name not in {f.name for f in model.files}:
            return PlainTextResponse("No such picture.", status_code=404)
        data = stored_picture(model.directory / name)
        if data is None:
            return PlainTextResponse("No such picture.", status_code=404)
        return Response(data, media_type="image/png", headers={"Cache-Control": "max-age=31536000, immutable"})

    @app.get("/thumbnails/{model_id}/{key}.png")
    def thumbnail_image(model_id: str, key: str):
        path = thumbnails.get(model_id, key)
        if path is None:
            return PlainTextResponse("No such thumbnail.", status_code=404)
        return FileResponse(path, media_type="image/png",
                            headers={"Cache-Control": "max-age=31536000, immutable"})  # the key is in the address

    @app.post("/thumbnails/{model_id}/{key}")
    async def thumbnail_upload(request: Request, model_id: str, key: str):
        library, response = web.library_or_page(request)
        if response:
            return response
        model = library.get(model_id) or library.get_group(model_id)  # SPEC-014 GRP-14
        if model is None:
            return PlainTextResponse("Unknown model.", status_code=404)
        source, _, _ = thumbnail_file(model)
        if source is None or thumbnails.key(model_id, source) != key:  # AC-5: made from an older file
            return PlainTextResponse("The thumbnail source has changed.", status_code=409)
        try:
            await run_in_threadpool(thumbnails.store, model_id, key, await request.body())
        except InvalidThumbnail as exc:
            return PlainTextResponse(str(exc), status_code=400)
        return JSONResponse({"url": f"/thumbnails/{model_id}/{key}.png"})

    # --- files (SPEC-003 FIL-05, FIL-05a, FIL-09 to FIL-11; SPEC-018 OTH-02, OTH-03) ---------

    @app.post("/models/{model_id}/file-action")
    async def file_action(request: Request, model_id: str):
        library, response = web.library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None:
            return web.render(request, "not_found.html", status_code=404)
        form = await request.form()
        action, name = str(form.get("action", "")), str(form.get("name", ""))
        if action not in ("open", "reveal"):
            return details_page(request, library, model, 400, f"Unknown action {action!r}.")
        if action == "reveal" and name:  # FIL-09: the model directory only, no per-file show
            return details_page(request, library, model, 400, "Only the model folder can be shown in the file manager.")
        if name:
            names = {f.name for f in model.files}  # FIL-11: only files of the model
            if name not in names:
                return web.render(request, "not_found.html", status_code=404)
            target = model.directory / name
        elif action == "reveal":
            target = model.directory
        else:
            return web.render(request, "not_found.html", status_code=404)
        if action == "open" and is_program_file(name):
            return details_page(request, library, model, 400, f"{name} is a program file and is not opened by 3D Butler.")
        try:
            await run_in_threadpool(opener.open if action == "open" else opener.reveal, target)
        except OSError as exc:
            what = "could not be opened" if action == "open" else "could not be opened in the file manager"
            return details_page(request, library, model, 500, f"{target.name} {what}: {exc.strerror or exc}")
        return RedirectResponse(f"/models/{model_id}", status_code=303)

    @app.post("/models/{model_id}/files")
    async def model_add_files(request: Request, model_id: str):
        library, response = web.library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None:
            return web.render(request, "not_found.html", status_code=404)
        form = await request.form()
        selected = [f for f in form.getlist("files") if hasattr(f, "filename") and f.filename]
        if not selected:
            return edit_page(request, model, 400, "Please choose at least one file to add.")
        try:
            await run_in_threadpool(add_files, model.directory, [UploadedFile(f.filename, f.file) for f in selected])
        except OSError as exc:
            return edit_page(request, model, 500, f"The files could not be added: {exc.strerror or exc}")
        finally:
            for upload in selected:
                await upload.close()
        state.add(model.directory)
        return after_adding(model, selected)

    # --- the page "Edit files" (SPEC-063 INE-09; SPEC-027 D-1, D-5, D-6; SPEC-002 MOD-09) ----------

    def left_out_names(request: Request) -> dict:
        """FIL-05a: the names of the files that were not added, those of 3D Butler itself apart."""
        names = request.query_params.getlist("left_out")
        return {"left_out": [n for n in names if not is_record_name(n)],
                "left_out_records": [n for n in names if is_record_name(n)]}

    def files_page(request: Request, entry, noun: str, files, status_code: int, error: str | None, *, rule_zero,
                   changes: PartChanges | None = None, stamp: str | None = None, part_problems: dict | None = None,
                   conflict: bool = False, single: bool = False, **extra):
        """Part names and files of a model or group; changes and stamp: what the user sent, shown again."""
        record = entry.record
        parts = part_names(record.file_info)
        if changes:
            parts |= changes.names
        return web.render(request, "edit_files.html", **left_out_names(request),
                          status_code=status_code, entry=entry, noun=noun, files=files,
                          values={"parts": parts},
                          typed=changes is not None, fingerprint=stamp or read_field(entry.directory, "title")[1], error=error, conflict=conflict,
                          part_files=[] if single else files, single=single,
                          rule_zero=rule_zero(parts), part_problems=part_problems or {},
                          tidy=tidy_offered(files, record, plan_tidy(entry.directory, record)), **extra)  # TDY-01

    async def save_part_names(request: Request, entry, page):
        """page shows the entry's page again with what was typed (DET-05)."""
        form = await request.form()
        stamp = str(form.get("fingerprint", ""))
        changes = PartChanges(  # SPEC-027 D-1
            [f.name for f in entry.files],
            dict(zip((str(v) for v in form.getlist("part_file")), (str(v) for v in form.getlist("part_name")),
                     strict=False)))
        try:
            change_part_names(entry.directory, stamp, changes)
        except InvalidPartNames as exc:  # PRT-09, SPEC-027 D-3
            return page(request, entry, 400, str(exc), changes=changes, stamp=stamp, part_problems=exc.problems)
        except ConcurrentChange:  # MOD-09
            return page(request, entry, 409, f"This {noun(entry.record)} was changed elsewhere since you opened this "
                                             "page (another tab or an edit by hand). Nothing was saved.",
                        changes=changes, stamp=stamp, conflict=True)
        state.add(entry.directory)
        return RedirectResponse(entry.url, status_code=303)

    def edit_page(request: Request, model, status_code: int = 200, error: str | None = None, **typed):
        files = sorted_files(model.files)
        single = is_single_part(files)  # PRT-11, SPEC-027 D-6
        return files_page(request, model, "model", files, status_code, error, **typed, single=single,
                          rule_zero=lambda parts: rename_note(files, parts, model.title),
                          sub_folders=any(in_sub_folder(f.name) for f in files))  # SPEC-059 SUB-06

    @app.get("/models/{model_id}/edit")
    def edit_model(request: Request, model_id: str):
        library, response = web.library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None:
            return web.render(request, "not_found.html", status_code=404)
        return edit_page(request, model)

    @app.post("/models/{model_id}/edit")
    async def save_model(request: Request, model_id: str):
        library, response = web.library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None:
            return web.render(request, "not_found.html", status_code=404)
        if is_single_part(model.files):  # PRT-11, SPEC-027 D-6: part names stay as stored
            return RedirectResponse(model.url, status_code=303)
        return await save_part_names(request, model, edit_page)

    # --- one field at a time (SPEC-063 INE-01, INE-06, INE-07) ------------------------------------

    CHANGED_ELSEWHERE = ("Changed elsewhere meanwhile (another tab or an edit by hand). Nothing was saved. Copy your "
                         "text, then cancel and open the field again.")

    def field_entry(library: Library, kind: str, entry_id: str, field: str):
        """The model or group whose field may be edited in place, or None."""
        if kind == "models" and field in MODEL_FIELDS:
            return library.get(entry_id)
        return library.get_group(entry_id) if kind == "groups" and field in GROUP_FIELDS else None

    def title_plan(entry, title: str, stamp: str):
        """INE-08: the record and the plan of its new title. Raises ValueError when no name is left (MOD-02) and
        ConcurrentChange (MOD-09)."""
        title = one_line(title)  # DET-05
        if read_field(entry.directory, "title")[1] != stamp:
            raise ConcurrentChange(entry.directory)
        record = read_record(entry.directory)
        if not title:
            raise ValueError(f"A {noun(record)} needs a title.")
        return record, plan_rename(entry.directory, record, title)

    async def title_change(entry, title: str, stamp: str):
        """Saved at once if no folder or file changes its name; otherwise the address of the preview (LIB-14a)."""
        try:
            record, plan = title_plan(entry, title, stamp)
        except ConcurrentChange:
            return JSONResponse({"error": CHANGED_ELSEWHERE}, status_code=409)
        except ValueError as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)
        except (OSError, SidecarError) as exc:
            return not_saved(entry.directory, exc)
        if one_line(title) == record.title:
            return JSONResponse({"saved": True})
        if plan.changes or plan.conflicts:
            query = urlencode({"title": one_line(title), "fingerprint": stamp})
            return JSONResponse({"preview": f"{entry.url}/rename?{query}"})
        try:
            state.add(await run_in_threadpool(apply_rename, plan, record))
        except RenameFailed as exc:
            return JSONResponse({"error": str(exc)}, status_code=500)
        return JSONResponse({"saved": True})

    def rename_page(request: Request, entry, title: str, stamp: str, status_code: int = 200, error: str | None = None):
        try:
            _, plan = title_plan(entry, title, stamp)
        except (ConcurrentChange, ValueError, OSError, SidecarError) as exc:
            plan, error, status_code = None, str(exc), 400
            if isinstance(exc, ConcurrentChange):
                error, status_code = CHANGED_ELSEWHERE, 409
            elif isinstance(exc, (OSError, SidecarError)):
                error, status_code = reason(entry.directory, exc), 500
            if request.method == "GET":
                status_code = 200  # shown in the dialog (page-dialog.js)
        return web.render(request, "rename.html", status_code=status_code, entry=entry, plan=plan, title=title,
                          fingerprint=stamp, error=error)

    @app.get("/{kind}/{entry_id}/rename")
    def rename_preview(request: Request, kind: str, entry_id: str, title: str = "", fingerprint: str = ""):
        library, response = web.library_or_page(request)
        if response:
            return response
        entry = field_entry(library, kind, entry_id, "title")
        if entry is None:
            return web.render(request, "not_found.html", status_code=404)
        return rename_page(request, entry, title, fingerprint)

    @app.post("/{kind}/{entry_id}/rename")
    async def rename_entry(request: Request, kind: str, entry_id: str):
        """INE-08: carries out exactly what the preview showed (SPEC-001 D-1)."""
        library, response = web.library_or_page(request)
        if response:
            return response
        entry = field_entry(library, kind, entry_id, "title")
        if entry is None:
            return web.render(request, "not_found.html", status_code=404)
        form = await request.form()
        title, stamp = str(form.get("title", "")), str(form.get("fingerprint", ""))
        try:
            record, plan = title_plan(entry, title, stamp)
        except (ConcurrentChange, ValueError, OSError, SidecarError):
            return rename_page(request, entry, title, stamp)
        if plan.conflicts or str(form.get("signature", "")) != plan.signature:
            return rename_page(request, entry, title, stamp)
        try:
            state.add(await run_in_threadpool(apply_rename, plan, record))
        except RenameFailed as exc:  # LIB-16, SPEC-001 D-5
            return rename_page(request, entry, title, stamp, 500, str(exc))
        return RedirectResponse(entry.url, status_code=303)

    @app.get("/{kind}/{entry_id}/fields/{field}")
    def field_value(request: Request, kind: str, entry_id: str, field: str):
        library, response = web.library_or_page(request)
        if response:
            return JSONResponse({"error": "The library is not available."}, status_code=503)
        entry = field_entry(library, kind, entry_id, field)
        if entry is None:
            return JSONResponse({"error": "No longer exists."}, status_code=404)
        try:
            value, stamp = read_field(entry.directory, field)
        except (OSError, SidecarError) as exc:
            return JSONResponse({"error": f"The details could not be read: {reason(entry.directory, exc)}"}, status_code=500)
        return JSONResponse({"value": value, "fingerprint": stamp})

    @app.post("/{kind}/{entry_id}/fields/{field}")
    async def field_change(request: Request, kind: str, entry_id: str, field: str):
        library, response = web.library_or_page(request)
        if response:
            return JSONResponse({"error": "The library is not available."}, status_code=503)
        entry = field_entry(library, kind, entry_id, field)
        if entry is None:
            return JSONResponse({"error": "No longer exists."}, status_code=404)
        form = await request.form()
        if field == "title":  # INE-08
            return await title_change(entry, str(form.get("value", "")), str(form.get("fingerprint", "")))
        try:
            change_field(entry.directory, str(form.get("fingerprint", "")), field, str(form.get("value", "")))
        except InvalidSourceLinks as exc:  # DET-05b
            return JSONResponse({"error": str(exc)}, status_code=400)
        except ConcurrentChange:  # MOD-09
            return JSONResponse({"error": CHANGED_ELSEWHERE}, status_code=409)
        except (OSError, SidecarError) as exc:
            return not_saved(entry.directory, exc)
        state.add(entry.directory)
        return JSONResponse({"saved": True})

    # --- tidying file names (SPEC-034 TDY-01 to TDY-06, D-2, D-3) --------------------------------

    def tidy_page(request: Request, entry, plan, status_code: int = 200, error: str | None = None):
        """SPEC-034 D-3; for a model or a group (GRP-16)."""
        return web.render(request, "tidy.html", status_code=status_code, model=entry, plan=plan, error=error,
                          base=entry.url)

    async def tidy_one_file(request: Request, entry, page):
        """TDY-04, TDY-05: "Tidy name" in the row of a file of a model or of a group itself (GRP-16); page shows the
        entry's page with a status and an error."""
        form = await request.form()
        name, new_name = str(form.get("name", "")), str(form.get("new_name", ""))
        record = read_record(entry.directory)
        plan = plan_tidy_file(entry.directory, record, name)
        if plan is None:
            return web.render(request, "not_found.html", status_code=404)
        if plan.files[0].new != new_name:  # TDY-05: only the name the user confirmed
            return page(409, f"The tidy name of {name} has changed to “{plan.files[0].new}”. Please try again.")
        if plan.conflicts:
            return page(400, " ".join(plan.conflicts))
        try:
            await run_in_threadpool(apply_rename, plan, record)
        except RenameFailed as exc:
            return page(500, str(exc).replace(f"The {plan.noun} could not be renamed", f"{name} could not be renamed"))
        state.add(entry.directory)
        return RedirectResponse(entry.url, status_code=303)

    @app.get("/models/{model_id}/tidy")
    def tidy_get(request: Request, model_id: str):
        library, response = web.library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None:
            return web.render(request, "not_found.html", status_code=404)
        return tidy_page(request, model, plan_tidy(model.directory, read_sidecar(model.directory)))

    @app.post("/models/{model_id}/tidy")
    async def tidy_post(request: Request, model_id: str):
        library, response = web.library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None:
            return web.render(request, "not_found.html", status_code=404)
        form = await request.form()
        record = read_sidecar(model.directory)
        plan = plan_tidy(model.directory, record)
        if plan.conflicts:
            return tidy_page(request, model, plan, 400)
        if str(form.get("signature", "")) != plan.signature:  # TDY-03: only what the user saw
            return tidy_page(request, model, plan, 409, "The files have changed since the names were shown. "
                                                         "Please check the new names.")
        try:
            directory = await run_in_threadpool(apply_rename, plan, record)
        except RenameFailed as exc:  # LIB-16
            return tidy_page(request, model, plan, 500, str(exc))
        state.add(directory)
        return RedirectResponse(f"/models/{model_id}", status_code=303)

    @app.post("/models/{model_id}/tidy-file")
    async def tidy_file(request: Request, model_id: str):
        library, response = web.library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None:
            return web.render(request, "not_found.html", status_code=404)
        return await tidy_one_file(request, model, lambda *args: details_page(request, library, model, *args))

    # --- deleting files and models (SPEC-029 TRS-01 to TRS-04, D-1, D-2) -------------------------

    @app.post("/models/{model_id}/delete-file")
    async def delete_file_post(request: Request, model_id: str):
        library, response = web.library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None:
            return web.render(request, "not_found.html", status_code=404)
        form = await request.form()
        name = str(form.get("name", ""))
        try:
            await run_in_threadpool(delete_file, model.directory, name)
        except DeleteFailed as exc:
            state.add(model.directory)  # the sidecar may be unchanged, the file list not
            model = library.get(model_id)
            return edit_page(request, model, 400, str(exc))
        state.add(model.directory)
        group = library.get_group(model.group) if model.group else None
        if group:
            forget_member(group.directory, model.directory.name, name)  # MEM-07 (Q-415)
            state.add(group.directory)
        return RedirectResponse(f"/models/{model_id}/edit", status_code=303)

    def delete_page(request: Request, model, status_code: int = 200, error: str | None = None):
        hidden, others = not_shown(model.directory, len(model.files))  # TRS-02
        return web.render(request, "delete_model.html", status_code=status_code, model=model, error=error,
                          not_shown=hidden, others=others)

    @app.get("/models/{model_id}/delete")
    def delete_get(request: Request, model_id: str):
        library, response = web.library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None:
            return web.render(request, "not_found.html", status_code=404)
        return delete_page(request, model)

    @app.post("/models/{model_id}/delete")
    async def delete_post(request: Request, model_id: str):
        library, response = web.library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None:
            return web.render(request, "not_found.html", status_code=404)
        form = await request.form()
        choice = str(form.get("choice", ""))
        if choice not in ("all", "forget"):
            return delete_page(request, model, 400, "Please choose what to delete.")
        try:
            if choice == "forget":  # SPEC-061 DLG-13
                await run_in_threadpool(forget_model, model.directory)
            else:
                await run_in_threadpool(delete_model, library.root, model.directory)
        except DeleteFailed as exc:  # TRS-04
            state.rescan()
            return delete_page(request, model, 500, str(exc))
        group = library.get_group(model.group) if model.group else None
        if group:
            forget_member(group.directory, model.directory.name)  # MEM-07 (Q-413)
        if choice == "all":
            state.remove(model_id)
            if group:
                state.add(group.directory)
        else:
            state.rescan()  # the settings list it now
            library = state.library()
        key = "deleted" if choice == "all" else "forgotten"
        params = {key: model.record.title}
        group = library.get_group(model.group) if model.group else None
        if group and not group.members:  # SPEC-014 GRP-26: the last member is gone
            if remove_if_empty(library.root, group.directory):
                state.remove_group(group.record.id)
                params["group_removed"] = group.record.title
            else:
                state.rescan()  # reported as "Group without members"
        try:  # TRS-02b, PRV-13
            thumbnails.prune(web.thumbnail_ids())
        except (LibraryNotFound, SettingsError, OSError):
            pass
        return RedirectResponse("/?" + urlencode(params), status_code=303)

    # --- splitting a model into several (SPEC-060) -----------------------------------------------

    def parent_name(folder: Path) -> str:
        """SPL-12: where the models of a dissolved folder go."""
        return "the library folder" if folder.parent == state.library().root else f"“{folder.parent.name}”"

    def wanted_result(value, folder: Path, *others: str) -> str:
        """The choice in the address, if it is possible for the folder."""
        return value if value in others or (value == DISSOLVE and not cannot_dissolve(folder)) else SEPARATE

    def split_page(request: Request, model, split: Split, by: str, seen: str, status_code: int = 200,
                   error: str | None = None):
        page = f"/models/{model.record.id}"
        return web.render(request, "split.html", status_code=status_code, title=model.record.title,
                          directory=model.directory, action=f"{page}/split", base="?", back=page, split=split, by=by, stamp=seen,
                          is_model_file=is_model_file, error=error, has_details=True, parent=parent_name(model.directory),
                          cannot_dissolve=cannot_dissolve(model.directory),
                          sub_folders=any(in_sub_folder(f.name) for f in model.files))

    def splittable_or_page(request: Request, model_id: str):
        """SPL-01: the model, or the page that says why it cannot be split."""
        library, response = web.library_or_page(request)
        if response:
            return None, response
        model = library.get(model_id)
        if model is None or not model.directory.is_dir():
            return None, web.render(request, "not_found.html", status_code=404)
        if model.group:
            return None, details_page(request, library, model, 400, "A member of a group cannot be split.")
        if not can_split(f.name for f in direct_files(model.files)):
            return None, details_page(request, library, model, 400, "The names of the model's files are too much "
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

    def dissolved(folder: Path, split: Split, outcome) -> list[tuple[str, str]]:
        """SPL-12."""
        if split.result != DISSOLVE or outcome.left:
            return []
        return [("notice", f"{folder.name} was dissolved. Its models are in {parent_name(folder)} now.")]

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

    @app.get("/models/{model_id}/split")
    def split_get(request: Request, model_id: str):
        model, response = splittable_or_page(request, model_id)
        if response:
            return response
        by = "word" if request.query_params.get("by") == "word" else "name"
        result = wanted_result(request.query_params.get("result"), model.directory, AS_GROUP)
        return split_page(request, model, propose_split(model.directory, by, result), by,
                          split_stamp(model.directory))

    @app.post("/models/{model_id}/split")
    async def split_post(request: Request, model_id: str):
        """SPL-06: does exactly what the page shows."""
        model, response = splittable_or_page(request, model_id)
        if response:
            return response
        form = await request.form()
        split, by = split_from(form)
        seen = str(form.get("stamp", ""))
        try:
            outcome = await run_in_threadpool(split_model, model.directory, split, seen)
        except FilesChanged as exc:
            state.rescan()
            fresh = propose_split(model.directory, by, wanted_result(split.result, model.directory, AS_GROUP))
            return split_page(request, model, fresh, by, split_stamp(model.directory), 409,
                              f"{exc} Please check the new proposal.")
        except SplitRefused as exc:
            return split_page(request, model, split, by, seen, 400, str(exc))
        state.rescan()
        thumbnails.prune(web.thumbnail_ids())  # PRV-13
        if split.result == AS_GROUP:
            return RedirectResponse(f"/groups/{read_group_record(outcome.directory).id}", status_code=303)
        state.fix_messages = [*dissolved(model.directory, split, outcome), *split_messages(split, outcome)]
        level = outcome.directory.relative_to(state.library().root).parts
        return RedirectResponse(path_query(level) if level else "/", status_code=303)

    # --- "What is this folder?" (SPEC-050) ----------------------------------------------------------

    def questions_of(library) -> dict[str, Question]:
        """The unclear folders by their path in the library, in the order in which they are asked about."""
        return {inner_path(q.path, library.root): q for q in library.questions}

    def order(key: str) -> list[str]:
        return key.casefold().split("/")

    def sort_page(request: Request, library, key: str | None, status_code: int = 200, error: str | None = None,
                  chosen: str | None = None):
        """CLN-02: the question about the folder, or the end of the list."""
        questions = questions_of(library)
        view = look(library.root, questions[key]) if key else None
        messages, state.fix_messages = state.fix_messages, []
        keys = list(questions)
        return web.render(request, "sort.html", status_code=status_code, library=library, key=key, view=view, error=error,
                          messages=messages, total=len(keys), position=keys.index(key) + 1 if key else 0,
                          chosen=view.preselected if view and chosen is None else chosen, losses=losses)

    @app.get("/sort")
    def sort_get(request: Request, at: str = "", after: str = ""):
        library, response = web.library_or_page(request)
        if response:
            return response
        keys = list(questions_of(library))
        if at and at not in keys:
            return web.render(request, "not_found.html", status_code=404)
        try:
            return sort_page(request, library, at or next((k for k in keys if order(k) > order(after) or not after), None))
        except OSError:  # gone since the library was read
            state.rescan()
            return RedirectResponse("/", status_code=303)

    @app.post("/sort")
    async def sort_post(request: Request):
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
                return sort_page(request, library, key, 400, "Please choose what the folder is.")
            if what == ONE and view.question.reason is Reason.MODELS:
                return RedirectResponse("/combine?" + urlencode({"path": key}), status_code=303)
            if what == SEVERAL and view.question.reason not in (Reason.KINDS, Reason.MODELS):
                return RedirectResponse("/sort/split?" + urlencode({"path": key}), status_code=303)
            if view.stamp == stamp and losses(view, what) and not form.get("confirmed"):
                return web.render(request, "sort_confirm.html", answer=what, key=key, view=view, lost=losses(view, what))
        except OSError:
            state.rescan()
            return RedirectResponse("/sort", status_code=303)
        try:
            await run_in_threadpool(give_answer, library.root, questions[key], what, library.adoption_label, stamp)
        except AnswerRefused as exc:
            state.rescan()
            if key not in questions_of(state.library()):
                state.fix_messages = [("warning", str(exc))]
                return RedirectResponse("/sort", status_code=303)
            return sort_page(request, state.library(), key, 409, f"{exc} Please check the folder again.", what)
        now = {ONE: "one model", MAKE_GROUP: "a group", IGNORE: "ignored", SEVERAL: "a category with separate models"}
        text = f"{view.question.path.name} is {now[what]} now."
        if what == SEVERAL and view.question.reason is Reason.MODELS:
            text = f"The models in {view.question.path.name} stay separate."
        if what in (IGNORE, SEVERAL):
            text += SEE_SETTINGS
        state.fix_messages = [("notice", text)]
        state.rescan(adopt=what == SEVERAL, within=[view.question.path])  # its sub-folders are adopted like new folders
        thumbnails.prune(web.thumbnail_ids())  # PRV-13
        return RedirectResponse("/sort?" + urlencode({"after": key}), status_code=303)

    @app.get("/sort/confirm")
    def sort_confirm(request: Request, path: str = "", answer: str = ""):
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

    @app.post("/sort/reveal")
    async def sort_reveal(request: Request):
        library, response = web.library_or_page(request)
        if response:
            return response
        key = str((await request.form()).get("path", ""))
        question = questions_of(library).get(key)
        if question is None:
            return web.render(request, "not_found.html", status_code=404)
        try:
            opener.reveal(question.path)
        except OSError as exc:
            state.fix_messages = [("warning", f"{key} could not be opened in the file manager: {exc.strerror or exc}")]
        return RedirectResponse("/sort?" + urlencode({"at": key}), status_code=303)

    def folder_to_split(request: Request, key: str):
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

    def folder_split_page(request: Request, key: str, folder: Path, split: Split, by: str, seen: str,
                          status_code: int = 200, error: str | None = None):
        return web.render(request, "split.html", status_code=status_code, split=split, by=by, stamp=seen, error=error,
                          title=folder.name, directory=folder, action="/sort/split", folder_key=key,
                          base="/sort/split?" + urlencode({"path": key}) + "&", back="/sort?" + urlencode({"at": key}),
                          is_model_file=is_model_file, sub_folders=True, parent=parent_name(folder),
                          cannot_dissolve=cannot_dissolve(folder), has_details=(folder / SIDECAR_NAME).is_file())

    @app.get("/sort/split")
    def sort_split_get(request: Request, path: str = ""):
        folder, response = folder_to_split(request, path)
        if response:
            return response
        by = "word" if request.query_params.get("by") == "word" else "name"
        result = wanted_result(request.query_params.get("result"), folder)
        return folder_split_page(request, path, folder, propose_split(folder, by, result), by, split_stamp(folder))

    @app.post("/sort/split")
    async def sort_split_post(request: Request):
        """CLN-03: "Several models", with the split the page shows; the rescan adopts the sub-folders."""
        form = await request.form()
        key = str(form.get("path", ""))
        folder, response = folder_to_split(request, key)
        if response:
            return response
        split, by = split_from(form)
        if split.result != DISSOLVE:  # SPL-12; a group is an answer of its own
            split.result = SEPARATE
        seen = str(form.get("stamp", ""))
        try:
            outcome = await run_in_threadpool(split_model, folder, split, seen, state.library().adoption_label, 1)
        except FilesChanged as exc:
            state.rescan()
            fresh = propose_split(folder, by, wanted_result(split.result, folder))
            return folder_split_page(request, key, folder, fresh, by, split_stamp(folder), 409,
                                     f"{exc} Please check the new proposal.")
        except SplitRefused as exc:
            return folder_split_page(request, key, folder, split, by, seen, 400, str(exc))
        state.rescan(adopt=True, within=outcome.moved if split.result == DISSOLVE else [folder])
        thumbnails.prune(web.thumbnail_ids())  # PRV-13
        category = [("notice", f"{folder.name} is a category with separate models now.")]
        state.fix_messages = [*(category if split.result == SEPARATE else dissolved(folder, split, outcome)),
                              *split_messages(split, outcome)]
        return RedirectResponse("/sort?" + urlencode({"after": key}), status_code=303)

    def to_combine(request: Request, key: str):
        """(library, folder, asked, None) or the page to show instead."""
        library, response = web.library_or_page(request)
        if response:
            return None, None, False, response
        question = questions_of(library).get(key)
        if question and question.reason is Reason.MODELS:
            return library, question.path, True, None
        folder = level_to_combine(library, key.split("/")) if key else None
        if folder is None:
            return None, None, False, web.render(request, "not_found.html", status_code=404)
        return library, folder, False, None

    def combine_page(request: Request, library, key: str, folder: Path, asked: bool, status_code: int = 200,
                     error: str | None = None, chosen: dict | None = None):
        try:
            proposal = propose_one(library.root, folder)
        except (OSError, SidecarError, CombineRefused) as exc:
            text = f"The models in {folder.name} could not be read: {getattr(exc, 'strerror', None) or exc}. Nothing was changed."
            if asked:
                return sort_page(request, library, key, 409, text)
            state.fix_messages = [("warning", text)]
            return RedirectResponse("/", status_code=303)
        back = "/sort?" + urlencode({"at": key}, safe="/") if asked else "/?" + urlencode({"cat": key}, safe="/")
        return web.render(request, "combine.html", status_code=status_code, key=key, proposal=proposal,
                          record=proposal.record, chosen=chosen or {}, error=error, back=back)

    @app.get("/combine")
    def combine_get(request: Request, path: str = ""):
        library, folder, asked, response = to_combine(request, path)
        return response or combine_page(request, library, path, folder, asked)

    @app.post("/combine")
    async def combine_post(request: Request):
        form = await request.form()
        key = str(form.get("path", ""))
        library, folder, asked, response = to_combine(request, key)
        if response:
            if key and response.status_code == 404:  # it was possible when the page was opened
                state.rescan()
                name = key.rsplit("/", 1)[-1]
                state.fix_messages = [("warning", f"{name} can no longer be combined. Nothing was changed.")]
                return RedirectResponse("/", status_code=303)
            return response
        chosen = {detail: int(value) for detail in SINGLE if (value := str(form.get(detail, ""))).isdecimal()}
        try:
            record = await run_in_threadpool(combine, library.root, folder, chosen, str(form.get("stamp", "")))
        except ModelsChanged as exc:
            return combine_page(request, library, key, folder, asked, 409, f"{exc} Please check the new result.")
        except CombineRefused as exc:
            return combine_page(request, library, key, folder, asked, 400, str(exc), chosen)
        state.rescan()
        thumbnails.prune(web.thumbnail_ids())  # PRV-13
        if not asked:
            return RedirectResponse(f"/models/{record.id}", status_code=303)
        state.fix_messages = [("notice", f"{record.title} is one model now.")]
        return RedirectResponse("/sort?" + urlencode({"after": key}), status_code=303)

    return app
