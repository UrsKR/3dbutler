"""Web user interface (FastAPI, server-rendered with htmx).

Step 1: overview (SPEC-005), settings and first start (SPEC-011), import dialog
(SPEC-004), minimal details page (OVR-03), local-only protection (NFR-07, ADR-0001).
"""

import contextlib
import hashlib
import re
import secrets
import threading
from dataclasses import asdict, replace
from datetime import datetime
from pathlib import Path
from urllib.parse import quote, urlencode, urlparse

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
from starlette.background import BackgroundTask
from starlette.concurrency import run_in_threadpool

from .. import __version__, sample
from ..bulk_import import BulkJob, Progress, check_bulk_source, preview_bulk
from ..categories import RenameRefused, level_folder, relocate_level, relocation_status
from ..category_paths import PathRefused, describe_path, parse_levels, resolve_levels
from ..combining import SINGLE, CombineRefused, ModelsChanged, combinable, combine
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
from ..discovery import LABEL, AdoptionReport
from ..editing import (
    GROUP_FIELDS,
    MODEL_FIELDS,
    ConcurrentChange,
    InvalidSourceLinks,
    change_field,
    change_keywords,
    change_part_names,
    fingerprint,
    read_field,
)
from ..files import add_files, left_out
from ..filetypes import (
    FILE_TYPES,
    FileCategory,
    format_name,
    image_media_type,
    is_image,
    is_model_file,
    model_types_text,
    type_key,
    type_label,
)
from ..folder_fixes import (
    FixError,
    create_member_folders,
    create_model_folders,
    delete_empty_folder,
    plan_member_folders,
    plan_model_folders,
    staying_files,
)
from ..folder_import import import_folder, preview_folder, typed_folder, values_of
from ..gcode import print_details
from ..groups import (
    GROUP_RECORD_NAME,
    forget_member,
    noun,
    read_group_record,
    read_record,
    write_group_record,
)
from ..ignoring import ask_again
from ..import_details import one_model
from ..import_rows import BulkCandidate, find, rows
from ..importer import ImportRejected, UploadedFile, import_model, plan_target, refuse_records
from ..keywords import (
    KeywordChangeIncomplete,
    apply_spellings,
    keyword_list,
    new_name,
    remove_keyword,
    rename_keyword,
)
from ..launchers import LauncherError, Launchers
from ..library import (
    CREATE_MODELS,
    DELETE_FOLDER,
    FileEntry,
    Library,
    LibraryNotFound,
    Question,
    Reason,
    check_root,
    is_record_name,
    list_files,
)
from ..licenses import SUGGESTIONS as LICENSE_SUGGESTIONS
from ..licenses import foundry_initial
from ..licenses import recognise as recognise_license
from ..linkfiles import is_web_url
from ..moving import (
    LEAVE_GROUP,
    MoveRefused,
    move_into_group,
    move_model,
    move_status,
    start_group,
    stays,
)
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
from ..picker import BrowserPicker, PathPicker, PickerKind
from ..preview import (
    InvalidThumbnail,
    ThumbnailCache,
    automatic_order_text,
    can_be_thumbnail,
    file_in_view,
    group_picture_source,
    group_thumbnail_source,
    is_previewable,
    picture_program,
    picture_source,
    preview_format,
    preview_types_text,
    stored_picture,
    thumbnail_source,
    too_large,
)
from ..releases import load_releases, releases_since
from ..renaming import RenameFailed, apply_rename, plan_rename
from ..settings import (
    APPEARANCES,
    DAMAGED_FILE,
    SETTINGS_FILE,
    Settings,
    SettingsError,
    create_library_root,
    default_cache_dir,
    folder_path,
    library_root_notice,
    load_settings,
    missing_directories,
    remove_created,
    save_settings,
    validate_library_root,
)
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

WEB_DIR = Path(__file__).parent
LOCAL_HOSTS = {"127.0.0.1", "localhost", "[::1]"}
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
VIEWS = {"grid", "list"}
VIEW_COOKIE = "3dbutler_view"
SORT_OPTIONS = [("title", "Title"), ("added", "Date added"), ("modified", "Date modified")]


def filesize(size: int) -> str:
    if size < 1024:
        return plural(size, "byte")  # NFR-11
    for unit in ("KB", "MB", "GB"):
        size /= 1024
        if size < 1024 or unit == "GB":
            return f"{size:.1f} {unit}"
    return f"{size:.1f} GB"


def timestamp(value) -> str:
    """ISO timestamp or datetime in local time, e.g. "2026-01-02 09:30"; unknown text unchanged."""
    if not value:
        return ""
    try:
        moment = value if isinstance(value, datetime) else datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return str(value)
    return moment.astimezone().strftime("%Y-%m-%d %H:%M")


def day(value) -> str:
    """The day of a timestamp in local time; unknown text unchanged (Q-447)."""
    shown = timestamp(value)
    return shown if shown == value else shown[:10]


# DET-04, DET-16: sections of the file list, in display order
FILE_SECTIONS = [(FileCategory.CAD, "cad", "CAD files"), (FileCategory.PRINTABLE, "printable", "Printable files"),
                 ("images", "images", "Images"), (FileCategory.OTHER, "other", "Other files")]  # SPEC-046 IMG-07


def thumbnail_format(name: str) -> str | None:
    """What the overview's script draws: 'stl', '3mf', 'obj', or 'image' (SPEC-046 IMG-04)."""
    return "image" if is_image(name) else preview_format(name)


def file_media_type(name: str) -> str:
    return image_media_type(name) if is_image(name) else "application/octet-stream"


def in_section(entry, section) -> bool:
    """DET-04 with SPEC-046 IMG-07: images are other files with a group of their own, before the others."""
    if section == "images":
        return entry.category is FileCategory.OTHER and is_image(entry.name)
    if section is FileCategory.OTHER:
        return entry.category is FileCategory.OTHER and not is_image(entry.name)
    return entry.category is section


_STATIC_VERSIONS: dict[tuple[str, int], str] = {}


def category_filter(params) -> list[str]:
    """SPEC-048 DEP-02: the overview's category path from `cat`, its levels joined with "/" (LIB-05: no "/" in
    a folder name); an old address's `sub` adds the second level."""
    levels = [name.strip() for name in params.get("cat", "").split("/") if name.strip()]
    sub = params.get("sub", "").strip()
    return [*levels, sub] if sub and levels else levels


def typed_path(form) -> str:
    """SPEC-048 DEP-06: the text of a form's path field; a "subcategory" field of an older form adds a level."""
    return " / ".join(text for name in ("category", "subcategory") if (text := str(form.get(name, "")).strip()))


def path_query(path) -> str:
    """The overview address of a category path (DEP-05)."""
    return "/?" + urlencode({"cat": "/".join(path)})


SEE_SETTINGS = " You can change this in the settings."  # SPEC-050 CLN-06


def static_url(path: str) -> str:
    """NFR-12: the address of a static file changes with its content, so browsers never keep an old copy."""
    file = WEB_DIR / "static" / path
    try:
        stamp = file.stat().st_mtime_ns
    except OSError:
        return f"/static/{path}"
    key = (path, stamp)
    if key not in _STATIC_VERSIONS:
        _STATIC_VERSIONS[key] = hashlib.sha256(file.read_bytes()).hexdigest()[:12]
    return f"/static/{path}?v={_STATIC_VERSIONS[key]}"


def local_target(target: str) -> str:
    """A path on this server to return to; anything else (other hosts, odd forms) gives the overview."""
    if target.startswith("/") and not target.startswith(("//", "/\\")) and "\\" not in target:
        return target
    return "/"


class AppState:
    """Settings and the in-memory library index of the running application."""

    def __init__(self, config_dir: Path, library_override: Path | None):
        self.config_dir = config_dir
        self.library_override = library_override
        self._library: Library | None = None
        self._lock = threading.Lock()
        self.last_rescan: AdoptionReport | None = None  # SPEC-004 ADD-09
        self.fix_messages: list[tuple[str, str]] = []  # SPEC-041: ("notice" or "warning", text), shown once
        self.bulk_job: BulkJob | None = None  # SPEC-004 ADD-28: one at a time, kept until the next
        self.import_progress: Progress | None = None  # SPEC-050 CLN-14: the source that is imported piece by piece

    def settings(self) -> Settings:
        return load_settings(self.config_dir)

    def library_root(self) -> Path | None:
        if self.library_override:
            return self.library_override
        return self.settings().library_root

    def library(self) -> Library:
        """The index for the current root; built on first use. Raises LibraryNotFound."""
        root = self.library_root()
        with self._lock:
            if self._library is None or self._library.root != root:
                self._library = Library(root)
            else:  # LIB-11: e.g. the drive was disconnected; the index is kept for its return
                check_root(root)
            return self._library

    def rescan(self, adopt: bool = False, within: list[Path] | None = None) -> None:
        """adopt for the rescan button (SPEC-004 ADD-01), and after an answer or a fix for the folders within (Q-438)."""
        if adopt:
            self.library()  # build the index first if no page has been shown yet
        with self._lock:
            if self._library is None:
                return
            report = self._library.refresh(adopt=adopt, within=within)
            if adopt:
                self.last_rescan = report

    def add(self, directory: Path) -> None:
        """ADD-47: add one new model to the index without a full rescan; a group with its members (GRP-31)."""
        with self._lock:
            if self._library is not None:
                if (directory / GROUP_RECORD_NAME).is_file():
                    self._library.add_group(directory)
                else:
                    self._library.add(directory)

    def remove(self, model_id: str) -> None:
        """SPEC-029 TRS-02."""
        with self._lock:
            if self._library is not None:
                self._library.remove(model_id)

    def remove_group(self, group_id: str) -> None:
        """SPEC-014 GRP-18, GRP-26."""
        with self._lock:
            if self._library is not None:
                self._library.remove_group(group_id)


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

    def thumbnail_file(entry):
        """PRV-05, PRV-14, GRP-14: (3D file or image, file with a stored picture, is it chosen?) for the thumbnail of a
        model or group; at most one of the two files is given."""
        files = entry.all_files if entry.is_group else entry.files
        name = entry.record.preview_file
        if name and name.lower().endswith(".gcode"):  # GCO-10, GCO-11
            found = next((f for f in files if f.name == name), None)
            if found and stored_picture(entry.directory / name):
                return None, found, True
        source = group_thumbnail_source(entry) if entry.is_group else thumbnail_source(entry.record, files)
        if source and source.name == name:
            return source, None, True
        if source is None or too_large(source):
            picture = group_picture_source(entry) if entry.is_group else picture_source(entry.directory, files)
            if picture:
                return None, picture, False
        return source, None, False

    def with_stored_gcode_picture(directory: Path, files) -> set[str]:
        """GCO-08, GCO-11: these G-code files can be shown in the view and chosen as thumbnail."""
        return {f.name for f in files if f.name.lower().endswith(".gcode") and stored_picture(directory / f.name)}

    def thumbnail(entry) -> dict:
        """PRV-04, PRV-05, D-3, D-8: the cached thumbnail, or what the overview has to render."""
        source, picture, _ = thumbnail_file(entry)
        if picture:
            return {"url": picture_url(entry, picture)}
        if source is None or too_large(source):
            return {}
        key = thumbnails.key(entry.record.id, source)
        if thumbnails.get(entry.record.id, key):
            return {"url": f"/thumbnails/{entry.record.id}/{key}.png"}
        kind = "groups" if entry.is_group else "models"
        return {"source": f"/{kind}/{entry.record.id}/files/{quote(source.name)}",
                "format": thumbnail_format(source.name), "key": key}

    templates.env.globals["thumbnail"] = thumbnail

    def card_count(entries) -> str:
        """Q-130: the result count names models and groups."""
        groups = sum(1 for e in entries if e.is_group)
        models = len(entries) - groups
        if not groups:
            return plural(models, "model")
        return plural(groups, "group") if not models else f"{plural(models, 'model')} and {plural(groups, 'group')}"

    templates.env.globals["card_count"] = card_count

    def thumbnail_ids() -> list[str]:
        """PRV-13: models and groups have thumbnails."""
        library = state.library()
        return [m.record.id for m in library.models] + [g.record.id for g in library.groups]

    def picture_url(model, entry) -> str:
        """FCP-01, FCP-02, FUS-04: versioned by the file's name, size and time, so a changed file shows its new
        picture. Those of groups are asked for each time instead (GCO-11)."""
        if model.is_group:
            return f"/groups/{model.record.id}/picture/{quote(entry.name)}"
        return f"/models/{model.record.id}/picture/{quote(entry.name)}?v={thumbnails.key(model.record.id, entry)}"

    def system_cursor() -> bool:
        """SPEC-063 INE-15."""
        try:
            return state.settings().system_cursor
        except SettingsError:
            return False

    def current_appearance() -> str:
        try:
            return state.settings().appearance
        except SettingsError:
            return "system"

    def whats_new() -> list:
        """SPEC-055 NEW-01, NEW-04: the releases since the last one the user saw; none without settings."""
        try:
            return releases_since(state.settings().last_seen_version, __version__)
        except SettingsError:
            return []

    def guide_context(library, came_from: str) -> dict:
        """SPEC-052 GDE-07: whether the library has the sample model; GDE-14: the page
        its link opens."""
        found = library.get(sample.ID)
        came_from = (library.get(came_from) or library.get_group(came_from))  # GDE-16
        shown = came_from or found or (library.models[0] if library.models else None)  # by title
        return {"sample_there": found is not None, "example": f"{shown.url}?explain=page" if shown else None,
                "example_label": f"Back to the {noun(shown.record)}" if came_from else "Show me a model"}

    def guide_due(name: str) -> bool:
        """SPEC-052 GDE-01, GDE-15: guide_seen or page_guide_seen."""
        try:
            return not getattr(state.settings(), name)
        except SettingsError:
            return False

    def render(request: Request, name: str, status_code: int = 200, **context):
        context.setdefault("appearance", current_appearance())  # APP-06: rendered on the server
        context.setdefault("system_cursor", system_cursor())
        context.setdefault("whats_new", whats_new())
        if request.query_params.get("rescanned") and state.last_rescan:  # SPEC-004 ADD-07, ADD-09
            context.setdefault("rescan", state.last_rescan)
        return templates.TemplateResponse(request, name, context, status_code=status_code)

    @app.exception_handler(404)
    async def unknown_address(request: Request, exc):
        """GDE-18: the same page as for a model or group that is gone."""
        if request.url.path.startswith(("/api/", "/static/")):
            return await http_exception_handler(request, exc)
        return render(request, "not_found.html", status_code=404)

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

    def library_or_page(request: Request):
        """Returns (library, None) or (None, response) for missing settings or library."""
        try:
            root = state.library_root()
        except SettingsError:
            return None, RedirectResponse("/settings", status_code=303)
        if root is None:
            return None, RedirectResponse("/setup", status_code=303)
        try:
            return state.library(), None
        except LibraryNotFound as error:
            return None, render(request, "library_missing.html", status_code=503, root=error.root,
                                reason=error.reason,
                                can_create=not state.library_override and not validate_library_root(error.root),
                                to_create=missing_directories(error.root))

    # --- overview ------------------------------------------------------------------------

    @app.get("/")
    def overview(request: Request):
        library, response = library_or_page(request)
        if response:
            return response
        params = request.query_params
        text = params.get("q", "")
        keywords = [k for k in params.getlist("kw") if k.strip()]
        file_types = [t.casefold() for t in params.getlist("ft") if t.strip()]
        path = category_filter(params)  # SPEC-048 DEP-02
        fold = lambda names: tuple(n.casefold() for n in names)  # CAT-09
        selected = fold(path)
        direct = params.get("direct") == "1" or params.get("nocat") == "1" or (  # DEP-03; old addresses
            bool(path) and params.get("nosub") == "1")
        own = params.get("own") == "1"  # SPEC-031 OWN-04
        sort = params.get("sort", "title")
        requested_view = params.get("view")
        view = requested_view if requested_view in VIEWS else request.cookies.get(VIEW_COOKIE)
        view = view if view in VIEWS else "grid"
        adopted = params.get("adopted") == "last"  # SPEC-004 ADD-09
        models = library.search(text=text, keywords=keywords, path=path, direct=direct,
                                sort=sort, file_types=file_types, own=own,
                                ids=set(state.last_rescan.adopted if state.last_rescan else []) if adopted else None)

        def link(**changes) -> str:
            query = {"q": text, "cat": "/".join(path), "direct": "1" if direct else None, "kw": keywords,
                     "ft": file_types, "sort": sort, "own": "1" if own else None, "adopted": "last" if adopted else None}
            query.update(changes)
            pairs = [(k, v) for k, value in query.items()
                     for v in (value if isinstance(value, list) else [value])
                     if v and not (k == "sort" and v == "title")]
            return "/?" + urlencode(pairs) if pairs else "/"

        counts = library.keyword_counts(cards=True)  # KEY-05 (Q-420)
        known = {name.casefold() for name, _ in counts}
        gone = {k.casefold(): k for k in keywords if k.casefold() not in known}  # OVR-23: selected, but not in use any more
        combine_url = None  # SPEC-050 CLN-13: only for the whole level
        if path and not (text or keywords or file_types or own or adopted or direct) and (
                level := level_to_combine(library, path)):
            combine_url = "/combine?" + urlencode({"path": inner_path(level, library.root)}, safe="/")
        context = {
            "models": models, "library": library, "text": text, "keywords": keywords,
            "path": path, "direct": direct, "sort": sort,
            "on_path": lambda level: selected[:len(level.path)] == fold(level.path),  # DEP-02: open (Q-287)
            "is_selected": lambda level: selected == fold(level.path),
            "file_types": file_types, "file_type_counts": library.file_type_counts(),
            "type_label": type_label, "view": view,
            "sort_options": SORT_OPTIONS, "link": link, "tree": library.category_tree(),
            "keyword_counts": counts, "keywords_gone": [(name, 0) for name in gone.values()],
            "without_keyword": lambda name: [k for k in keywords if k.casefold() != name.casefold()],
            "category_paths": path_choices(library),  # SPEC-048 DEP-14 with DEP-06
            "deleted": params.get("deleted"), "forgotten": params.get("forgotten"),  # SPEC-029 TRS-02b
            "group_removed": params.get("group_removed"),  # SPEC-014 GRP-26
            "adopted_filter": adopted,
            "combine_url": combine_url,
            "own": own, "own_count": library.own_creation_count(),  # SPEC-031 OWN-04
            "selected_keywords": {k.casefold() for k in keywords},
            "fix_messages": state.fix_messages, "problems_open": params.get("problems") == "1",  # SPEC-041
            "guide_due": guide_due("guide_seen"), **guide_context(library, params.get("from", "")),  # SPEC-052
        }
        state.fix_messages = []
        # OVR-22: only a search gets the results alone; the browser must not take them for the page (Q-443)
        headers = request.headers
        part = bool(headers.get("hx-request")) and not headers.get("hx-history-restore-request")
        response = render(request, "_results.html" if part else "overview.html", **context)
        response.headers["Vary"] = "HX-Request, HX-History-Restore-Request"
        if part:
            response.headers["Cache-Control"] = "no-store"
        if requested_view in VIEWS:
            response.set_cookie(VIEW_COOKIE, requested_view, max_age=10 * 365 * 24 * 3600, samesite="strict")
        return response

    @app.post("/rescan")
    async def rescan(request: Request):
        """OVR-11: always the whole library; back to the page the rescan was started from."""
        form = await request.form()
        try:
            state.rescan(adopt=True)  # SPEC-004 ADD-01
            thumbnails.prune(thumbnail_ids())  # PRV-13
        except (LibraryNotFound, SettingsError, OSError):
            pass
        target = local_target(str(form.get("next", "")))
        report = state.last_rescan
        if report and report.anything:  # ADD-09, D-12, GRP-25, GRP-26: something to report
            target += ("&" if "?" in target else "?") + "rescanned=1"
        return RedirectResponse(target, status_code=303)

    # --- fixing folder problems (SPEC-041) ------------------------------------------------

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

    templates.env.globals.update(problem_label=problem_label, create_label=create_label,
                                 create_confirmation=create_confirmation,
                                 empty_folders=empty_folders, delete_all_confirmation=delete_all_confirmation)

    @app.post("/problems/fix")
    async def problems_fix(request: Request):
        """FIX-01 to FIX-03, FIX-06; only for problems the list reports, with the fix they offer."""
        library, response = library_or_page(request)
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
                opener.reveal(problem.path)
            except OSError as exc:
                what = problem_label(library, problem)
                messages.append(("warning", f"{what} could not be opened in the file manager: {exc.strerror or exc}"))
            state.fix_messages = messages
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
                return render(request, "not_found.html", status_code=404)
            try:
                await run_in_threadpool(ask_again, library.root / key, name, separate)
                concerned = [] if library.root / key == library.root else [library.root / key]
            except OSError as exc:
                messages.append(("warning", f"The note for {name or key} could not be changed: {exc.strerror or exc}"))
        else:
            return render(request, "not_found.html", status_code=404)
        try:  # FIX-05: the list shows the new state; new model folders are adopted (ADD-01)
            state.rescan(adopt=True, within=concerned)
            thumbnails.prune(thumbnail_ids())
        except (LibraryNotFound, SettingsError, OSError):
            pass
        state.fix_messages = messages
        if target == "/settings":  # the list of ignored files and folders
            return RedirectResponse("/settings?rescanned=1#ignored", status_code=303)
        return RedirectResponse(target + ("&" if "?" in target else "?") + "rescanned=1&problems=1#problems",
                                status_code=303)

    # --- settings ------------------------------------------------------------------------

    def settings_page(request: Request, first_start: bool, status_code: int = 200, **extra):
        error = None
        try:
            settings = state.settings()
        except SettingsError as exc:
            settings = Settings(None)
            error = (f"{exc} Please choose the library folder again; everything else is reset. When you save, "
                     f"the present file is kept as {DAMAGED_FILE}.")  # SET-21
        library = None
        if not first_start and not error:
            try:
                library = state.library() if state.library_root() else None
            except (LibraryNotFound, SettingsError, OSError):
                pass
        if library:
            extra["messages"], state.fix_messages = state.fix_messages, []
        values = {"error": error, "library_root": settings.library_root or "", "chosen": settings.appearance,
                  "cursor_choice": settings.system_cursor} | extra
        return render(request, "settings.html", status_code=status_code, first_start=first_start, library=library,
                      override=state.library_override, launcher=app.state.launchers, packaged=packaged, **values)

    def nothing_chosen() -> bool:
        """SET-05: the first start is not done yet; a damaged settings file is no first start (SET-21)."""
        try:
            return state.library_root() is None
        except SettingsError:
            return False

    @app.get("/setup")
    def setup(request: Request):
        """SET-05: only as long as no library folder is chosen."""
        try:
            if state.library_root() is not None:
                return RedirectResponse("/", status_code=303)
        except SettingsError:
            return RedirectResponse("/settings", status_code=303)
        return settings_page(request, first_start=True)

    @app.get("/settings")
    def settings_get(request: Request):
        if nothing_chosen():
            return RedirectResponse("/setup", status_code=303)
        return settings_page(request, first_start=False)

    @app.post("/settings")
    async def settings_post(request: Request):
        form = await request.form()
        root_text = str(form.get("library_root", "")).strip()
        root = folder_path(root_text)
        try:
            current = state.settings()
        except SettingsError:
            current = Settings(None)
        chosen = str(form.get("appearance") or current.appearance)  # APP-07: absent on first start
        forced = "on" in form.getlist("system_cursor") if "system_cursor" in form else current.system_cursor  # INE-15

        def refused(error: str):
            return settings_page(request, first_start=nothing_chosen(), status_code=400, error=error,
                                 library_root=root_text,
                                 chosen=chosen if chosen in APPEARANCES else current.appearance,
                                 cursor_choice=forced)

        if chosen not in APPEARANCES:
            return refused(f"Unknown appearance {chosen!r}.")
        error = validate_library_root(root)
        if error:
            return refused(error)
        created = []
        if not root.exists():
            try:
                created = create_library_root(root)  # SET-15
            except OSError as exc:  # SET-17
                return refused(f"The folder {root} cannot be created: {exc.strerror or exc}")
        first = not (state.config_dir / SETTINGS_FILE).exists() and not state.library_override  # SPEC-052 GDE-01
        try:
            save_settings(state.config_dir, replace(
                current, library_root=root, appearance=chosen, system_cursor=forced,
                guide_seen=current.guide_seen and not first,
                page_guide_seen=current.page_guide_seen and not first))  # NEW-02
        except OSError as exc:  # SET-20
            remove_created(created)
            return refused(f"The settings could not be saved: {exc.strerror or exc}")
        if first and sample.is_empty(root):  # GDE-07
            try:
                await run_in_threadpool(sample.add_sample, root)
            except OSError as exc:  # GDE-11
                state.fix_messages = [("warning", f"The sample model could not be added: {exc.strerror or exc}")]
        if not state.library_override:
            app.state.library_root = root
        target = local_target(str(form.get("next", ""))) if root == current.library_root else "/"  # SPEC-061 DLG-04
        return RedirectResponse(target, status_code=303)

    # --- SPEC-052: how your library is organized ------------------------------------------------

    def note_seen(name: str) -> Response:
        try:
            save_settings(state.config_dir, replace(state.settings(), **{name: True}))
        except (SettingsError, OSError):
            pass
        return Response(status_code=204)

    @app.post("/library-guide/seen")
    def library_guide_seen():
        """GDE-01: sent by page-guide.js when the box was shown by itself."""
        return note_seen("guide_seen")

    @app.post("/page-guide/seen")
    def page_guide_seen():
        """GDE-15: the same on the page of a model."""
        return note_seen("page_guide_seen")

    # --- SPEC-055: what's new ------------------------------------------------------------------

    @app.post("/whats-new/seen")
    async def whats_new_seen(request: Request):
        """NEW-02: closing the dialog stores the running version; back to the page it was shown on."""
        form = await request.form()
        try:
            save_settings(state.config_dir, replace(state.settings(), last_seen_version=__version__))
        except (SettingsError, OSError):
            pass
        return RedirectResponse(local_target(str(form.get("next", ""))), status_code=303)

    @app.get("/whats-new")
    def whats_new_page(request: Request):
        """NEW-06: the history, newest first; only versions with a description (user, 2026-12-23)."""
        described = [r for r in load_releases() if r.paragraphs or r.items]
        return render(request, "whats_new.html", releases=described, whats_new=[])

    @app.post("/settings/launcher")
    async def settings_launcher(request: Request):
        """SPEC-016 LCH-06, AC-1: create or remove the launcher of this system; not in the downloaded
        application (SPEC-038 APP-03)."""
        if packaged:
            return PlainTextResponse("Not found", status_code=404)
        action = str((await request.form()).get("action", ""))
        launchers = app.state.launchers
        try:
            if action == "create":
                launchers.create()
                return RedirectResponse("/settings?launcher=created", status_code=303)
            if action == "remove":
                launchers.remove()
                return RedirectResponse("/settings?launcher=removed", status_code=303)
            error = f"Unknown action {action!r}."
        except LauncherError as exc:
            error = str(exc)
        return settings_page(request, first_start=False, status_code=400, launcher_error=error)

    # --- quitting --------------------------------------------------------------------------

    @app.post("/quit")
    def quit_app(request: Request):
        """SPEC-016 LCH-08, AC-8: the page is sent first, then the server stops (RUN-06)."""
        stop = app.state.quit
        return templates.TemplateResponse(request, "stopped.html", {"appearance": current_appearance()},
                                          background=BackgroundTask(stop) if stop else None)

    @app.get("/quit/question")
    def quit_question():
        """ADD-28 (Q-425): asked when the user quits, since an open page does not know about the import."""
        return JSONResponse({"question": "An import is running. Quit anyway?" if bulk_running() else "Quit 3D Butler?"})

    # --- import dialog -------------------------------------------------------------------

    def path_choices(library: Library) -> list[str]:
        """SPEC-048 DEP-06: every existing level, with its whole path, for the suggestions of a path field."""
        return [level.label for level in library.category_tree().levels()]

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
        library, response = library_or_page(request)
        return JSONResponse({"hint": "" if response else name_hint(library, title, category, answer, group)})

    def new_model_page(request: Request, library: Library, status_code: int = 200, error=None, values=None):
        values = values or {}
        group, group_label = known_group(library, values.get("group", ""))
        return render(request, "new_model.html", status_code=status_code, error=error, values=values, group=group,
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
        library, response = library_or_page(request)
        if response:
            return response
        return new_model_page(request, library, values={"group": request.query_params.get("group", "")})

    @app.post("/models")
    async def create_model(request: Request):
        library, response = library_or_page(request)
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
        return render(request, "import_folder.html", status_code=status_code, path=path, entry=entry, row=row,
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
        library, response = library_or_page(request)
        if response:
            return response
        params = request.query_params
        path = typed_folder(params.get("path", ""))
        group = params.get("group", "")
        if bulk_running():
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
        library, response = library_or_page(request)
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
                if bulk_running():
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

    def bulk_running() -> bool:
        return state.bulk_job is not None and not state.bulk_job.finished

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
        return render(request, "import_folder.html", status_code=status_code, error=error, last=state.bulk_job,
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
        if bulk_running():
            return RedirectResponse("/models/bulk-import/progress", status_code=303)
        query = urlencode([(k, v) for k, v in request.query_params.multi_items()])
        return RedirectResponse("/models/import-folder" + (f"?{query}" if query else ""), status_code=303)

    @app.post("/models/bulk-import")
    async def bulk_post(request: Request):
        library, response = library_or_page(request)
        if response:
            return response
        if bulk_running():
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
            return render(request, template, job=job, finished=False, listing=None)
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
        return render(request, "bulk_progress.html", job=job, finished=True, **context)

    # --- groups (SPEC-014 GRP-13, GRP-14) ------------------------------------------------------

    def group_or_404(request: Request, group_id: str):
        library, response = library_or_page(request)
        if response:
            return None, response
        group = library.get_group(group_id)
        if group is None:
            return None, render(request, "not_found.html", status_code=404)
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
        return render(request, "group.html", labels=labels, print_blocks=blocks,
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
            return render(request, "not_found.html", status_code=404)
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
            return render(request, "not_found.html", status_code=404)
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
        return render(request, "member_folders.html", group=group, plan=plan,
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
        return render(request, "delete_group.html", status_code=status_code, group=group, error=error,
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
            thumbnails.prune(thumbnail_ids())
        except (LibraryNotFound, SettingsError, OSError):
            pass
        return RedirectResponse("/?" + urlencode({"deleted": group.record.title}), status_code=303)

    # --- details (minimal, step 1) -------------------------------------------------------

    @app.get("/models/{model_id}")
    def model_details(request: Request, model_id: str):
        library, response = library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None:
            return render(request, "not_found.html", status_code=404)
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
        return render(request, "model.html", status_code=status_code, model=model, page_guide_due=guide_due("page_guide_seen"),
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
                      picture_url=picture_url, picture_program=picture_program,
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
        library, response = library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None or not can_be_thumbnail(name) or name not in {f.name for f in model.files}:
            return render(request, "not_found.html", status_code=404)
        return FileResponse(model.directory / name, media_type=file_media_type(name),
                            headers={"Cache-Control": "no-cache"})

    @app.post("/models/{model_id}/thumbnail-file")
    async def choose_thumbnail_file(request: Request, model_id: str):
        """DET-09, D-7: saved at once; only this field is written, read fresh from the sidecar."""
        library, response = library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None:
            return render(request, "not_found.html", status_code=404)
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
        library, response = library_or_page(request)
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
        library, response = library_or_page(request)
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
        library, response = library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None:
            return render(request, "not_found.html", status_code=404)
        form = await request.form()
        action, name = str(form.get("action", "")), str(form.get("name", ""))
        if action not in ("open", "reveal"):
            return details_page(request, library, model, 400, f"Unknown action {action!r}.")
        if action == "reveal" and name:  # FIL-09: the model directory only, no per-file show
            return details_page(request, library, model, 400, "Only the model folder can be shown in the file manager.")
        if name:
            names = {f.name for f in model.files}  # FIL-11: only files of the model
            if name not in names:
                return render(request, "not_found.html", status_code=404)
            target = model.directory / name
        elif action == "reveal":
            target = model.directory
        else:
            return render(request, "not_found.html", status_code=404)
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
        library, response = library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None:
            return render(request, "not_found.html", status_code=404)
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
        return render(request, "edit_files.html", **left_out_names(request),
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
        library, response = library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None:
            return render(request, "not_found.html", status_code=404)
        return edit_page(request, model)

    @app.post("/models/{model_id}/edit")
    async def save_model(request: Request, model_id: str):
        library, response = library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None:
            return render(request, "not_found.html", status_code=404)
        if is_single_part(model.files):  # PRT-11, SPEC-027 D-6: part names stay as stored
            return RedirectResponse(model.url, status_code=303)
        return await save_part_names(request, model, edit_page)

    # --- keywords from the overview (SPEC-051 KWO-01, KWO-02, KWO-04) ----------------------------

    def reason(directory: Path, exc: Exception) -> str:
        """INE-34: why the record of a model or group could not be read or written."""
        if not directory.is_dir():
            return f"The folder “{directory.name}” is no longer there. Rescan the library."
        if isinstance(exc, SidecarError):
            return f"The record cannot be read ({exc})."
        return exc.strerror or str(exc)

    def not_saved(directory: Path, exc: Exception) -> JSONResponse:
        return JSONResponse({"error": f"The change could not be saved: {reason(directory, exc)}"}, status_code=500)

    def keywords_answer(directory: Path, record, status_code: int = 200, message: str | None = None):
        body = {"keywords": record.keywords, "fingerprint": fingerprint(directory),
                "changed": timestamp(record.updated_at)}  # DET-02a: shown on the details page
        if message:
            body["message"] = message
        return JSONResponse(body, status_code=status_code)

    @app.get("/models/{model_id}/keywords")
    def model_keywords(request: Request, model_id: str):
        """KWO-02: the stored keywords and the version they belong to (MOD-09); groups have none (KWO-04)."""
        library, response = library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None:
            return JSONResponse({"error": "No such model."}, status_code=404)
        try:
            return keywords_answer(model.directory, read_sidecar(model.directory))
        except (OSError, SidecarError) as exc:
            return JSONResponse({"error": f"The keywords could not be read: {reason(model.directory, exc)}"}, status_code=500)

    @app.post("/models/{model_id}/keywords")
    async def change_model_keywords(request: Request, model_id: str):
        """KWO-01, KWO-02: add (comma-separated) or remove keywords, saved at once."""
        library, response = library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None:
            return JSONResponse({"error": "No such model."}, status_code=404)
        form = await request.form()
        try:
            record = change_keywords(model.directory, str(form.get("fingerprint", "")),
                                     add=str(form.get("add", "")).split(","), remove=str(form.get("remove", "")),
                                     known=[name for name, _ in library.keyword_counts()])
        except ConcurrentChange:  # MOD-09
            return keywords_answer(model.directory, read_sidecar(model.directory), 409,
                                   "The keywords were changed elsewhere (another tab or an edit by hand). "
                                   "Nothing was saved; these are the current keywords.")
        except (OSError, SidecarError) as exc:
            return not_saved(model.directory, exc)
        state.add(model.directory)
        return keywords_answer(model.directory, record)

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
        return render(request, "rename.html", status_code=status_code, entry=entry, plan=plan, title=title,
                      fingerprint=stamp, error=error)

    @app.get("/{kind}/{entry_id}/rename")
    def rename_preview(request: Request, kind: str, entry_id: str, title: str = "", fingerprint: str = ""):
        library, response = library_or_page(request)
        if response:
            return response
        entry = field_entry(library, kind, entry_id, "title")
        if entry is None:
            return render(request, "not_found.html", status_code=404)
        return rename_page(request, entry, title, fingerprint)

    @app.post("/{kind}/{entry_id}/rename")
    async def rename_entry(request: Request, kind: str, entry_id: str):
        """INE-08: carries out exactly what the preview showed (SPEC-001 D-1)."""
        library, response = library_or_page(request)
        if response:
            return response
        entry = field_entry(library, kind, entry_id, "title")
        if entry is None:
            return render(request, "not_found.html", status_code=404)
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
        library, response = library_or_page(request)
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
        library, response = library_or_page(request)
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
        return render(request, "tidy.html", status_code=status_code, model=entry, plan=plan, error=error,
                      base=entry.url)

    async def tidy_one_file(request: Request, entry, page):
        """TDY-04, TDY-05: "Tidy name" in the row of a file of a model or of a group itself (GRP-16); page shows the
        entry's page with a status and an error."""
        form = await request.form()
        name, new_name = str(form.get("name", "")), str(form.get("new_name", ""))
        record = read_record(entry.directory)
        plan = plan_tidy_file(entry.directory, record, name)
        if plan is None:
            return render(request, "not_found.html", status_code=404)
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
        library, response = library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None:
            return render(request, "not_found.html", status_code=404)
        return tidy_page(request, model, plan_tidy(model.directory, read_sidecar(model.directory)))

    @app.post("/models/{model_id}/tidy")
    async def tidy_post(request: Request, model_id: str):
        library, response = library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None:
            return render(request, "not_found.html", status_code=404)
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
        library, response = library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None:
            return render(request, "not_found.html", status_code=404)
        return await tidy_one_file(request, model, lambda *args: details_page(request, library, model, *args))

    # --- deleting files and models (SPEC-029 TRS-01 to TRS-04, D-1, D-2) -------------------------

    @app.post("/models/{model_id}/delete-file")
    async def delete_file_post(request: Request, model_id: str):
        library, response = library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None:
            return render(request, "not_found.html", status_code=404)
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
        return render(request, "delete_model.html", status_code=status_code, model=model, error=error,
                      not_shown=hidden, others=others)

    @app.get("/models/{model_id}/delete")
    def delete_get(request: Request, model_id: str):
        library, response = library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None:
            return render(request, "not_found.html", status_code=404)
        return delete_page(request, model)

    @app.post("/models/{model_id}/delete")
    async def delete_post(request: Request, model_id: str):
        library, response = library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None:
            return render(request, "not_found.html", status_code=404)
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
            thumbnails.prune(thumbnail_ids())
        except (LibraryNotFound, SettingsError, OSError):
            pass
        return RedirectResponse("/?" + urlencode(params), status_code=303)

    # --- moving (SPEC-017 CAT-04, CAT-05, D-1 to D-5; SPEC-001 LIB-15, LIB-16, LIB-19; DET-14) --

    def group_choices(library: Library, exclude: str | None = None) -> list[tuple[str, str]]:
        """SPEC-035 MEM-02, MEM-04: the groups to choose from, e.g. ("<id>", "Shelf (Home / Slatwall)")."""
        return [(g.record.id, f"{g.record.title} ({g.location or 'Uncategorized'})")
                for g in library.groups if g.record.id != exclude]

    def grouping_page(request: Request, library: Library, model, values: dict, status_code: int = 200,
                      error: str | None = None):
        """SPEC-048 DEP-17: the group targets of a model (SPEC-035 MEM-01 to MEM-03, MEM-08); its category is
        changed in place (DEP-16)."""
        values = {"target": "", "group": "", "group_title": model.title, **values}
        return render(request, "group_model.html", status_code=status_code, model=model, values=values, error=error,
                      base=model.url, groups=group_choices(library, model.group),  # MEM-06: no group in a group
                      member_of=library.get_group(model.group) if model.group else None)  # MEM-03

    def after_leaving(library: Library, old_group, target: Path) -> dict:
        """MEM-03, MEM-07, GRP-26: a member that left its group; the group is removed when it has no members left.
        Returns the parameters for the page that follows."""
        params = {}
        if old_group and target.parent != old_group.directory:
            forget_member(old_group.directory, target.name)  # MEM-07
            if not old_group.members:  # GRP-26
                if remove_if_empty(library.root, old_group.directory):
                    state.remove_group(old_group.record.id)
                    params["group_removed"] = old_group.record.title
                else:
                    state.rescan()  # reported as "Group without members"
            else:
                state.add(old_group.directory)
        return params

    @app.get("/models/{model_id}/group")
    def grouping_get(request: Request, model_id: str):
        library, response = library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None:
            return render(request, "not_found.html", status_code=404)
        return grouping_page(request, library, model, {})

    @app.post("/models/{model_id}/group")
    async def grouping_post(request: Request, model_id: str):
        library, response = library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None:
            return render(request, "not_found.html", status_code=404)
        form = await request.form()
        values = {name: str(form.get(name, "")) for name in ("target", "group", "group_title")}
        old_group = library.get_group(model.group) if model.group else None
        try:
            new_group = None
            if values["target"] == "new-group":  # SPEC-035 MEM-01; for a member next to its group (Q-135)
                new_group = await run_in_threadpool(start_group, library.root, model.directory, values["group_title"])
                target = new_group / model.directory.name
            elif values["target"] == "group":  # MEM-02, MEM-03
                group = library.get_group(values["group"])
                if group is None:
                    raise MoveRefused("Please choose one of the groups.")
                target = await run_in_threadpool(move_into_group, library.root, model.directory, group.directory)
            else:
                raise MoveRefused("Please choose where the model goes.")
        except (MoveRefused, ValueError) as exc:
            return grouping_page(request, library, model, values, 400, str(exc))
        state.add(new_group or target)
        params = after_leaving(library, old_group, target)
        page = f"/groups/{read_group_record(new_group).id}" if new_group else f"/models/{model_id}"
        return RedirectResponse(page + (f"?{urlencode(params)}" if params else ""), status_code=303)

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
        return render(request, "split.html", status_code=status_code, title=model.record.title,
                      directory=model.directory, action=f"{page}/split", base="?", back=page, split=split, by=by, stamp=seen,
                      is_model_file=is_model_file, error=error, has_details=True, parent=parent_name(model.directory),
                      cannot_dissolve=cannot_dissolve(model.directory),
                      sub_folders=any(in_sub_folder(f.name) for f in model.files))

    def splittable_or_page(request: Request, model_id: str):
        """SPL-01: the model, or the page that says why it cannot be split."""
        library, response = library_or_page(request)
        if response:
            return None, response
        model = library.get(model_id)
        if model is None or not model.directory.is_dir():
            return None, render(request, "not_found.html", status_code=404)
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
        thumbnails.prune(thumbnail_ids())  # PRV-13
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
        return render(request, "sort.html", status_code=status_code, library=library, key=key, view=view, error=error,
                      messages=messages, total=len(keys), position=keys.index(key) + 1 if key else 0,
                      chosen=view.preselected if view and chosen is None else chosen, losses=losses)

    @app.get("/sort")
    def sort_get(request: Request, at: str = "", after: str = ""):
        library, response = library_or_page(request)
        if response:
            return response
        keys = list(questions_of(library))
        if at and at not in keys:
            return render(request, "not_found.html", status_code=404)
        try:
            return sort_page(request, library, at or next((k for k in keys if order(k) > order(after) or not after), None))
        except OSError:  # gone since the library was read
            state.rescan()
            return RedirectResponse("/", status_code=303)

    @app.post("/sort")
    async def sort_post(request: Request):
        """CLN-03, CLN-04, CLN-07: carries out the answer, or shows first what it splits or loses."""
        library, response = library_or_page(request)
        if response:
            return response
        form = await request.form()
        key, what, stamp = (str(form.get(name, "")) for name in ("path", "answer", "stamp"))
        questions = questions_of(library)
        if key not in questions:
            return render(request, "not_found.html", status_code=404)
        try:
            view = look(library.root, questions[key])
            if what not in view.answers:
                return sort_page(request, library, key, 400, "Please choose what the folder is.")
            if what == ONE and view.question.reason is Reason.MODELS:
                return RedirectResponse("/combine?" + urlencode({"path": key}), status_code=303)
            if what == SEVERAL and view.question.reason not in (Reason.KINDS, Reason.MODELS):
                return RedirectResponse("/sort/split?" + urlencode({"path": key}), status_code=303)
            if view.stamp == stamp and losses(view, what) and not form.get("confirmed"):
                return render(request, "sort_confirm.html", answer=what, key=key, view=view, lost=losses(view, what))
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
        thumbnails.prune(thumbnail_ids())  # PRV-13
        return RedirectResponse("/sort?" + urlencode({"after": key}), status_code=303)

    @app.get("/sort/confirm")
    def sort_confirm(request: Request, path: str = "", answer: str = ""):
        """CLN-07 as a page of its own, shown in a dialog over the question (SPEC-061 DLG-01)."""
        library, response = library_or_page(request)
        if response:
            return response
        question = questions_of(library).get(path)
        try:
            view = look(library.root, question) if question else None
            if view and answer in view.answers and (lost := losses(view, answer)):
                return render(request, "sort_confirm.html", answer=answer, key=path, view=view, lost=lost)
        except OSError:
            pass
        return render(request, "not_found.html", status_code=404)

    @app.post("/sort/reveal")
    async def sort_reveal(request: Request):
        library, response = library_or_page(request)
        if response:
            return response
        key = str((await request.form()).get("path", ""))
        question = questions_of(library).get(key)
        if question is None:
            return render(request, "not_found.html", status_code=404)
        try:
            opener.reveal(question.path)
        except OSError as exc:
            state.fix_messages = [("warning", f"{key} could not be opened in the file manager: {exc.strerror or exc}")]
        return RedirectResponse("/sort?" + urlencode({"at": key}), status_code=303)

    def folder_to_split(request: Request, key: str):
        """CLN-03: an unclear folder with files of its own that may hold several models, or the page to show."""
        library, response = library_or_page(request)
        if response:
            return None, response
        question = questions_of(library).get(key)
        try:
            if question and question.reason not in (Reason.KINDS, Reason.MODELS) and SEVERAL in look(library.root, question).answers:
                return question.path, None
        except OSError:
            pass
        return None, render(request, "not_found.html", status_code=404)

    def folder_split_page(request: Request, key: str, folder: Path, split: Split, by: str, seen: str,
                          status_code: int = 200, error: str | None = None):
        return render(request, "split.html", status_code=status_code, split=split, by=by, stamp=seen, error=error,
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
        thumbnails.prune(thumbnail_ids())  # PRV-13
        category = [("notice", f"{folder.name} is a category with separate models now.")]
        state.fix_messages = [*(category if split.result == SEPARATE else dissolved(folder, split, outcome)),
                              *split_messages(split, outcome)]
        return RedirectResponse("/sort?" + urlencode({"after": key}), status_code=303)

    # --- combining models into one (SPEC-050 CLN-12, CLN-13) ------------------------------------------

    def level_to_combine(library, path) -> Path | None:
        """CLN-13: the folder of a category level that holds nothing but models, at least two; None for others."""
        wanted = [name.strip().casefold() for name in path]
        level = next((lv for lv in library.category_tree().levels() if [n.casefold() for n in lv.path] == wanted), None)
        if level is None or level.children or level.direct < 2:
            return None
        try:
            folder = level_folder(library.root, level.path)
            inner = [m for m in library.models if m.directory.parent == folder]
            if len(inner) == level.direct and combinable(folder) and not any(
                    folder in q.path.parents for q in library.questions):
                return folder
        except (OSError, RenameRefused):
            pass
        return None

    def to_combine(request: Request, key: str):
        """(library, folder, asked, None) or the page to show instead."""
        library, response = library_or_page(request)
        if response:
            return None, None, False, response
        question = questions_of(library).get(key)
        if question and question.reason is Reason.MODELS:
            return library, question.path, True, None
        folder = level_to_combine(library, key.split("/")) if key else None
        if folder is None:
            return None, None, False, render(request, "not_found.html", status_code=404)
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
        return render(request, "combine.html", status_code=status_code, key=key, proposal=proposal,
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
        thumbnails.prune(thumbnail_ids())  # PRV-13
        if not asked:
            return RedirectResponse(f"/models/{record.id}", status_code=303)
        state.fix_messages = [("notice", f"{record.title} is one model now.")]
        return RedirectResponse("/sort?" + urlencode({"after": key}), status_code=303)

    async def change_category(request: Request, entry, old_group=None):
        """SPEC-048 DEP-16, DEP-19: move a model or a group (with its members, GRP-17) to the typed path; the
        answer gives the new path and the page to show, or the reason it was refused."""
        library = state.library()
        form = await request.form()
        new_path = str(form.get("new_path", ""))
        if old_group and stays(library.root, new_path, old_group.directory):  # Q-302: still in its group
            return JSONResponse({"path": entry.location, "url": entry.url})
        try:
            target = await run_in_threadpool(move_model, library.root, entry.directory, new_path)
        except MoveRefused as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)
        state.add(target)
        params = after_leaving(library, old_group, target)
        moved = state.library().get_group(entry.record.id) if entry.is_group else state.library().get(entry.record.id)
        url = entry.url + (f"?{urlencode(params)}" if params else "")
        return JSONResponse({"path": moved.location if moved else "", "url": url})

    @app.post("/models/{model_id}/category")
    async def model_category_post(request: Request, model_id: str):
        library, response = library_or_page(request)
        if response:
            return JSONResponse({"error": "The library is not available."}, status_code=503)
        model = library.get(model_id)
        if model is None:
            return JSONResponse({"error": "The model no longer exists. Please rescan the library."}, status_code=404)
        return await change_category(request, model, library.get_group(model.group) if model.group else None)

    @app.post("/groups/{group_id}/category")
    async def group_category_post(request: Request, group_id: str):
        library, response = library_or_page(request)
        if response:
            return JSONResponse({"error": "The library is not available."}, status_code=503)
        group = library.get_group(group_id)
        if group is None:
            return JSONResponse({"error": "The group no longer exists. Please rescan the library."}, status_code=404)
        return await change_category(request, group)

    # --- renaming categories (SPEC-017 CAT-06, D-6 to D-9; SPEC-001 LIB-16) ------------------

    @app.get("/categories/describe")
    def category_describe(request: Request, path: str = "", level: str = "", model: str = "", group: str = ""):
        """SPEC-048 DEP-13: what a typed path will use and create, or why it would be refused; with level (its
        folders joined with "/"), what renaming or moving that level to the path will do, in a word (DEP-15)."""
        library, response = library_or_page(request)
        if response:
            return JSONResponse({"text": "", "error": "The library is not available."}, status_code=503)
        if model or group:  # DEP-16: moving a model or a group
            entry = library.get(model) if model else library.get_group(group)
            if entry is None:
                return JSONResponse({"text": "", "error": "No longer exists"})
            member_of = library.get_group(entry.group) if model and entry.group else None
            text, error = move_status(library.root, entry.directory, path,
                                      member_of.directory if member_of else None)
            warning = {"warning": True} if text == LEAVE_GROUP else {}  # SPEC-062 TRL-11: shown in red
            return JSONResponse({"text": text, "error": error, **warning})
        if not level:
            text, error = describe_path(library.root, path)
            return JSONResponse({"text": text, "error": error})
        text, error = relocation_status(library.root, parse_levels(level), path)
        return JSONResponse({"text": text, "error": error})

    @app.post("/categories/rename")
    async def category_rename_post(request: Request):
        """SPEC-048 DEP-14: saving the panel below the result heading (DEP-08, DEP-09, DEP-10); the answer names
        the overview of the level at its new place, or the reason it was refused."""
        library, response = library_or_page(request)
        if response:
            return JSONResponse({"error": "The library is not available."}, status_code=503)
        form = await request.form()
        old_levels = category_filter(form)
        new_path = str(form.get("new_path", ""))
        try:
            old = level_folder(library.root, old_levels)
        except RenameRefused as exc:
            return JSONResponse({"error": str(exc)}, status_code=404)
        try:
            target = await run_in_threadpool(relocate_level, library.root, old_levels, parse_levels(new_path))
        except (RenameRefused, PathRefused) as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)
        if target != old:
            for card in list(library.cards):  # D-9: index updated without a full rescan; a group with its members
                if card.directory.is_relative_to(old):
                    state.add(target / card.directory.relative_to(old))
        return JSONResponse({"url": path_query(target.relative_to(library.root).parts)})  # DEP-02

    # --- keywords page (SPEC-007 KEY-05 to KEY-07) ----------------------------------

    def keywords_page(request: Request, library: Library, status_code: int = 200,
                      message: str | None = None, error: str | None = None):
        return render(request, "keywords.html", status_code=status_code, entries=keyword_list(library),
                      message=message, error=error)

    @app.get("/keywords")
    def keywords_get(request: Request):
        library, response = library_or_page(request)
        if response:
            return response
        return keywords_page(request, library)

    async def change_keyword_everywhere(request: Request, library: Library, change, done):
        """KEY-11: what was done, in how many models, and the models that could not be changed (Q-416)."""
        error = None
        try:
            report = done()  # before the change, while the library still has the other keyword
            changed = await run_in_threadpool(change)
        except ValueError as exc:
            return keywords_page(request, library, 400, error=str(exc))
        except KeywordChangeIncomplete as exc:
            changed, error = exc.changed, str(exc)
        for directory in changed:
            state.add(directory)
        message = f"{report} {plural(len(changed), 'model')}." if changed or not error else None
        return keywords_page(request, library, 500 if error else 200, message=message, error=error)

    @app.post("/keywords/rename")
    async def keywords_rename(request: Request):
        library, response = library_or_page(request)
        if response:
            return response
        form = await request.form()
        old, new = str(form.get("old", "")), str(form.get("new", ""))
        return await change_keyword_everywhere(
            request, library, lambda: rename_keyword(library, old, new),
            lambda: f"Renamed “{old}” to “{new_name(library, old, new)}” in")

    @app.post("/keywords/remove")
    async def keywords_remove(request: Request):
        """SPEC-007 KEY-10; the confirmation is asked on the page (confirm.js)."""
        library, response = library_or_page(request)
        if response:
            return response
        form = await request.form()
        name = " ".join(str(form.get("name", "")).split())
        return await change_keyword_everywhere(request, library, lambda: remove_keyword(library, name),
                                               lambda: f"Removed “{name}” from")

    # --- path picker and validation (SET-07, SET-09 to SET-14, ADR-0002) ------------------

    @app.get("/api/picker")
    def picker_listing(kind: str = "directory", path: str = "", hidden: str = "0"):
        try:
            picker_kind = PickerKind(kind)
        except ValueError:
            return JSONResponse({"error": f"unknown kind {kind!r}"}, status_code=400)
        listing = picker.list_entries(Path(path) if path.strip() else None, picker_kind, show_hidden=hidden == "1")
        return JSONResponse(asdict(listing))

    @app.post("/api/picker/folder")
    async def picker_new_folder(request: Request):
        """SET-18: create a new folder inside the shown directory."""
        form = await request.form()
        parent = Path(str(form.get("path", "")))
        try:
            name = sanitize_name(str(form.get("name", "")))
        except ValueError:
            return JSONResponse({"error": "Please enter a folder name."}, status_code=400)
        if not parent.is_dir():
            return JSONResponse({"error": f"{parent} is not a folder."}, status_code=400)
        target = parent / name
        try:
            target.mkdir()
        except FileExistsError:
            return JSONResponse({"error": f"{target} already exists."}, status_code=409)
        except OSError as exc:
            return JSONResponse({"error": f"{target} cannot be created: {exc.strerror or exc}"}, status_code=400)
        return {"path": str(target)}

    @app.post("/library/create")
    def library_create(request: Request):
        """SET-19: explicit creation of the configured library directory when it is missing."""
        try:
            root = state.library_root()
        except SettingsError:
            return RedirectResponse("/settings", status_code=303)
        if root and not state.library_override and not root.exists():
            try:
                create_library_root(root)
            except OSError as exc:
                return render(request, "library_missing.html", status_code=400, root=root, can_create=False,
                              to_create=[], error=str(exc.strerror or exc))
        return RedirectResponse("/", status_code=303)

    @app.get("/api/validate")
    def validate(field: str, path: str = ""):
        value = folder_path(path)
        if field == "library_root":
            error = validate_library_root(value) if value else None
            return {"error": error, "notice": None if error else library_root_notice(value)}
        return JSONResponse({"error": f"unknown field {field!r}"}, status_code=400)

    # --- health --------------------------------------------------------------------------

    @app.post("/api/window/front")
    def window_front():
        """SPEC-039 WIN-02: a second start asks this instance to bring its window to the front. The answer says
        whether there is a window that has loaded its page (decisions for 10b)."""
        front = app.state.window_front
        shown = bool(front()) if front is not None else False
        return JSONResponse({"window": shown}, headers={"Cache-Control": "no-store"})

    @app.get("/api/health")
    def health():
        return JSONResponse({"app": "3dbutler", "version": __version__, "instance": instance},
                            headers={"Cache-Control": "no-store"})

    return app
