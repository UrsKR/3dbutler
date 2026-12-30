"""The overview and the rescan (specs/areas/overview.md)."""

from dataclasses import replace
from urllib.parse import urlencode

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse

from .. import sample
from ..filetypes import type_label
from ..first_start import has_benchy
from ..library import Library, LibraryNotFound
from ..settings import SettingsError, save_settings
from ..text import inner_path
from .addresses import category_filter, local_target, path_choices
from .combining import level_to_combine
from .context import LibraryDep, Web, WebDep
from .guidance import guide_context

router = APIRouter()

VIEWS = {"grid", "list"}
VIEW_COOKIE = "3dbutler_view"
SORT_OPTIONS = [("title", "Title"), ("added", "Date added"), ("modified", "Date modified")]


def sample_due(web: Web) -> bool:
    """SET-42: the first start with a new folder is not over yet; not for another library (RUN-07)."""
    try:
        return web.state.settings().sample_due and not web.state.library_override
    except SettingsError:
        return False


def add_sample_last(web: Web, library: Library) -> None:
    """SET-42, SET-43: the sample model of a new library, unless the user has a 3DBenchy by now."""
    try:
        save_settings(web.state.config_dir, replace(web.state.settings(), sample_due=False))  # GDE-09: only once
    except (SettingsError, OSError):
        return  # tried again the next time
    try:
        if not has_benchy(library):
            web.state.add(sample.add_sample(library.root))
    except OSError as error:  # GDE-11
        web.state.fix_messages.append(("warning", f"The sample model could not be added: {error.strerror or error}"))


@router.get("/")
def overview(request: Request, web: WebDep, library: LibraryDep):
    params = request.query_params
    start = params.get("start")
    first_import = start == "import" and sample_due(web)  # SET-38
    if not first_import and not web.state.import_running() and sample_due(web):
        with web.state.sample_lock:
            if sample_due(web):
                add_sample_last(web, library)
    at_once = "/models/import-folder" if first_import else "/adopt" if start == "adopt" and library.adoptable else None
    text = params.get("q", "")
    keywords = [k for k in params.getlist("kw") if k.strip()]
    file_types = [t.casefold() for t in params.getlist("ft") if t.strip()]
    path = category_filter(params)  # DEP-02
    fold = lambda names: tuple(n.casefold() for n in names)  # CAT-09
    selected = fold(path)
    direct = params.get("direct") == "1"  # DEP-03
    own = params.get("own") == "1"  # OWN-04
    sort = params.get("sort", "title")
    requested_view = params.get("view")
    view = requested_view if requested_view in VIEWS else request.cookies.get(VIEW_COOKIE)
    view = view if view in VIEWS else "grid"
    adopted = params.get("adopted") == "last"  # ADD-09
    models = library.search(text=text, keywords=keywords, path=path, direct=direct,
                            sort=sort, file_types=file_types, own=own,
                            ids=set(web.state.last_rescan.adopted if web.state.last_rescan else []) if adopted else None)

    def link(**changes) -> str:
        query = {"q": text, "cat": "/".join(path), "direct": "1" if direct else None, "kw": keywords,
                 "ft": file_types, "sort": sort, "own": "1" if own else None, "adopted": "last" if adopted else None}
        query.update(changes)
        pairs = [(k, v) for k, value in query.items()
                 for v in (value if isinstance(value, list) else [value])
                 if v and not (k == "sort" and v == "title")]
        return "/?" + urlencode(pairs) if pairs else "/"

    counts = library.keyword_counts(cards=True)  # KEY-05 (Q-420)
    known = {name.casefold(): name for name, _ in counts}
    gone = {k.casefold(): k for k in keywords if k.casefold() not in known}  # OVR-23: selected, but not in use any more
    type_counts = library.file_type_counts()
    type_names = {key: label for key, label, _ in type_counts}  # also "Image files" and "Other files" (FIL-02)
    filter_parts = [  # OVR-27, OVR-33: OVR-34: what the trail names, in this order, behind the search
        *({"kind": "keyword", "name": known.get(k.casefold(), k)} for k in keywords),
        *([{"kind": "creator", "name": "Own creations"}] if own else []),
        *({"kind": "type", "name": type_names.get(t, t)} for t in file_types),
        *([{"kind": "adopted", "name": "New models"}] if adopted else []),
    ]
    combine_url = None  # CLN-13: only for the whole level
    if path and not (text or keywords or file_types or own or adopted or direct) and (
            level := level_to_combine(library, path)):
        combine_url = "/combine?" + urlencode({"path": inner_path(level, library.root)}, safe="/")
    context = {
        "models": models, "library": library, "text": text, "keywords": keywords,
        "path": path, "direct": direct, "sort": sort,
        "on_path": lambda level: selected[:len(level.path)] == fold(level.path),  # DEP-02: open (Q-287)
        "is_selected": lambda level: selected == fold(level.path),
        "file_types": file_types, "file_type_counts": type_counts,
        "type_label": type_label, "view": view,
        "sort_options": SORT_OPTIONS, "link": link, "tree": library.category_tree(),
        "keyword_counts": counts, "keywords_gone": [(name, 0) for name in gone.values()],
        "without_keyword": lambda name: [k for k in keywords if k.casefold() != name.casefold()],
        "category_paths": path_choices(library),  # DEP-14 with DEP-06
        "deleted": params.get("deleted"), "forgotten": params.get("forgotten"),  # TRS-02b
        "group_removed": params.get("group_removed"),  # GRP-26
        "adopted_filter": adopted,
        "combine_url": combine_url, "filter_parts": filter_parts,
        "category_levels": [*path, "Uncategorized"] if direct else path,  # OVR-35
        "own": own, "own_count": library.own_creation_count(),  # OWN-04
        "selected_keywords": {k.casefold() for k in keywords},
        "fix_messages": web.state.fix_messages, "problems_open": params.get("problems") == "1",  # FIX-05
        "guide_due": web.guide_due("guide_seen") and not at_once,  # SET-32
        "at_once": at_once, "points_to_add": params.get("hint") == "add",  # SET-38, SET-39, SET-44
        **guide_context(library, params.get("from", "")),  # GDE-01
    }
    web.state.fix_messages = []
    # OVR-22: only a search gets the results alone; the browser must not take them for the page (Q-443)
    headers = request.headers
    part = bool(headers.get("hx-request")) and not headers.get("hx-history-restore-request")
    response = web.render(request, "_results.html" if part else "overview.html", **context)
    response.headers["Vary"] = "HX-Request, HX-History-Restore-Request"
    if part:
        response.headers["Cache-Control"] = "no-store"
    if requested_view in VIEWS:
        response.set_cookie(VIEW_COOKIE, requested_view, max_age=10 * 365 * 24 * 3600, samesite="strict")
    return response


@router.get("/adopt")
def adopt_question(request: Request, web: WebDep, library: LibraryDep):
    """SET-39, SET-48: "Adopt" is a rescan. "Not now" leads to the overview on the first start; later it only closes the
    question."""
    if not library.adoptable:
        return RedirectResponse("/", status_code=303)
    return web.render(request, "adopt.html", library=library,
                      leaves=web.guide_due("guide_seen"))


@router.post("/rescan")
async def rescan(request: Request, web: WebDep):
    """OVR-11: always the whole library; back to the page the rescan was started from."""
    form = await request.form()
    try:
        web.state.rescan(adopt=True)  # ADD-01
        web.prune_thumbnails()
    except (LibraryNotFound, SettingsError, OSError):
        pass
    target = local_target(str(form.get("next", "")))
    report = web.state.last_rescan
    if report and report.anything:  # ADD-09, GRP-26: something to report
        target += ("&" if "?" in target else "?") + "rescanned=1"
    return RedirectResponse(target, status_code=303)
