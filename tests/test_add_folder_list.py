""""Add folder" with several folders at once (specs/areas/adding.md, ADD-21, ADD-24, ADD-28, DEP-11, GRP-28)."""

import html
import plistlib
import re
import shutil

import pytest
from conftest import (
    GROUP_FILE,
    STL_BYTES,
    client_for,
    import_page,
    make_model,
    put,
    sidecar,
    snapshot,
)

from threedbutler import importer
from threedbutler.bulk_import import BulkJob, preview_bulk
from threedbutler.importer import ImportRejected
from threedbutler.library import model_files
from threedbutler.sidecar import read_sidecar

RACK = "9a1e0c6e-0000-4000-8000-000000001811"
PAGE = "/models/import-folder"
COPIED = ["lamp.stl", "images/photo.jpg", "images/raw/photo.jpg"]
PARTS = {"images/photo.jpg": "images", "images/raw/photo.jpg": "images / raw"}
LABEL = "auto-adopted"


@pytest.fixture
def downloads(tmp_path):
    base = tmp_path / "downloads"
    base.mkdir()
    return base


def rows(preview):
    return [(c.relative, c.title, c.category, c.subcategory) for c in preview.candidates]


@pytest.fixture
def kitchen(library):
    """AC-CAT-08: "Lid rack" and "Pot stand" in Home / Kitchen."""
    make_model(library, "Home/Kitchen/Lid rack", id=RACK)
    make_model(library, "Home/Kitchen/Pot stand")
    return library


@pytest.fixture
def outside(tmp_path):
    """The user's old collection, outside the library."""
    base = tmp_path / "3D Models"
    base.mkdir()
    return base


def droid7(base):
    """G-3: model files directly in the folder, and member folders."""
    group = put(base / "Toys & Gaming/Miniatures/Droid7", "droid7.3mf")
    put(group / "Core", "parts, frame.stl")
    put(group / "Fitted Torso", "frame-chest-a.stl")
    (group / "Fitted Torso" / "guide.pdf").write_bytes(b"%PDF")
    gym = put(group / "Gear Set", "gear setup.stl")
    (gym / "Printables.webloc").write_bytes(plistlib.dumps({"URL": "https://www.printables.com/model/2"}))
    return group


def shelf(base, rel="Home/Slatwall/Shelf"):
    """G-1: only member folders."""
    group = base / rel
    for name in ("4mm Hooks Spacer", "5mm Hooks Spacer", "Cloud"):
        put(group / name, "80 x 80 x 30mm.stl")
    return group


@pytest.fixture
def source(tmp_path):
    return tmp_path / "Downloads"


def import_list(web, path, names, **data):
    return web.post("/models/bulk-import", data={"path": str(path), "selected": names, **data})


def result(web):
    """The page after the import, as plain text."""
    return html.unescape(import_page(web, end="<h2>Import "))  # finished or stopped


def run(library, downloads, **kwargs):
    preview = preview_bulk(library, downloads, **kwargs)
    job = BulkJob(library, preview.candidates, label="auto-adopted")
    job.run()
    return job


def parts_of(directory):
    return {name: info.get("part_name") for name, info in read_sidecar(directory).file_info.items()}


def names_of(files):
    return [f.name for f in files]


@pytest.fixture
def lamp(tmp_path):
    folder = tmp_path / "source" / "Lamp"
    put(folder, "lamp.stl", "images/photo.jpg", "images/raw/photo.jpg", ".git/config", "docs/.DS_Store")
    return folder


def everything(root):
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*"))


def while_copying(monkeypatch, act):
    """Calls act() once, when the first file is half-way."""
    original, calls = shutil.copyfileobj, []

    def copy(stream, out, *args, **kwargs):
        original(stream, out, *args, **kwargs)
        if not calls:
            calls.append(1)
            act()

    monkeypatch.setattr(importer.shutil, "copyfileobj", copy)
    return calls


@pytest.fixture
def http(config_dir, kitchen):
    return client_for(config_dir, kitchen)


# --- the rows (ADD-21, DEP-11) ------------------------------------------------------------------------------

def test_categories_from_relative_path(library, downloads):
    """DEP-11: <source>/<category>/<subcategory>/<model>."""
    put(downloads / "hook", "model.stl")
    put(downloads / "Home/clip", "model.stl")
    put(downloads / "Home/Kitchen/Lid rack", "model.stl")
    assert rows(preview_bulk(library, downloads)) == [
        ("Home/clip", "clip", "Home", None),
        ("Home/Kitchen/Lid rack", "Lid rack", "Home", "Kitchen"),
        ("hook", "hook", None, None)]


def test_one_setting_for_all(library, downloads):
    """DEP-11 (Q-119 B): one optional setting puts all into the given category and subcategory."""
    put(downloads / "Home/Kitchen/Lid rack", "model.stl")
    put(downloads / "hook", "model.stl")
    preview = preview_bulk(library, downloads, category="Imports", subcategory="Dec")
    assert {(c.category, c.subcategory) for c in preview.candidates} == {("Imports", "Dec")}


def test_source_itself_with_model_files(library, downloads):
    """The source folder itself can be a model; it has no category."""
    (downloads / "a.stl").write_bytes(STL_BYTES)
    assert rows(preview_bulk(library, downloads)) == [(".", "downloads", None, None)]


def test_nested_are_asked_about(library, downloads):
    """CLN-10, ADD-02; deep folders are listed, too (DEP-11)."""
    put(downloads / "Home/Shelf", "model.stl")
    put(downloads / "Home/Shelf/Variant", "model.stl")
    put(downloads / "A/B/C/D/Deep", "model.stl")
    put(downloads / "ok", "model.stl")
    preview = preview_bulk(library, downloads)
    assert rows(preview) == [("A/B/C/D/Deep", "Deep", "A", "B"), ("Home/Shelf", "Shelf", "Home", None),
                             ("ok", "ok", None, None)]
    assert [c.answer for c in preview.candidates] == ["one", "", "one"] and preview.skipped == []


def test_hidden_folders_and_other_files_ignored(library, downloads):
    put(downloads / ".git/objects", "x.stl")
    other = downloads / "pdfonly"
    other.mkdir()
    (other / "a.pdf").write_bytes(b"x")  # an other file
    assert rows(preview_bulk(library, downloads)) == []


def test_list_has_whole_paths_and_no_group_rows(kitchen, tmp_path):
    """AC-ADD-20 (DEP-11, Q-292, Q-293)."""
    source = tmp_path / "source"
    put(source / "Home/Slatwall/Shelf/Hook", "hook.stl")
    put(source / "Home/Slatwall/Shelf/Bracket", "bracket.stl")
    put(source / "A/B/C/D/Deep", "deep.stl")
    preview = preview_bulk(kitchen, source)
    assert [(c.relative, c.path) for c in preview.candidates] == [
        ("A/B/C/D/Deep", ("A", "B", "C", "D")),
        ("Home/Slatwall/Shelf/Bracket", ("Home", "Slatwall", "Shelf")),
        ("Home/Slatwall/Shelf/Hook", ("Home", "Slatwall", "Shelf"))]
    assert preview.skipped == []


def test_list_category_for_all_takes_a_path(kitchen, tmp_path):
    """DEP-06: "Category for all" is one path field."""
    source = tmp_path / "source"
    put(source / "a", "a.stl")
    put(source / "x/y/z/b", "b.stl")
    preview = preview_bulk(kitchen, source, category="Imports / 2026 / December")
    assert {c.path for c in preview.candidates} == {("Imports", "2026", "December")}


def test_list_proposes_no_groups(library, outside):
    """DEP-11: the Shelf folder is a level; Droid7 with own files is asked about (CLN-10)."""
    shelf(outside)
    put(outside / "Home/hook", "model.stl")
    droid7(outside)
    preview = preview_bulk(library, outside)
    assert [(c.relative, c.path) for c in preview.candidates] == [
        ("Home/hook", ("Home",)),
        ("Home/Slatwall/Shelf/4mm Hooks Spacer", ("Home", "Slatwall", "Shelf")),
        ("Home/Slatwall/Shelf/5mm Hooks Spacer", ("Home", "Slatwall", "Shelf")),
        ("Home/Slatwall/Shelf/Cloud", ("Home", "Slatwall", "Shelf")),
        ("Toys & Gaming/Miniatures/Droid7", ("Toys & Gaming", "Miniatures"))]
    assert [c.relative for c in preview.candidates if c.answer == ""] == ["Toys & Gaming/Miniatures/Droid7"]
    assert preview.skipped == []


def test_source_inside_library_refused(library):
    """AC-ADD-14 (ADD-46)."""
    inside = put(library / "Home/new", "model.stl")
    with pytest.raises(ImportRejected, match="rescan"):
        preview_bulk(library, inside)


def test_source_containing_library_refused(library):
    """The library would be copied into itself."""
    with pytest.raises(ImportRejected, match="contains the library"):
        preview_bulk(library, library.parent)


def test_missing_source_refused(library, tmp_path):
    with pytest.raises(ImportRejected, match="does not exist"):
        preview_bulk(library, tmp_path / "nope")


def test_preview_writes_nothing(library, downloads):
    put(downloads / "hook", "model.stl")
    before = snapshot(library), snapshot(downloads)
    preview_bulk(library, downloads)
    assert (snapshot(library), snapshot(downloads)) == before


def test_a_folder_that_cannot_be_read_is_named(web, source, locked_folder):
    """AC-ADD-34."""
    put(source, "Hook/hook.stl", "Pot/pot.stl", "Secret/secret.stl")
    locked_folder(source / "Secret")
    page = html.unescape(web.get(PAGE, params={"path": str(source)}).text)
    assert re.search(r"Secret</code>: it could not be read: Permission denied", page)
    import_list(web, source, ["Hook", "Pot"])
    assert re.search(r"Secret</code>: it could not be read: Permission denied", result(web))


# --- importing the list (ADD-24, ADD-28) --------------------------------------------------------------------

def test_import_copies_each_folder(library, downloads):
    """ADD-24, DEP-11, ADD-08; the source stays unchanged."""
    put(downloads / "a", "a.stl")
    put(downloads / "b", "b.3mf")
    before = snapshot(downloads)
    job = run(library, downloads)
    assert job.finished and job.done == 2 and not job.errors
    for name in ("a", "b"):
        assert sidecar(library / name)["keywords"] == ["auto-adopted"]
        assert sidecar(library / name)["title"] == name
    assert (library / "b" / "b.3mf").read_bytes() == STL_BYTES
    assert snapshot(downloads) == before


def test_import_into_categories_reuses_existing_ones(library, downloads):
    """DEP-11: existing categories reused ignoring case (CAT-09)."""
    make_model(library, "home/Shelf")
    put(downloads / "Home/Kitchen/Lid rack", "model.stl")
    run(library, downloads)
    assert (library / "home" / "Kitchen" / "Lid rack" / "3dbutler.json").exists()


def test_error_does_not_stop_the_import(library, downloads, unreadable):
    """AC-ADD-23 (ADD-24)."""
    put(downloads / "a", "model.stl")
    bad = put(downloads / "b", "b.stl", "locked.stl")
    put(downloads / "c", "model.stl")
    unreadable(bad / "locked.stl")
    job = run(library, downloads)
    assert sorted(path.name for _, path in job.imported) == ["a", "c"]
    assert [rel for rel, _ in job.errors] == ["b"]
    assert not (library / "b").exists()  # nothing half-imported (ADD-45)


def test_link_files_give_listed_models_their_source_links(library, downloads):
    """ADD-06 on import."""
    hook = put(downloads / "hook", "model.stl")
    (hook / "Link.url").write_text("[InternetShortcut]\nURL=https://example.com/1\n", encoding="utf-8")
    run(library, downloads)
    assert sidecar(library / "hook")["source_urls"] == ["https://example.com/1"]


def test_progress_is_counted(library, downloads):
    """ADD-28."""
    for name in ("a", "b", "c"):
        put(downloads / name, "model.stl")
    preview = preview_bulk(library, downloads)
    seen = []
    job = BulkJob(library, preview.candidates, label="auto-adopted",
                  on_imported=lambda directory: seen.append((job.done, job.current)))
    assert (job.total, job.done, job.finished) == (3, 0, False)
    job.run()
    assert seen == [(0, "a"), (1, "b"), (2, "c")]
    assert job.current is None and job.done == 3


def test_import_from_the_list(library, lamp):
    """AC-ADD-13."""
    preview = preview_bulk(library, lamp.parent)
    assert [c.files for c in preview.candidates] == [3]
    BulkJob(library, preview.candidates, "auto-adopted").run()
    assert names_of(model_files(library / "Lamp")) == COPIED and parts_of(library / "Lamp") == PARTS


def test_job_with_groups_and_models(library, outside, unreadable):
    """AC-ADD-23 (ADD-24): a failing group does not stop the others."""
    good = shelf(outside)
    put(outside / "Home/hook", "model.stl")
    bad = droid7(outside)
    hook = [c for c in preview_bulk(library, outside).candidates if c.relative == "Home/hook"]
    as_group = preview_bulk(library, good, as_group=True, category="Home / Slatwall").as_group
    as_group.relative = "Home/Slatwall/Shelf"
    bad_group = next(c for c in preview_bulk(library, outside).candidates if c.source == bad)
    bad_group.answer = "group"
    unreadable(bad / "Core" / "parts, frame.stl")
    job = BulkJob(library, [*hook, as_group, bad_group], label=LABEL)
    job.run()
    assert job.total == 3 and job.done == 3
    assert [rel for rel, _ in job.imported] == ["Home/hook"]
    assert [(rel, members) for rel, _, members in job.imported_groups] == [("Home/Slatwall/Shelf", 3)]
    assert [rel for rel, _ in job.errors] == ["Toys & Gaming/Miniatures/Droid7"]
    assert not (library / "Toys & Gaming").exists()


def test_the_import_ends_if_the_library_disappears(web, library, source, monkeypatch, tmp_path):
    """AC-ADD-31."""
    put(source, "Hook/hook.stl", "Pot/pot.stl", "Rack/rack.stl")
    away = tmp_path / "away"
    original = importer.UploadedFile.copy_to

    def disconnect(upload, target):  # after the file is closed: Windows deletes no open files
        original(upload, target)
        monkeypatch.setattr(importer.UploadedFile, "copy_to", original)
        shutil.copytree(library, away)  # a disk is taken out: nothing of the path is left
        shutil.rmtree(library)
        raise OSError(5, "Input/output error")

    monkeypatch.setattr(importer.UploadedFile, "copy_to", disconnect)
    import_list(web, source, ["Hook", "Pot", "Rack"])
    page = result(web)
    assert "Import stopped" in page and "cannot be reached" in page and "3 folders were not imported" in page
    assert not library.exists()

    away.rename(library)
    page = web.get(PAGE, params={"path": str(source)}).text
    assert all(name in page for name in ("Hook", "Pot", "Rack"))
    import_list(web, source, ["Hook", "Pot", "Rack"])
    assert "3 models were imported" in result(web)


def test_an_unexpected_error_ends_only_its_folder(web, library, source, monkeypatch):
    """ADD-24."""
    put(source, "Hook/hook.stl", "Pot/pot.stl")

    def fail():
        raise RuntimeError("something odd")

    while_copying(monkeypatch, fail)
    import_list(web, source, ["Hook", "Pot"])
    page = result(web)
    assert "something odd" in page and "1 model was imported" in page
    assert "Pot" in everything(library) and "Hook" not in everything(library)


def test_quit_asks_differently_during_an_import(web, library, source, monkeypatch):
    """AC-ADD-30."""
    def question():
        return web.get("/quit/question").json()["question"]

    put(source, "Hook/hook.stl", "Pot/pot.stl")
    asked = []
    while_copying(monkeypatch, lambda: asked.append(question()))
    assert question() == "Quit 3D Butler?"
    import_list(web, source, ["Hook"])
    result(web)
    assert asked == ["An import is running. Quit anyway?"]
    assert question() == "Quit 3D Butler?"


# --- on the page (ADD-21, CLN-14) ---------------------------------------------------------------------------

def test_preview_lists_candidates_with_checkboxes(client, downloads):
    """ADD-21."""
    put(downloads / "Home/clip", "model.stl")
    put(downloads / "A/B/C/D/Deep", "model.stl")
    page = client.get("/models/import-folder", params={"path": str(downloads)}).text  # ADD-48
    assert 'name="selected" value="Home/clip" checked' in page
    assert 'name="selected" value="A/B/C/D/Deep" checked' in page  # DEP-11
    assert "<td>A / B / C / D</td>" in page


def test_import_only_selected_and_report(client, library, downloads):
    """ADD-21, ADD-24."""
    put(downloads / "a", "model.stl")
    put(downloads / "b", "model.stl")
    response = client.post("/models/bulk-import", data={"path": str(downloads), "selected": ["a"]},
                           follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == "/models/bulk-import/progress"
    page = import_page(client)
    assert "1 model was imported" in page and "1 folder was not selected" in page
    assert (library / "a" / "3dbutler.json").exists() and not (library / "b").exists()
    assert ">a<" in client.get("/").text  # in the index without a rescan


def test_import_with_setting_for_all(client, library, downloads):
    """DEP-11 (Q-119 B)."""
    put(downloads / "Home/clip", "model.stl")
    client.post("/models/bulk-import", data={"path": str(downloads), "selected": ["Home/clip"],
                                             "category": "Imports"})
    import_page(client)
    assert (library / "Imports" / "clip" / "3dbutler.json").exists()


def test_nothing_selected(client, downloads):
    put(downloads / "a", "model.stl")
    response = client.post("/models/bulk-import", data={"path": str(downloads)})
    assert response.status_code == 400 and "Please select at least one folder" in response.text


def test_source_inside_library_refused_on_page(client, library):
    """AC-ADD-14."""
    inside = put(library / "Home/new", "model.stl")
    page = client.get("/models/import-folder", params={"path": str(inside)})
    assert page.status_code == 400 and "rescan" in page.text


def test_progress_page_while_running(client, library):
    """AC-ADD-24 (ADD-28): a job in progress, as the page shows it."""
    job = BulkJob(library, [], label="auto-adopted")
    job.total, job.done, job.current = 5, 2, "Home/clip"
    client.app.state.butler.bulk_job = job
    page = client.get("/models/bulk-import/progress").text
    assert "2 of 5 folders" in page and "Home/clip" in page
    assert 'hx-trigger="every 1s"' in page
    assert client.get("/models/bulk-import", follow_redirects=False).headers["location"] == \
        "/models/bulk-import/progress"  # no second import while one runs


def test_progress_without_import_goes_to_the_form(client):
    response = client.get("/models/bulk-import/progress", follow_redirects=False)
    assert response.headers["location"] == "/models/bulk-import"


def test_list_import_creates_deep_paths(http, kitchen, tmp_path):
    """DEP-11: the import creates the whole path."""
    source = tmp_path / "source"
    put(source / "A/B/C/D/Deep", "deep.stl")
    http.post("/models/bulk-import", data={"path": str(source), "selected": "A/B/C/D/Deep"})
    import_page(http)
    assert (kitchen / "A" / "B" / "C" / "D" / "Deep" / "deep.stl").is_file()


def test_list_page_has_one_path_column(http, tmp_path):
    """DEP-06, DEP-11: one column "Category" with the path; one field for all."""
    source = tmp_path / "source"
    put(source / "Home/Slatwall/Shelf/Hook", "hook.stl")
    put(source / "Other", "o.stl")
    page = http.get("/models/import-folder", params={"path": str(source)}).text
    assert 'name="subcategory"' not in page
    assert "<td>Home / Slatwall / Shelf</td>" in page


def test_folder_with_model_folders_below_gives_list(client, tmp_path):
    """ADD-48: the list of ADD-21."""
    downloads = tmp_path / "Downloads"
    put(downloads / "a", "a.stl")
    put(downloads / "b", "b.stl")
    page = client.get("/models/import-folder", params={"path": str(downloads)}).text
    assert 'name="selected" value="a" checked' in page and 'name="selected" value="b" checked' in page
    assert 'id="title"' not in page
    assert 'action="/models/bulk-import"' in page


def test_list_refusals_shown_on_the_import_page(client, library):
    """ADD-46, on the page."""
    page = client.get("/models/import-folder", params={"path": str(library.parent)})
    assert page.status_code == 400 and "contains the library" in page.text


def test_old_bulk_address_forwards(client, tmp_path):
    """ADD-48: there is no separate page for the list."""
    response = client.get("/models/bulk-import", params={"path": str(tmp_path)}, follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"].startswith("/models/import-folder?path=")


def test_update_list_keeps_the_list(client, tmp_path):
    """DEP-11 (Q-119 B): the category for all."""
    downloads = tmp_path / "Downloads"
    put(downloads / "Home/a", "a.stl")
    page = client.get("/models/import-folder", params={"path": str(downloads), "category": "Imports"}).text
    assert 'name="selected" value="Home/a"' in page and "<td>Imports</td>" in page


def test_list_page_imports_models_with_their_path(client, library, outside):
    """AC-ADD-20 (DEP-11): rows of models with their whole path."""
    shelf(outside)
    put(outside / "Home/hook", "model.stl")
    page = client.get("/models/import-folder", params={"path": str(outside)}).text
    assert 'name="selected" value="Home/Slatwall/Shelf/Cloud" checked' in page
    assert "Group with" not in page
    client.post("/models/bulk-import", data={"path": str(outside), "selected": ["Home/Slatwall/Shelf/Cloud"]})
    page = import_page(client)
    assert "1 model was imported" in page
    assert (library / "Home" / "Slatwall" / "Shelf" / "Cloud" / "3dbutler.json").exists()
    assert not (library / "Home" / "Slatwall" / "Shelf" / GROUP_FILE).exists()


def test_import_options(client, tmp_path):
    """DEP-11, GRP-28: under "Options", which are open if they are used."""
    source = tmp_path / "source"
    put(source, "a/a.stl", "b/b.stl")
    page = client.get("/models/import-folder", params={"path": str(source)}).text
    options = page.split('<details class="bulk-options"')[1].split("</details>")[0]
    assert not options.startswith(" open") and 'name="as_group"' in options and "Category for all" in options
    for used in ({"as_group": "1"}, {"category": "Kitchen"}):
        page = client.post("/models/bulk-import", data={"path": str(source), "update": "1"} | used).text
        assert '<details class="bulk-options" open>' in page


# --- the list as one group (GRP-28) -------------------------------------------------------------------------

def test_one_group_offered_when_all_folders_are_directly_in_it(library, outside):
    """GRP-28: offered, and the group is proposed as in DEP-12."""
    source = shelf(outside)
    preview = preview_bulk(library, source)
    assert preview.group_offered and preview.as_group is None
    preview = preview_bulk(library, source, as_group=True)
    group = preview.as_group
    assert (group.title, group.category, group.subcategory) == ("Shelf", "Home", "Slatwall")
    assert [m.name for m in group.members] == ["4mm Hooks Spacer", "5mm Hooks Spacer", "Cloud"]
    assert group.target == library / "Home" / "Slatwall" / "Shelf"
    preview = preview_bulk(library, source, as_group=True, title="Slatwall shelf", category="Home", subcategory="")
    assert (preview.as_group.title, preview.as_group.subcategory) == ("Slatwall shelf", None)


def test_one_group_not_offered_for_deeper_folders(library, outside):
    put(outside / "a", "model.stl")
    put(outside / "Home/b", "model.stl")
    preview = preview_bulk(library, outside, as_group=True)
    assert not preview.group_offered and preview.as_group is None


def test_import_as_one_group_on_the_page(client, library, outside):
    """AC-ADD-22 (GRP-28)."""
    source = shelf(outside)
    page = client.get("/models/import-folder", params={"path": str(source)}).text
    assert "Import as one group named “Shelf”" in page
    page = client.get("/models/import-folder", params={"path": str(source), "as_group": "1"}).text
    assert 'id="title"' in page and 'value="Shelf"' in page and 'value="Home / Slatwall"' in page  # DEP-06
    assert "Category for all" not in page
    client.post("/models/bulk-import", data={
        "path": str(source), "as_group": "1", "grouped": str(source), "title": "Shelf", "category": "Home / Slatwall",
        "selected": ["Cloud", "4mm Hooks Spacer"]})
    page = import_page(client)
    assert "1 group was imported: Shelf (2 members)" in page and "1 folder was not selected" in page
    group = library / "Home" / "Slatwall" / "Shelf"
    assert sorted(p.name for p in group.iterdir() if p.is_dir()) == ["4mm Hooks Spacer", "Cloud"]


def test_without_one_group_three_models(client, library, outside):
    """GRP-28: without the choice, separate models."""
    source = shelf(outside)
    client.post("/models/bulk-import", data={"path": str(source), "selected": [
        "4mm Hooks Spacer", "5mm Hooks Spacer", "Cloud"]})
    page = import_page(client)
    assert "3 models were imported" in page
    assert not any(library.rglob(GROUP_FILE))
