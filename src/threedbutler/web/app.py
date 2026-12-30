"""The web interface of 3D Butler (FastAPI, pages rendered on the server, htmx).

create_app puts it together: the shared parts (context.py), the templates and the routes, which are in one file
per area, named like the specs in specs/areas.
"""

import secrets
from pathlib import Path
from urllib.parse import urlparse

from fastapi import Depends, FastAPI, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.responses import PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .. import __version__
from ..category_paths import describe_path
from ..creators import OWN_CREATION, is_own_creation
from ..filetypes import model_types_text
from ..launchers import Launchers
from ..licenses import SUGGESTIONS as LICENSE_SUGGESTIONS
from ..licenses import foundry_initial
from ..licenses import recognise as recognise_license
from ..picker import BrowserPicker, PathPicker
from ..preview import ThumbnailCache, automatic_order_text, preview_types_text
from ..settings import SettingsError, default_cache_dir
from ..sorting import GROUP, ONE, SEVERAL
from ..system import Opener, SystemOpener
from ..text import filesize, inner_path, plural
from . import (
    adding,
    adding_folder,
    adding_list,
    application,
    categories,
    combining,
    deleting,
    details,
    edit_files,
    fields,
    files,
    folder_problems,
    grouping,
    groups,
    guidance,
    keywords,
    overview,
    previews,
    settings,
    sorting,
    splitting,
    tidying,
    unpacking,
)
from .addresses import path_query
from .context import PageInstead, Web
from .formats import WEB_DIR, card_count, day, number_of, static_url, timestamp
from .icons import FOR_SCRIPTS, icon, picture_icon
from .overview import VIEW_COOKIE  # noqa: F401 (tests import it from here)
from .state import AppState

LOCAL_HOSTS = {"127.0.0.1", "localhost", "[::1]"}
OTHER_WEBSITES = {"cross-site", "same-site"}  # RUN-11: Sec-Fetch-Site; the second is another port of this computer
NOT_EMBEDDED = {"Content-Security-Policy": "frame-ancestors 'none'", "X-Frame-Options": "DENY"}  # RUN-13
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
FORM_ENTRIES = 20_000  # files or folders (ADD-61)

# The first route that fits an address answers it: "/models/new" (adding) comes before "/models/{model_id}" (details).
AREAS = (overview, folder_problems, settings, guidance, application, categories, grouping, keywords,
         adding, adding_folder, adding_list, groups, details, previews, files, edit_files, fields,
         tidying, deleting, splitting, sorting, combining, unpacking)


def create_app(config_dir: Path, library_override: Path | None = None,
               picker: PathPicker | None = None, opener: Opener | None = None,
               cache_dir: Path | None = None, launchers: Launchers | None = None,
               packaged: bool = False) -> FastAPI:
    app = FastAPI(title="3D Butler", docs_url=None, redoc_url=None, openapi_url=None,
                  dependencies=[Depends(_large_forms)])
    cache_dir = cache_dir or default_cache_dir()
    state = AppState(config_dir, library_override, cache_dir)
    web = Web(
        app=app, state=state, templates=Jinja2Templates(directory=WEB_DIR / "templates"),
        thumbnails=ThumbnailCache(cache_dir),
        picker=picker or BrowserPicker(),  # ADR-0002: the one place where the picker is chosen
        opener=opener or SystemOpener(),  # replaceable in tests
        packaged=packaged, instance=secrets.token_hex(16))
    app.state.web = web
    app.state.butler = state
    app.state.templates = web.templates
    app.state.launchers = launchers or Launchers()  # LCH-06, NFR-04: platform layer, replaceable in tests
    app.state.quit = None  # LCH-08: set by the server that runs this app (cli.AppServer)
    app.state.window_front = None  # WIN-02: set while the app is shown in its own window (cli.run_window)
    app.state.packaged = packaged
    try:
        app.state.library_root = state.library_root()
    except SettingsError:
        app.state.library_root = library_override

    _fill_templates(web)
    app.mount("/static", StaticFiles(directory=WEB_DIR / "static"), name="static")
    for area in AREAS:
        app.include_router(area.router)
    app.add_exception_handler(404, _unknown_address)
    app.add_exception_handler(PageInstead, _page_instead)
    app.middleware("http")(_local_only)
    return app


def _fill_templates(web: Web) -> None:
    """What the templates can use everywhere."""
    env = web.templates.env
    env.filters.update({
        "filesize": filesize, "timestamp": timestamp, "day": day,
        "plural": plural,  # NFR-11
        "inner_path": inner_path,  # NFR-13
        "path_query": path_query,  # DEP-05
        "license_info": recognise_license,  # LCS-01
        "foundry_initial": foundry_initial,  # LCS-12
    })
    env.tests["own_creation"] = is_own_creation  # OWN-01
    env.globals.update({
        "icon": icon, "picture_icon": picture_icon, "script_icons": FOR_SCRIPTS,  # ICO-01
        "version": __version__, "instance": web.instance, "static": static_url,
        "describe_path": lambda text: describe_path(web.state.library().root, text),  # DEP-13
        "thumbnail": lambda entry: previews.thumbnail(web, entry),
        "picture_url": lambda entry, file: previews.picture_url(web, entry, file),
        "card_count": card_count, "number_of": number_of,
        "first_import": lambda: overview.sample_due(web),  # SET-38
        "own_creation": OWN_CREATION,  # INE-06, OWN-03
        "license_suggestions": LICENSE_SUGGESTIONS,  # INE-06
        "model_types": model_types_text(), "preview_types": preview_types_text(),
        "automatic_order": automatic_order_text(),  # PRV-05: texts follow the registry
        "answer_names": {ONE: "One model", SEVERAL: "Several unrelated models",
                         GROUP: "A group of related models"},  # CLN-03, DLG-39: the same everywhere
        "liveness_interval": 5000,  # LCH-14: milliseconds between checks
        "problem_label": folder_problems.problem_label, "create_label": folder_problems.create_label,
        "create_confirmation": folder_problems.create_confirmation, "empty_folders": folder_problems.empty_folders,
        "ignore_confirmation": folder_problems.ignore_confirmation,
        "delete_all_confirmation": folder_problems.delete_all_confirmation,
    })


async def _large_forms(request: Request) -> None:
    """ADD-61: reads a form for the route, which gets it with request.form(). By itself, the framework refuses more than
    1,000 entries. A folder in a list has two fields, and there are some others."""
    if request.method not in SAFE_METHODS:
        await request.form(max_files=FORM_ENTRIES, max_fields=2 * FORM_ENTRIES + 100)


async def _unknown_address(request: Request, exc):
    """GDE-18: the same page as for a model or group that is gone."""
    if request.url.path.startswith(("/api/", "/static/")):
        return await http_exception_handler(request, exc)
    return request.app.state.web.render(request, "not_found.html", status_code=404)


async def _page_instead(request: Request, exc: PageInstead):
    return exc.response


async def _local_only(request: Request, call_next):
    """RUN-02, RUN-11, RUN-13: answers only the user and the pages of 3D Butler; no answer can be embedded elsewhere."""
    response = _refusal(request) or await call_next(request)
    if response.status_code == 303 and request.method not in SAFE_METHODS and request.headers.get("x-dialog"):
        # DLG-03: page-dialog.js decides; following the redirect would use up the messages of the next page
        response = Response(status_code=204, headers={"X-Location": response.headers["location"]})
    response.headers.update(NOT_EMBEDDED)
    return response


def _refusal(request: Request) -> Response | None:
    """Foreign Host headers (DNS rebinding), requests from other websites (RUN-11) and cross-site writes (CSRF)."""
    host = request.headers.get("host", "")
    if _host_name(host) not in LOCAL_HOSTS:
        return PlainTextResponse("3D Butler only answers requests for 127.0.0.1.", status_code=400)
    if request.headers.get("sec-fetch-site") in OTHER_WEBSITES:
        web = request.app.state.web
        return web.templates.TemplateResponse(request, "refused.html", {"appearance": web.appearance()}, status_code=403)
    origin = request.headers.get("origin")
    if request.method not in SAFE_METHODS and origin and urlparse(origin).netloc != host:
        return PlainTextResponse("Cross-site request refused.", status_code=403)
    return None


def _host_name(host_header: str) -> str:
    if host_header.startswith("["):
        return host_header.split("]")[0] + "]"
    return host_header.rsplit(":", 1)[0]
