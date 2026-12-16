"""Step 5b: importing groups with "Import folder" (SPEC-014 GRP-27 to GRP-31, AC-18 to AC-21; SPEC-004 ADD-48;
Q-129)."""

import json
import os
import plistlib
import time

import pytest
from conftest import STL_BYTES, snapshot
from fastapi.testclient import TestClient

from threedbutler.bulk_import import BulkJob, preview_bulk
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


def dummy13(base):
    """G-3: model files directly in the folder, and member folders."""
    group = folder(base, "Toys & Gaming/Miniatures/Dummy13", "dummy13.3mf")
    folder(group, "Core", "runner, frame.stl")
    folder(group, "Feminine Torso", "frame-chest-female.stl")
    (group / "Feminine Torso" / "guide.pdf").write_bytes(b"%PDF")
    gym = folder(group, "Gym Equipment", "gym setup.stl")
    (gym / "Printables.webloc").write_bytes(plistlib.dumps({"URL": "https://www.printables.com/model/2"}))
    return group


def shelf(base, rel="Home/Skadis/Shelf"):
    """G-1: only member folders."""
    group = base / rel
    for name in ("4dot8mm Hooks Clearance", "5dot0mm Hooks Clearance", "Cloud"):
        folder(group, name, "80 x 80 x 30mm.stl")
    return group


# --- the group preview (GRP-27) -----------------------------------------------------------------

def test_folder_with_files_and_model_folders_is_a_group(outside):
    """GRP-27: recognised; a folder with model files only, or with only model folders, is not."""
    assert is_group_folder(dummy13(outside))
    assert not is_group_folder(folder(outside, "Single", "a.stl"))
    assert not is_group_folder(shelf(outside))  # the list (GRP-28)


def test_group_preview(library, outside):
    """GRP-27: proposals, own files, members, what is not imported."""
    group = dummy13(outside)
    folder(group, "Core/Variant", "v.stl")  # below a member
    (group / "Docs").mkdir()
    (group / "Docs" / "notes.txt").write_text("x")
    preview = preview_group(library, group)
    assert (preview.title, preview.category, preview.subcategory) == ("Dummy13", "Toys & Gaming", "Miniatures")
    assert preview.target == library / "Toys & Gaming" / "Miniatures" / "Dummy13"
    assert [f.name for f in preview.files] == ["dummy13.3mf"]
    assert [(m.name, m.files) for m in preview.members] == [("Core", 1), ("Feminine Torso", 2), ("Gym Equipment", 2)]
    assert preview.skipped_directories == ["Core/Variant", "Docs"]
    assert preview.category_is_new and preview.subcategory_is_new


def test_group_preview_with_the_users_values(library, outside):
    preview = preview_group(library, dummy13(outside), "Dummy 13", "Toys", "")
    assert (preview.title, preview.category, preview.subcategory) == ("Dummy 13", "Toys", None)
    assert preview.target == library / "Toys" / "Dummy 13"


def test_group_preview_writes_nothing(library, outside):
    group = dummy13(outside)
    before = snapshot(library), snapshot(outside)
    preview_group(library, group)
    assert (snapshot(library), snapshot(outside)) == before


# --- copying a group (GRP-30) -------------------------------------------------------------------

def test_import_group(library, outside):
    """AC-18."""
    source = dummy13(outside)
    before = snapshot(outside)
    group = import_group(library, source, "Dummy13", "Toys & Gaming", "Miniatures", label=LABEL)
    assert group == library / "Toys & Gaming" / "Miniatures" / "Dummy13"
    assert read_json(group / GROUP_FILE)["title"] == "Dummy13"
    assert (group / "dummy13.3mf").read_bytes() == STL_BYTES
    assert not (group / "3dbutler.json").exists()
    for name in ("Core", "Feminine Torso", "Gym Equipment"):
        member = read_json(group / name / "3dbutler.json")
        assert member["title"] == name and member["keywords"] == [LABEL]
    assert (group / "Feminine Torso" / "guide.pdf").exists()
    assert read_json(group / "Gym Equipment" / "3dbutler.json")["source_urls"] == ["https://www.printables.com/model/2"]
    assert snapshot(outside) == before
    lib = Library(library)
    assert [g.record.title for g in lib.groups] == ["Dummy13"] and len(lib.groups[0].members) == 3
    assert lib.problems == []


def test_import_group_with_chosen_members(library, outside):
    """GRP-28: only the selected folders become members."""
    source = shelf(outside)
    group = import_group(library, source, "Shelf", "Home", "Skadis", label=LABEL,
                         members=[source / "Cloud", source / "4dot8mm Hooks Clearance"])
    assert sorted(p.name for p in group.iterdir() if p.is_dir()) == ["4dot8mm Hooks Clearance", "Cloud"]


def test_import_group_all_or_nothing(library, outside):
    """AC-21 (ADD-45): nothing of the group remains, not even new category folders."""
    source = dummy13(outside)
    locked = source / "Gym Equipment" / "gym setup.stl"
    os.chmod(locked, 0)
    try:
        with pytest.raises(OSError):
            import_group(library, source, "Dummy13", "Toys & Gaming", "Miniatures", label=LABEL)
    finally:
        os.chmod(locked, 0o644)
    assert list(library.iterdir()) == []


def test_group_name_collision(library, outside):
    """LIB-05: a collision suffix, as for models."""
    folder(library, "Toys & Gaming/Miniatures/Dummy13", "other.stl")
    group = import_group(library, dummy13(outside), "Dummy13", "Toys & Gaming", "Miniatures", label=LABEL)
    assert group.name != "Dummy13" and group.name.startswith("Dummy13")


# --- groups in the list (GRP-28, GRP-29) ---------------------------------------------------------

def test_group_row_in_the_list(library, outside):
    """AC-20 (GRP-29): the rule of GRP-11 relative to the chosen folder; nothing too deep."""
    shelf(outside)
    folder(outside, "Home/hook")
    dummy13(outside)
    preview = preview_bulk(library, outside)
    assert [c.relative for c in preview.candidates] == ["Home/hook"]
    assert [(g.relative, g.title, g.category, g.subcategory, [m.name for m in g.members]) for g in preview.groups] == [
        ("Home/Skadis/Shelf", "Shelf", "Home", "Skadis",
         ["4dot8mm Hooks Clearance", "5dot0mm Hooks Clearance", "Cloud"]),
        ("Toys & Gaming/Miniatures/Dummy13", "Dummy13", "Toys & Gaming", "Miniatures",
         ["Core", "Feminine Torso", "Gym Equipment"])]
    assert preview.skipped == []
    assert preview.groups[1].files == 1  # dummy13.3mf


def test_group_row_with_category_for_all(library, outside):
    shelf(outside)
    [group] = preview_bulk(library, outside, category="Imports").groups
    assert (group.category, group.subcategory) == ("Imports", None)
    assert group.target == library / "Imports" / "Shelf"


def test_no_group_at_second_level_of_the_list(library, outside):
    """GRP-29: only the third level; at the second, the folder could be a subcategory."""
    folder(outside, "Miniatures/Dummy13", "dummy13.3mf")
    folder(outside, "Miniatures/Dummy13/Core")
    preview = preview_bulk(library, outside)
    assert preview.groups == []
    assert sorted(rel for rel, _ in preview.skipped) == ["Miniatures/Dummy13", "Miniatures/Dummy13/Core"]


def test_member_containing_a_model_folder(library, outside):
    """LIB-13 inside a group: the member is not imported; the rest of the group is."""
    group = shelf(outside)
    folder(group, "Cloud/Variant", "v.stl")
    [row] = preview_bulk(library, outside).groups
    assert [m.name for m in row.members] == ["4dot8mm Hooks Clearance", "5dot0mm Hooks Clearance"]
    assert sorted(rel for rel, _ in preview_bulk(library, outside).skipped) == [
        "Home/Skadis/Shelf/Cloud", "Home/Skadis/Shelf/Cloud/Variant"]


def test_one_group_offered_when_all_folders_are_directly_in_it(library, outside):
    """GRP-28: offered, and with it the group is proposed as in GRP-27."""
    source = shelf(outside)
    preview = preview_bulk(library, source)
    assert preview.group_offered and preview.as_group is None
    preview = preview_bulk(library, source, as_group=True)
    group = preview.as_group
    assert (group.title, group.category, group.subcategory) == ("Shelf", "Home", "Skadis")
    assert [m.name for m in group.members] == ["4dot8mm Hooks Clearance", "5dot0mm Hooks Clearance", "Cloud"]
    assert group.target == library / "Home" / "Skadis" / "Shelf"
    preview = preview_bulk(library, source, as_group=True, title="Skadis shelf", category="Home", subcategory="")
    assert (preview.as_group.title, preview.as_group.subcategory) == ("Skadis shelf", None)


def test_one_group_not_offered_for_deeper_folders(library, outside):
    folder(outside, "a")
    folder(outside, "Home/b")
    preview = preview_bulk(library, outside, as_group=True)
    assert not preview.group_offered and preview.as_group is None


# --- running the import (GRP-30, GRP-31) ---------------------------------------------------------

def test_job_with_groups_and_models(library, outside):
    """AC-21 (ADD-24): a failing group does not stop the others."""
    shelf(outside)
    folder(outside, "Home/hook")
    bad = dummy13(outside)
    preview = preview_bulk(library, outside)
    os.chmod(bad / "Core" / "runner, frame.stl", 0)
    try:
        job = BulkJob(library, [*preview.candidates, *preview.groups], label=LABEL)
        job.run()
    finally:
        os.chmod(bad / "Core" / "runner, frame.stl", 0o644)
    assert job.total == 3 and job.done == 3
    assert [rel for rel, _ in job.imported] == ["Home/hook"]
    assert [(rel, members) for rel, _, members in job.imported_groups] == [("Home/Skadis/Shelf", 3)]
    assert [rel for rel, _ in job.errors] == ["Toys & Gaming/Miniatures/Dummy13"]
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
    source = dummy13(outside)
    page = client.get("/models/import-folder", params={"path": str(source)}).text
    assert 'id="title"' in page and 'value="Dummy13"' in page
    assert "Group with 3 members" in page
    for name in ("Core", "Feminine Torso", "Gym Equipment", "dummy13.3mf"):
        assert name in page
    assert "Not imported (sub-folders)" not in page


def test_group_import_from_the_page(client, library, outside):
    """AC-18, GRP-31: runs as the list import does; the result names the group."""
    source = dummy13(outside)
    response = client.post("/models/import-folder", data={
        "path": str(source), "previewed": str(source), "title": "Dummy13",
        "category": "Toys & Gaming", "subcategory": "Miniatures"}, follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == "/models/bulk-import/progress"
    page = wait_until_finished(client)
    assert "1 group was imported: Dummy13 (3 members)" in page
    assert (library / "Toys & Gaming" / "Miniatures" / "Dummy13" / GROUP_FILE).exists()
    lib = client.app.state.butler.library()
    assert [g.record.title for g in lib.groups] == ["Dummy13"]  # in the index without a rescan
    assert len(lib.groups[0].members) == 3 and len(lib.models) == 3


def test_single_model_import_unchanged(client, library, outside):
    """ADD-48: a folder without model folders still becomes one model, shown at once."""
    source = folder(outside, "Clip", "clip.stl")
    response = client.post("/models/import-folder", data={
        "path": str(source), "previewed": str(source), "title": "Clip", "category": "", "subcategory": ""},
        follow_redirects=False)
    assert response.headers["location"].startswith("/models/")


def test_group_row_on_the_list_page(client, library, outside):
    """AC-20 on the page, and importing the row."""
    shelf(outside)
    folder(outside, "Home/hook")
    page = client.get("/models/import-folder", params={"path": str(outside)}).text
    assert 'name="selected" value="Home/Skadis/Shelf" checked' in page
    assert "Group with 3 members" in page
    client.post("/models/bulk-import", data={"path": str(outside), "selected": ["Home/Skadis/Shelf"]})
    page = wait_until_finished(client)
    assert "1 group was imported: Shelf (3 members)" in page and "1 folder was not selected" in page
    assert (library / "Home" / "Skadis" / "Shelf" / GROUP_FILE).exists()
    assert not (library / "Home" / "hook").exists()


def test_import_as_one_group_on_the_page(client, library, outside):
    """AC-19 (GRP-28)."""
    source = shelf(outside)
    page = client.get("/models/import-folder", params={"path": str(source)}).text
    assert "Import as one group named “Shelf”" in page
    page = client.get("/models/import-folder", params={"path": str(source), "as_group": "1"}).text
    assert 'id="title"' in page and 'value="Shelf"' in page and 'value="Skadis"' in page
    assert "Category for all" not in page
    client.post("/models/bulk-import", data={
        "path": str(source), "as_group": "1", "grouped": str(source), "title": "Shelf", "category": "Home",
        "subcategory": "Skadis", "selected": ["Cloud", "4dot8mm Hooks Clearance"]})
    page = wait_until_finished(client)
    assert "1 group was imported: Shelf (2 members)" in page and "1 folder was not selected" in page
    group = library / "Home" / "Skadis" / "Shelf"
    assert sorted(p.name for p in group.iterdir() if p.is_dir()) == ["4dot8mm Hooks Clearance", "Cloud"]


def test_without_one_group_three_models(client, library, outside):
    """AC-19: without the choice, separate models as before."""
    source = shelf(outside)
    client.post("/models/bulk-import", data={"path": str(source), "selected": [
        "4dot8mm Hooks Clearance", "5dot0mm Hooks Clearance", "Cloud"]})
    page = wait_until_finished(client)
    assert "3 models were imported" in page
    assert not any(library.rglob(GROUP_FILE))
