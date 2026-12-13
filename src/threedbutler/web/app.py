"""Web user interface (FastAPI, server-rendered with htmx).

Step 1: overview (SPEC-005), settings and first start (SPEC-011), import dialog
(SPEC-004), minimal details page (OVR-03), local-only protection (NFR-07, ADR-0001).
"""

import threading
from pathlib import Path
from urllib.parse import urlencode, urlparse

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.concurrency import run_in_threadpool

from .. import __version__
from ..importer import UploadedFile, import_model
from ..library import Library, LibraryNotFound
from ..settings import (
    Settings,
    SettingsError,
    load_settings,
    save_settings,
    validate_library_root,
    validate_slicer_path,
)
from ..sidecar import read_sidecar

WEB_DIR = Path(__file__).parent
LOCAL_HOSTS = {"127.0.0.1", "localhost", "[::1]"}
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
SORT_OPTIONS = [("title", "Title"), ("added", "Date added"), ("modified", "Date modified")]


def filesize(size: int) -> str:
    for unit in ("bytes", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{size} {unit}" if unit == "bytes" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} GB"


class AppState:
    """Settings and the in-memory library index of the running application."""

    def __init__(self, config_dir: Path, library_override: Path | None):
        self.config_dir = config_dir
        self.library_override = library_override
        self._library: Library | None = None
        self._lock = threading.Lock()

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
            return self._library

    def rescan(self) -> None:
        with self._lock:
            if self._library is not None:
                self._library.refresh()


def _host_name(host_header: str) -> str:
    if host_header.startswith("["):
        return host_header.split("]")[0] + "]"
    return host_header.rsplit(":", 1)[0]


def create_app(config_dir: Path, library_override: Path | None = None) -> FastAPI:
    app = FastAPI(title="3DButler", docs_url=None, redoc_url=None, openapi_url=None)
    state = AppState(config_dir, library_override)
    app.state.butler = state
    try:
        app.state.library_root = state.library_root()
    except SettingsError:
        app.state.library_root = library_override

    templates = Jinja2Templates(directory=WEB_DIR / "templates")
    templates.env.filters["filesize"] = filesize
    templates.env.globals["version"] = __version__
    app.mount("/static", StaticFiles(directory=WEB_DIR / "static"), name="static")

    def render(request: Request, name: str, status_code: int = 200, **context):
        return templates.TemplateResponse(request, name, context, status_code=status_code)

    @app.middleware("http")
    async def local_only(request: Request, call_next):
        """Reject foreign Host headers (DNS rebinding) and cross-site writes (CSRF)."""
        host = request.headers.get("host", "")
        if _host_name(host) not in LOCAL_HOSTS:
            return PlainTextResponse("3DButler only answers requests for 127.0.0.1.", status_code=400)
        if request.method not in SAFE_METHODS:
            origin = request.headers.get("origin")
            if origin and urlparse(origin).netloc != host:
                return PlainTextResponse("Cross-site request refused.", status_code=403)
            if request.headers.get("sec-fetch-site") == "cross-site":
                return PlainTextResponse("Cross-site request refused.", status_code=403)
        return await call_next(request)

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
            return None, render(request, "library_missing.html", status_code=503, root=error.root)

    # --- overview ------------------------------------------------------------------------

    @app.get("/")
    def overview(request: Request):
        library, response = library_or_page(request)
        if response:
            return response
        params = request.query_params
        text = params.get("q", "")
        keywords = [k for k in params.getlist("kw") if k.strip()]
        category = params.get("cat") or None
        subcategory = params.get("sub") or None
        sort = params.get("sort", "title")
        models = library.search(text=text, keywords=keywords, category=category,
                                subcategory=subcategory, sort=sort)

        def link(**changes) -> str:
            query = {"q": text, "cat": category, "sub": subcategory, "kw": keywords, "sort": sort}
            query.update(changes)
            pairs = [(k, v) for k, value in query.items()
                     for v in (value if isinstance(value, list) else [value])
                     if v and not (k == "sort" and v == "title")]
            return "/?" + urlencode(pairs) if pairs else "/"

        context = {
            "models": models, "library": library, "text": text, "keywords": keywords,
            "category": category, "subcategory": subcategory, "sort": sort,
            "sort_options": SORT_OPTIONS, "link": link, "tree": library.category_tree(),
            "keyword_counts": library.keyword_counts(),
            "selected_keywords": {k.casefold() for k in keywords},
        }
        if request.headers.get("hx-request"):
            return render(request, "_results.html", **context)
        return render(request, "overview.html", **context)

    @app.post("/rescan")
    def rescan(request: Request):
        state.rescan()
        return RedirectResponse("/", status_code=303)

    # --- settings ------------------------------------------------------------------------

    def settings_page(request: Request, first_start: bool):
        error = None
        try:
            settings = state.settings()
        except SettingsError as exc:
            settings, error = Settings(None, None), f"The settings file could not be read: {exc}"
        return render(request, "settings.html", first_start=first_start, error=error,
                      library_root=settings.library_root or "", slicer_path=settings.slicer_path or "",
                      override=state.library_override)

    @app.get("/setup")
    def setup(request: Request):
        return settings_page(request, first_start=True)

    @app.get("/settings")
    def settings_get(request: Request):
        return settings_page(request, first_start=False)

    @app.post("/settings")
    async def settings_post(request: Request):
        form = await request.form()
        root_text = str(form.get("library_root", "")).strip()
        slicer_text = str(form.get("slicer_path", "")).strip()
        root = Path(root_text).expanduser() if root_text else None
        slicer = Path(slicer_text).expanduser() if slicer_text else None
        error = validate_library_root(root) or validate_slicer_path(slicer)
        if error:
            return render(request, "settings.html", status_code=400, first_start=False, error=error,
                          library_root=root_text, slicer_path=slicer_text, override=state.library_override)
        try:
            port = state.settings().port
        except SettingsError:
            port = Settings(None, None).port
        save_settings(state.config_dir, Settings(root, slicer, port))
        if not state.library_override:
            app.state.library_root = root
        return RedirectResponse("/", status_code=303)

    # --- import dialog -------------------------------------------------------------------

    def new_model_page(request: Request, library: Library, status_code: int = 200, error=None, values=None):
        tree = library.category_tree()
        subcategories = sorted({s.name for c in tree.categories for s in c.subcategories}, key=str.casefold)
        return render(request, "new_model.html", status_code=status_code, error=error, values=values or {},
                      categories=[c.name for c in tree.categories], subcategories=subcategories)

    @app.get("/models/new")
    def new_model(request: Request):
        library, response = library_or_page(request)
        if response:
            return response
        return new_model_page(request, library)

    @app.post("/models")
    async def create_model(request: Request):
        library, response = library_or_page(request)
        if response:
            return response
        form = await request.form()
        values = {k: str(form.get(k, "")) for k in ("title", "category", "subcategory", "keywords",
                                                    "description", "source_urls")}
        uploads = [f for f in form.getlist("files") if hasattr(f, "filename") and f.filename]
        try:
            model_dir = await run_in_threadpool(
                import_model, library.root, values["title"],
                [UploadedFile(f.filename, f.file) for f in uploads],
                category=values["category"], subcategory=values["subcategory"],
                keywords=values["keywords"].split(","), description=values["description"],
                source_urls=values["source_urls"].splitlines())
        except ValueError as error:  # includes ImportRejected
            return new_model_page(request, library, 400, str(error), values)
        finally:
            for upload in uploads:
                await upload.close()
        state.rescan()
        return RedirectResponse(f"/models/{read_sidecar(model_dir).id}", status_code=303)

    # --- details (minimal, step 1) -------------------------------------------------------

    @app.get("/models/{model_id}")
    def model_details(request: Request, model_id: str):
        library, response = library_or_page(request)
        if response:
            return response
        model = library.get(model_id)
        if model is None:
            return render(request, "not_found.html", status_code=404)
        return render(request, "model.html", model=model, keywords=library.model_keywords(model))

    # --- health --------------------------------------------------------------------------

    @app.get("/api/health")
    def health():
        return JSONResponse({"app": "3dbutler", "version": __version__})

    return app
