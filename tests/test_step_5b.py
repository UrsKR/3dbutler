"""Step 5b: importing groups with "Import folder" (SPEC-014 GRP-27 to GRP-31, AC-18 to AC-21; SPEC-004 ADD-48;
Q-129)."""

import json
import plistlib
import time

import pytest
from conftest import STL_BYTES, make_model, snapshot
from fastapi.testclient import TestClient

from threedbutler.bulk_import import BulkGroup, BulkJob, preview_bulk
from threedbutler.group_import import import_group, is_group_folder, preview_group
from threedbutler.library import Library
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
LABEL = "auto-adopted"
GROUP_FILE = "3dbutler-group.json"


def folder(base, rel, *files):
    directory = base / rel
    directory.mkdir(parents=True, exist_ok=True)
    for name in files or ("model.stl",):
        (directory / name).write_bytes(STL_BYTES)
    return directory


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture
def outside(tmp_path):
    """The user's old collection, outside the library."""
    base = tmp_path / "3D Models"
    base.mkdir()
    return base


def droid7(base):
    """G-3: model files directly in the folder, and member folders."""
    group = folder(base, "Toys & Gaming/Miniatures/Droid7", "droid7.3mf")
    folder(group, "Core", "parts, frame.stl")
    folder(group, "Fitted Torso", "frame-chest-a.stl")
    (group / "Fitted Torso" / "guide.pdf").write_bytes(b"%PDF")
    gym = folder(group, "Gear Set", "gear setup.stl")
    (gym / "Printables.webloc").write_bytes(plistlib.dumps({"URL": "https://www.printables.com/model/2"}))
    return group


def shelf(base, rel="Home/Slatwall/Shelf"):
    """G-1: only member folders."""
    group = base / rel
    for name in ("4mm Hooks Spacer", "5mm Hooks Spacer", "Cloud"):
        folder(group, name, "80 x 80 x 30mm.stl")
    return group


# --- the group preview (GRP-27) -----------------------------------------------------------------

def test_folder_with_files_and_model_folders_is_a_group(outside):
    """GRP-27: recognised; a folder with model files only, or with only model folders, is not."""
    assert is_group_folder(droid7(outside))
    assert not is_group_folder(folder(outside, "Single", "a.stl"))
    assert not is_group_folder(shelf(outside))  # the list (GRP-28)


def test_group_preview(library, outside):
    """GRP-27: proposals, own files, members, what is not imported."""
    group = droid7(outside)
    folder(group, "Core/Variant", "v.stl")  # below a member: belongs to it (SPEC-059 SUB-08)
    make_model(group, "Core/Arm")  # a model of its own (SUB-01)
    (group / "Docs").mkdir()
    (group / "Docs" / "notes.txt").write_text("x")
    preview = preview_group(library, group)
    assert (preview.title, preview.category, preview.subcategory) == ("Droid7", "Toys & Gaming", "Miniatures")
    assert preview.target == library / "Toys & Gaming" / "Miniatures" / "Droid7"
    assert [f.name for f in preview.files] == ["droid7.3mf"]
    assert [(m.name, m.files) for m in preview.members] == [("Core", 2), ("Fitted Torso", 2), ("Gear Set", 2)]
    assert preview.skipped_directories == ["Core/Arm", "Docs"]
    assert preview.category_is_new and preview.subcategory_is_new


def test_group_preview_with_the_users_values(library, outside):
    preview = preview_group(library, droid7(outside), "Droid 7", "Toys", "")
    assert (preview.title, preview.category, preview.subcategory) == ("Droid 7", "Toys", None)
    assert preview.target == library / "Toys" / "Droid 7"


def test_group_preview_writes_nothing(library, outside):
    group = droid7(outside)
    before = snapshot(library), snapshot(outside)
    preview_group(library, group)
    assert (snapshot(library), snapshot(outside)) == before


# --- copying a group (GRP-30) -------------------------------------------------------------------

def test_import_group(library, outside):
    """AC-18."""
    source = droid7(outside)
    before = snapshot(outside)
    group = import_group(library, source, "Droid7", "Toys & Gaming", "Miniatures", label=LABEL)
    assert group == library / "Toys & Gaming" / "Miniatures" / "Droid7"
    assert read_json(group / GROUP_FILE)["title"] == "Droid7"
    assert (group / "droid7.3mf").read_bytes() == STL_BYTES
    assert not (group / "3dbutler.json").exists()
    for name in ("Core", "Fitted Torso", "Gear Set"):
        member = read_json(group / name / "3dbutler.json")
        assert member["title"] == name and member["keywords"] == [LABEL]
    assert (group / "Fitted Torso" / "guide.pdf").exists()
    assert read_json(group / "Gear Set" / "3dbutler.json")["source_urls"] == ["https://www.printables.com/model/2"]
    assert snapshot(outside) == before
    lib = Library(library)
    assert [g.record.title for g in lib.groups] == ["Droid7"] and len(lib.groups[0].members) == 3
    assert lib.problems == []


def test_import_group_with_chosen_members(library, outside):
    """GRP-28: only the selected folders become members."""
    source = shelf(outside)
    group = import_group(library, source, "Shelf", "Home", "Slatwall", label=LABEL,
                         members=[source / "Cloud", source / "4mm Hooks Spacer"])
    assert sorted(p.name for p in group.iterdir() if p.is_dir()) == ["4mm Hooks Spacer", "Cloud"]


def test_import_group_all_or_nothing(library, outside, unreadable):
    """AC-21 (ADD-45): nothing of the group remains, not even new category folders."""
    source = droid7(outside)
    locked = source / "Gear Set" / "gear setup.stl"
    unreadable(locked)
    with pytest.raises(OSError):
        import_group(library, source, "Droid7", "Toys & Gaming", "Miniatures", label=LABEL)
    assert list(library.iterdir()) == []


def test_group_name_collision(library, outside):
    """LIB-05: a collision suffix, as for models."""
    folder(library, "Toys & Gaming/Miniatures/Droid7", "other.stl")
    group = import_group(library, droid7(outside), "Droid7", "Toys & Gaming", "Miniatures", label=LABEL)
    assert group.name != "Droid7" and group.name.startswith("Droid7")


# --- groups in the list (GRP-28; GRP-29 withdrawn with SPEC-048 Q-292) ----------------------------

def test_list_has_no_group_rows(library, outside):
    """SPEC-048 DEP-11 (GRP-29 withdrawn): the Shelf folder is a level; Droid7 with own files is nested."""
    shelf(outside)
    folder(outside, "Home/hook")
    droid7(outside)
    preview = preview_bulk(library, outside)
    assert [(c.relative, c.path) for c in preview.candidates] == [
        ("Home/hook", ("Home",)),
        ("Home/Slatwall/Shelf/4mm Hooks Spacer", ("Home", "Slatwall", "Shelf")),
        ("Home/Slatwall/Shelf/5mm Hooks Spacer", ("Home", "Slatwall", "Shelf")),
        ("Home/Slatwall/Shelf/Cloud", ("Home", "Slatwall", "Shelf"))]
    assert preview.groups == []
    assert [rel for rel, _ in preview.skipped] == [
        "Toys & Gaming/Miniatures/Droid7", "Toys & Gaming/Miniatures/Droid7/Core",
        "Toys & Gaming/Miniatures/Droid7/Fitted Torso", "Toys & Gaming/Miniatures/Droid7/Gear Set"]


def test_no_group_at_second_level_of_the_list(library, outside):
    """LIB-13: a folder with model files and model sub-folders is no group in a list either."""
    folder(outside, "Miniatures/Droid7", "droid7.3mf")
    folder(outside, "Miniatures/Droid7/Core")
    preview = preview_bulk(library, outside)
    assert preview.groups == []
    assert sorted(rel for rel, _ in preview.skipped) == ["Miniatures/Droid7", "Miniatures/Droid7/Core"]


def test_member_containing_a_model_folder(library, outside):
    """LIB-13: the folder containing another is not imported; the others are."""
    group = shelf(outside)
    folder(group, "Cloud/Variant", "v.stl")
    preview = preview_bulk(library, outside)
    assert [c.title for c in preview.candidates] == ["4mm Hooks Spacer", "5mm Hooks Spacer"]
    assert sorted(rel for rel, _ in preview_bulk(library, outside).skipped) == [
        "Home/Slatwall/Shelf/Cloud", "Home/Slatwall/Shelf/Cloud/Variant"]


def test_one_group_offered_when_all_folders_are_directly_in_it(library, outside):
    """GRP-28: offered, and with it the group is proposed as in GRP-27."""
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
    folder(outside, "a")
    folder(outside, "Home/b")
    preview = preview_bulk(library, outside, as_group=True)
    assert not preview.group_offered and preview.as_group is None


# --- running the import (GRP-30, GRP-31) ---------------------------------------------------------

def test_job_with_groups_and_models(library, outside, unreadable):
    """AC-21 (ADD-24): a failing group does not stop the others."""
    good = shelf(outside)
    folder(outside, "Home/hook")
    bad = droid7(outside)
    hook = [c for c in preview_bulk(library, outside).candidates if c.relative == "Home/hook"]
    as_group = preview_bulk(library, good, as_group=True, category="Home / Slatwall").as_group
    as_group.relative = "Home/Slatwall/Shelf"
    bad_preview = preview_group(library, bad)
    bad_group = BulkGroup(bad, "Toys & Gaming/Miniatures/Droid7", bad_preview.title, bad_preview.path,
                          len(bad_preview.files), bad_preview.members, bad_preview.target)
    unreadable(bad / "Core" / "parts, frame.stl")
    job = BulkJob(library, [*hook, as_group, bad_group], label=LABEL)
    job.run()
    assert job.total == 3 and job.done == 3
    assert [rel for rel, _ in job.imported] == ["Home/hook"]
    assert [(rel, members) for rel, _, members in job.imported_groups] == [("Home/Slatwall/Shelf", 3)]
    assert [rel for rel, _ in job.errors] == ["Toys & Gaming/Miniatures/Droid7"]
    assert not (library / "Toys & Gaming").exists()


# --- web (GRP-27, GRP-28, GRP-29, GRP-31) -------------------------------------------------------

@pytest.fixture
def client(config_dir, library):
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url=BASE)


def wait_until_finished(client):
    for _ in range(200):
        page = client.get("/models/bulk-import/progress").text
        if "Import finished" in page:
            return page
        time.sleep(0.02)
    raise AssertionError("import did not finish")


def test_group_preview_page(client, outside):
    """GRP-27 on the page."""
    source = droid7(outside)
    page = client.get("/models/import-folder", params={"path": str(source)}).text
    assert 'id="title"' in page and 'value="Droid7"' in page
    assert "Group with 3 members" in page
    for name in ("Core", "Fitted Torso", "Gear Set", "droid7.3mf"):
        assert name in page
    assert "Not imported (sub-folders)" not in page


def test_group_import_from_the_page(client, library, outside):
    """AC-18, GRP-31: runs as the list import does; the result names the group."""
    source = droid7(outside)
    response = client.post("/models/import-folder", data={
        "path": str(source), "previewed": str(source), "title": "Droid7",
        "category": "Toys & Gaming", "subcategory": "Miniatures"}, follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == "/models/bulk-import/progress"
    page = wait_until_finished(client)
    assert "1 group was imported: Droid7 (3 members)" in page
    assert (library / "Toys & Gaming" / "Miniatures" / "Droid7" / GROUP_FILE).exists()
    lib = client.app.state.butler.library()
    assert [g.record.title for g in lib.groups] == ["Droid7"]  # in the index without a rescan
    assert len(lib.groups[0].members) == 3 and len(lib.models) == 3


def test_single_model_import_unchanged(client, library, outside):
    """ADD-48: a folder without model folders still becomes one model, shown at once."""
    source = folder(outside, "Clip", "clip.stl")
    response = client.post("/models/import-folder", data={
        "path": str(source), "previewed": str(source), "title": "Clip", "category": "", "subcategory": ""},
        follow_redirects=False)
    assert response.headers["location"].startswith("/models/")


def test_list_page_imports_models_with_their_path(client, library, outside):
    """SPEC-048 DEP-11 on the page (GRP-29 withdrawn): rows of models with their whole path."""
    shelf(outside)
    folder(outside, "Home/hook")
    page = client.get("/models/import-folder", params={"path": str(outside)}).text
    assert 'name="selected" value="Home/Slatwall/Shelf/Cloud" checked' in page
    assert "Group with" not in page
    client.post("/models/bulk-import", data={"path": str(outside), "selected": ["Home/Slatwall/Shelf/Cloud"]})
    page = wait_until_finished(client)
    assert "1 model was imported" in page
    assert (library / "Home" / "Slatwall" / "Shelf" / "Cloud" / "3dbutler.json").exists()
    assert not (library / "Home" / "Slatwall" / "Shelf" / GROUP_FILE).exists()


def test_import_as_one_group_on_the_page(client, library, outside):
    """AC-19 (GRP-28)."""
    source = shelf(outside)
    page = client.get("/models/import-folder", params={"path": str(source)}).text
    assert "Import as one group named “Shelf”" in page
    page = client.get("/models/import-folder", params={"path": str(source), "as_group": "1"}).text
    assert 'id="title"' in page and 'value="Shelf"' in page and 'value="Home / Slatwall"' in page  # SPEC-048 DEP-06
    assert "Category for all" not in page
    client.post("/models/bulk-import", data={
        "path": str(source), "as_group": "1", "grouped": str(source), "title": "Shelf", "category": "Home",
        "subcategory": "Slatwall", "selected": ["Cloud", "4mm Hooks Spacer"]})
    page = wait_until_finished(client)
    assert "1 group was imported: Shelf (2 members)" in page and "1 folder was not selected" in page
    group = library / "Home" / "Slatwall" / "Shelf"
    assert sorted(p.name for p in group.iterdir() if p.is_dir()) == ["4mm Hooks Spacer", "Cloud"]


def test_without_one_group_three_models(client, library, outside):
    """AC-19: without the choice, separate models as before."""
    source = shelf(outside)
    client.post("/models/bulk-import", data={"path": str(source), "selected": [
        "4mm Hooks Spacer", "5mm Hooks Spacer", "Cloud"]})
    page = wait_until_finished(client)
    assert "3 models were imported" in page
    assert not any(library.rglob(GROUP_FILE))
