"""The settings, the first start and choosing folders (specs/areas/settings.md)."""

from dataclasses import asdict, replace
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, PlainTextResponse, RedirectResponse
from starlette.concurrency import run_in_threadpool

from .. import first_start, sample
from ..launchers import LauncherError
from ..library import LibraryNotFound
from ..naming import sanitize_name
from ..picker import PickerKind
from ..settings import (
    APPEARANCES,
    DAMAGED_FILE,
    SETTINGS_FILE,
    Settings,
    SettingsError,
    create_library_root,
    folder_path,
    library_root_notice,
    remove_created,
    save_settings,
    validate_library_root,
)
from .addresses import local_target
from .context import Web, WebDep

router = APIRouter()


def settings_page(web: Web, request: Request, status_code: int = 200, **extra):
    error = None
    try:
        settings = web.state.settings()
    except SettingsError as exc:
        settings = Settings(None)
        error = (f"{exc} Please choose the library folder again; everything else is reset. When you save, "
                 f"the present file is kept as {DAMAGED_FILE}.")  # SET-21
    library = None
    if not error:
        try:
            library = web.state.library() if web.state.library_root() else None
        except (LibraryNotFound, SettingsError, OSError):
            pass
    if library:
        extra["messages"], web.state.fix_messages = web.state.fix_messages, []
    values = {"error": error, "library_root": settings.library_root or "", "chosen": settings.appearance,
              "cursor_choice": settings.system_cursor} | extra
    return web.render(request, "settings.html", status_code=status_code, library=library,
                      override=web.state.library_override, launcher=web.app.state.launchers, packaged=web.packaged, **values)


def first_start_page(web: Web, request: Request, status_code: int = 200, library_root: str = "", kind: str = "",
                     error: str | None = None):
    """SET-29, SET-45: the welcome or, once the kind is chosen, the folder, in front of a picture of the overview."""
    return web.render(request, "first_start.html", status_code=status_code, library_root=library_root, kind=kind,
                      choices=first_start.CHOICES, sample=sample, error=error)


def nothing_chosen(web: Web) -> bool:
    """SET-05: the first start is not done yet; a damaged settings file is no first start (SET-21)."""
    try:
        return web.state.library_root() is None
    except SettingsError:
        return False


@router.get("/setup")
def setup(request: Request, web: WebDep, kind: str = ""):
    """SET-05: only as long as no library folder is chosen."""
    try:
        if web.state.library_root() is not None:
            return RedirectResponse("/", status_code=303)
    except SettingsError:
        return RedirectResponse("/settings", status_code=303)
    return first_start_page(web, request, kind=kind)


@router.get("/settings")
def settings_get(request: Request, web: WebDep):
    if nothing_chosen(web):
        return RedirectResponse("/setup", status_code=303)
    return settings_page(web, request)


@router.post("/settings")
async def settings_post(request: Request, web: WebDep):
    form = await request.form()
    root_text = str(form.get("library_root", "")).strip()
    root = folder_path(root_text)
    try:
        current = web.state.settings()
    except SettingsError:
        current = Settings(None)
    choosing, kind = nothing_chosen(web), str(form.get("kind", ""))
    chosen = str(form.get("appearance") or current.appearance)  # APR-01: absent on first start
    forced = "on" in form.getlist("system_cursor") if "system_cursor" in form else current.system_cursor  # INE-15

    def refused(error: str):
        if choosing:  # SET-33
            return first_start_page(web, request, status_code=400, library_root=root_text, kind=kind, error=error)
        return settings_page(web, request, status_code=400, error=error, library_root=root_text,
                             chosen=chosen if chosen in APPEARANCES else current.appearance,
                             cursor_choice=forced)

    if chosen not in APPEARANCES:
        return refused(f"Unknown appearance {chosen!r}.")
    if choosing and kind not in first_start.CHOICES:  # SET-35
        return refused("Please choose what kind of folder it is.")
    error = validate_library_root(root)
    if not error and choosing:
        error = await run_in_threadpool(first_start.misfit, root, kind)
    if error:
        return refused(error)
    created = []
    if not root.exists():
        try:
            created = create_library_root(root)  # SET-15
        except OSError as exc:  # SET-17
            return refused(f"The folder {root} cannot be created: {exc.strerror or exc}")
    first = not (web.state.config_dir / SETTINGS_FILE).exists() and not web.state.library_override  # GDE-01
    try:
        save_settings(web.state.config_dir, replace(
            current, library_root=root, appearance=chosen, system_cursor=forced,
            guide_seen=current.guide_seen and not first,
            page_guide_seen=current.page_guide_seen and not first,  # NEW-02
            sample_due=choosing and kind == first_start.NEW or current.sample_due and root == current.library_root))  # SET-42
    except OSError as exc:  # SET-20
        remove_created(created)
        return refused(f"The settings could not be saved: {exc.strerror or exc}")
    if not web.state.library_override:
        web.app.state.library_root = root
    if choosing:  # SET-38, SET-39
        return RedirectResponse(f"/?start={'import' if kind == first_start.NEW else 'adopt'}", status_code=303)
    target = local_target(str(form.get("next", ""))) if root == current.library_root else "/"  # DLG-04
    return RedirectResponse(target, status_code=303)


@router.post("/settings/launcher")
async def settings_launcher(request: Request, web: WebDep):
    """LCH-06: create or remove the launcher of this system; not in the downloaded
    application."""
    if web.packaged:
        return PlainTextResponse("Not found", status_code=404)
    action = str((await request.form()).get("action", ""))
    launchers = web.app.state.launchers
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
    return settings_page(web, request, status_code=400, launcher_error=error)


@router.get("/api/picker")
def picker_listing(web: WebDep, kind: str = "directory", path: str = "", hidden: str = "0"):
    try:
        picker_kind = PickerKind(kind)
    except ValueError:
        return JSONResponse({"error": f"unknown kind {kind!r}"}, status_code=400)
    listing = web.picker.list_entries(Path(path) if path.strip() else None, picker_kind, show_hidden=hidden == "1")
    return JSONResponse(asdict(listing))


@router.post("/api/picker/folder")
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


@router.post("/library/create")
def library_create(request: Request, web: WebDep):
    """SET-19: explicit creation of the configured library directory when it is missing."""
    try:
        root = web.state.library_root()
    except SettingsError:
        return RedirectResponse("/settings", status_code=303)
    if root and not web.state.library_override and not root.exists():
        try:
            create_library_root(root)
        except OSError as exc:
            return web.render(request, "library_missing.html", status_code=400, root=root, can_create=False,
                              to_create=[], error=str(exc.strerror or exc))
    return RedirectResponse("/", status_code=303)


@router.get("/api/validate")
def validate(field: str, path: str = "", kind: str = ""):
    value = folder_path(path)
    if field == "library_root":
        error = validate_library_root(value) if value else None
        if value and not error and kind in first_start.CHOICES:  # SET-41
            error = first_start.misfit(value, kind)
        return {"error": error, "notice": None if error else library_root_notice(value)}
    return JSONResponse({"error": f"unknown field {field!r}"}, status_code=400)
