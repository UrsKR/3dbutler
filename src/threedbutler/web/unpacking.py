"""Unpacking archives next to models, and those of a model or group (specs/areas/sorting.md)."""

from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlencode

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse
from starlette.concurrency import run_in_threadpool

from ..archive_folders import (
    NothingChosen,
    delete_archives,
    free_room,
    new_folders,
    stamp,
    unpack_beside,
)
from ..deleting import DeleteFailed, delete_file
from ..groups import forget_member
from ..library import Library, LibraryNotFound
from ..settings import SettingsError
from ..sorting import AnswerRefused, FolderChanged
from ..text import inner_path, listed
from ..zipfiles import look_into
from .addresses import local_target
from .context import EntryDep, LibraryDep, Web, WebDep
from .folder_problems import back_to_problems, ignored_text, problem_label

router = APIRouter()


@dataclass
class Place:
    """Where the archives are, and what becomes of them."""

    paths: list[Path]
    becomes: str  # "model", "part" or "member"
    title: str  # of the folder, model or group they are unpacked in
    action: str
    back: str


def unpack_page(web: Web, request: Request, place: Place, status_code: int = 200, error: str | None = None,
                ticked: list[str] | None = None, delete: bool = False):
    archives = [look_into(path) for path in place.paths]
    try:
        if not archives or not all(a.can_be_unpacked for a in archives):
            return web.render(request, "not_found.html", status_code=404)
        return web.render(request, "unpack.html", status_code=status_code, archives=archives, folders=new_folders(archives),
                          stamp=stamp(archives), free=free_room(place.paths[0].parent), error=error, delete=delete,
                          ticked=[a.name for a in archives] if ticked is None else ticked,
                          becomes=place.becomes, title=place.title, action=place.action, back=place.back)
    except OSError:  # gone since the library was read
        return web.render(request, "not_found.html", status_code=404)


async def unpack_at(web: Web, request: Request, library: Library, place: Place):
    """The archives and new folders, or the page that says why nothing was unpacked."""
    form = await request.form()
    ticked = [str(name) for name in form.getlist("archive")] if len(place.paths) > 1 else [p.name for p in place.paths]
    label = library.adoption_label if place.becomes == "member" else None
    ignore = place.becomes == "model" and not form.get("delete")  # ZIP-21
    try:
        return await run_in_threadpool(unpack_beside, library.root, place.paths, ticked, str(form.get("stamp", "")), label,
                                       ignore), None
    except FolderChanged as exc:
        return None, unpack_page(web, request, place, 409, str(exc))
    except AnswerRefused as exc:
        return None, unpack_page(web, request, place, 400 if isinstance(exc, NothingChosen) else 409, str(exc), ticked,
                                 bool(form.get("delete")))


def rescan(web: Web, new: list[Path]) -> None:
    try:
        web.state.rescan(adopt=True, within=new)
        web.prune_thumbnails()
    except (LibraryNotFound, SettingsError, OSError):
        pass


# --- next to models (ZIP-19) --------------------------------------------------------------------------------

def beside_models(web: Web, request: Request, library: Library) -> Place | None:
    key = request.query_params.get("path", "")
    problem = next((p for p in library.problems if p.to_unpack and inner_path(p.path, library.root) == key), None)
    if problem is None:
        return None
    where = problem_label(library, problem)
    return Place([problem.path / name for name in problem.to_unpack], "model", where, "/unpack?" + urlencode({"path": key}),
                 "/?problems=1#problems")


@router.get("/unpack")
def unpack_get(request: Request, web: WebDep, library: LibraryDep):
    place = beside_models(web, request, library)
    return unpack_page(web, request, place) if place else web.render(request, "not_found.html", status_code=404)


@router.post("/unpack")
async def unpack_post(request: Request, web: WebDep, library: LibraryDep):
    place = beside_models(web, request, library)
    if place is None:
        return web.render(request, "not_found.html", status_code=404)
    form = await request.form()
    done, refused = await unpack_at(web, request, library, place)
    if refused:
        return refused
    archives, new = done
    left = await run_in_threadpool(delete_archives, archives) if form.get("delete") else []
    rescan(web, new)
    web.state.fix_messages = [("notice", f"Unpacked {listed([a.name for a in archives])}."
                                + ("" if form.get("delete") else f" {ignored_text(len(archives))}")), *(("warning", text) for text in left)]
    return back_to_problems(local_target(str(form.get("next", ""))), "rescanned=1&")


# --- of a model or group (ZIP-20) ---------------------------------------------------------------------------

def of_entry(request: Request, entry) -> tuple[Place, object, str] | None:
    """Also the model or group that the archive belongs to, and its name in there: the page of a group shows the files
    of its members, too."""
    name = request.query_params.get("name", "")
    if name not in {f.name for f in entry.all_files if f.name.lower().endswith(".zip")}:
        return None
    path, owner, inner = entry.directory / name, entry, name
    if entry.is_group and "/" in name:
        folder, inner = name.split("/", 1)
        owner = next(m for m in entry.member_models if m.directory.name == folder)
    becomes = "member" if owner.is_group else "part"
    if becomes == "member" and look_into(path).flaw is not None:
        return None
    return Place([path], becomes, owner.title, f"{entry.url}/unpack?" + urlencode({"name": name}), entry.url), owner, inner


@router.get("/models/{entry_id}/unpack")
@router.get("/groups/{entry_id}/unpack")
def unpack_file_get(request: Request, web: WebDep, entry: EntryDep):
    found = of_entry(request, entry)
    return unpack_page(web, request, found[0]) if found else web.render(request, "not_found.html", status_code=404)


@router.post("/models/{entry_id}/unpack")
@router.post("/groups/{entry_id}/unpack")
async def unpack_file_post(request: Request, web: WebDep, library: LibraryDep, entry: EntryDep):
    found = of_entry(request, entry)
    if found is None:
        return web.render(request, "not_found.html", status_code=404)
    place, owner, inner = found
    form = await request.form()
    done, refused = await unpack_at(web, request, library, place)
    if refused:
        return refused
    archives, new = done
    messages = [("notice", f"Unpacked {archives[0].name} into the new folder {new[0].name}.")]
    if form.get("delete"):
        try:
            await run_in_threadpool(delete_file, owner.directory, inner)
            if not owner.is_group and (group := library.group_of(owner)):
                forget_member(group.directory, owner.directory.name, inner)  # MEM-07
        except DeleteFailed as exc:
            messages.append(("warning", str(exc).removesuffix(" Nothing was changed.")))
    rescan(web, new)
    web.state.fix_messages = messages
    return RedirectResponse(local_target(str(form.get("next") or entry.url)), status_code=303)
