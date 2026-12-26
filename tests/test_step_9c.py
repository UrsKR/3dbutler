"""Step 9c: moving a group's own model files into member folders (SPEC-043 OWN-01 to OWN-08; AC-1 to AC-7)."""

import html
import json
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from conftest import make_model, snapshot
from fastapi.testclient import TestClient

from threedbutler.folder_fixes import FixError, create_member_folders, plan_member_folders
from threedbutler.groups import read_group_record
from threedbutler.settings import Settings, save_settings
from threedbutler.sidecar import read_sidecar
from threedbutler.web.app import create_app

ROOT = Path(__file__).resolve().parent.parent
BASE = "http://127.0.0.1:8765"
GROUP_FILE = "3dbutler-group.json"
G_SAMPLES = "9a1e0c6e-0000-4000-8000-0000000005a1"
G_DUMMY = "9a1e0c6e-0000-4000-8000-00000000d013"
G_SHELF = "9a1e0c6e-0000-4000-8000-0000000005e1"
URL = "https://example.com/filament-samples"


def make_group(root, rel, id, **fields):
    directory = root / rel
    directory.mkdir(parents=True, exist_ok=True)
    data = {"schema_version": 1, "id": id, "title": directory.name, "created_at": "2026-01-01T00:00:00+00:00",
            "updated_at": "2026-01-01T00:00:00+00:00", **fields}
    (directory / GROUP_FILE).write_text(json.dumps(data), encoding="utf-8")
    return directory


def webloc(path, url):
    path.write_text('<?xml version="1.0" encoding="UTF-8"?>\n<plist version="1.0"><dict><key>URL</key>'
                    f"<string>{url}</string></dict></plist>\n", encoding="utf-8")


@pytest.fixture
def samples(library):
    """The user's case: one SCAD file and a link file of the group, two members."""
    group = make_group(library, "Printing/Filament/Samples", G_SAMPLES,
                       file_info={"FilamentTester.scad": {"part": "Generator"}})
    (group / "FilamentTester.scad").write_text("cube(10);", encoding="utf-8")
    webloc(group / "Filament Samples.webloc", URL)
    make_model(library, "Printing/Filament/Samples/Box", files=("box.stl",))
    make_model(library, "Printing/Filament/Samples/Sample Tiles", files=("card.stl",))
    return group


@pytest.fixture
def dummy(library):
    group = make_group(library, "Toys & Gaming/Miniatures/Droid7", G_DUMMY, preview_file="droid7.3mf")
    for name in ("droid7.3mf", "droid7.stl", "droid7.txt", "base.stl", "notes.txt"):
        (group / name).write_bytes(b"data")
    webloc(group / "Droid.webloc", URL)
    make_model(library, "Toys & Gaming/Miniatures/Droid7/Core", files=("frame.stl",))
    return group


# --- planning and moving (OWN-02 to OWN-05, OWN-08) -----------------------------------------------------

def test_plan_for_the_samples_group(samples):
    """OWN-02, OWN-03: one member; the link file goes along because only one member is created."""
    assert plan_member_folders(samples) == [("FilamentTester", ["Filament Samples.webloc", "FilamentTester.scad"])]


def test_samples_become_a_member(samples):
    """AC-1, AC-2 (OWN-02 to OWN-04)."""
    created = create_member_folders(samples)
    member = samples / "FilamentTester"
    assert created == [member]
    assert (member / "FilamentTester.scad").is_file()
    assert (member / "Filament Samples.webloc").is_file()
    assert not (samples / "FilamentTester.scad").exists()
    record = read_sidecar(member)
    assert record.title == "FilamentTester"
    assert record.source_urls == [URL]
    assert record.keywords == []  # Q-202: no "auto-adopted"
    assert record.file_info == {"FilamentTester.scad": {"part": "Generator"}}  # SPEC-027, taken over
    assert read_group_record(samples).file_info == {}
    assert (samples / "Box" / "3dbutler.json").is_file()  # existing members untouched


def test_several_members_by_name(dummy):
    """AC-3 (OWN-02): grouped by name without extension; other files stay, link files too (OWN-03)."""
    assert plan_member_folders(dummy) == [("base", ["base.stl"]),
                                         ("droid7", ["droid7.3mf", "droid7.stl", "droid7.txt"])]
    create_member_folders(dummy)
    assert sorted(p.name for p in (dummy / "droid7").iterdir()) == [
        "3dbutler.json", "droid7.3mf", "droid7.stl", "droid7.txt"]
    assert (dummy / "notes.txt").is_file() and (dummy / "Droid.webloc").is_file()
    assert read_sidecar(dummy / "base").source_urls == []


def test_collision_with_existing_member(dummy, library):
    """AC-4 (OWN-02): an existing folder is never merged into."""
    make_model(library, "Toys & Gaming/Miniatures/Droid7/Base", files=("old.stl",))
    before = snapshot(dummy / "Base")
    names = [name for name, _ in plan_member_folders(dummy)]
    assert names == ["base (2)", "droid7"]
    create_member_folders(dummy)
    assert snapshot(dummy / "Base") == before
    assert (dummy / "base (2)" / "base.stl").is_file()


def test_chosen_thumbnail_follows(dummy):
    """AC-5 (OWN-05)."""
    create_member_folders(dummy)
    assert read_group_record(dummy).preview_file == "droid7/droid7.3mf"


def test_group_without_own_files_stays_a_group(samples):
    """OWN-08."""
    (samples / "Filament Samples.webloc").unlink()
    create_member_folders(samples)
    assert (samples / GROUP_FILE).is_file()
    assert read_group_record(samples).id == G_SAMPLES


def test_nothing_to_do_without_own_model_files(library):
    group = make_group(library, "Home/Slatwall/Shelf", G_SHELF)
    (group / "notes.txt").write_text("x", encoding="utf-8")
    make_model(library, "Home/Slatwall/Shelf/Cloud", files=("cloud.stl",))
    assert plan_member_folders(group) == []


def test_a_failure_is_undone_and_reported(dummy, monkeypatch):
    """GRP-36 (Q-410; before: OWN-07)."""
    original = Path.rename

    def rename(self, target):
        if self.name == "droid7.stl":
            raise PermissionError(13, "Permission denied")
        return original(self, target)

    monkeypatch.setattr(Path, "rename", rename)
    with pytest.raises(FixError) as error:
        create_member_folders(dummy)
    message = str(error.value)
    assert "droid7.stl could not be moved into droid7" in message and "Nothing was changed." in message
    assert (dummy / "base.stl").is_file() and not (dummy / "base").exists()
    assert (dummy / "droid7.stl").is_file()


# --- the edit page (OWN-01, OWN-06, OWN-07) ---------------------------------------------------------------

@pytest.fixture
def client(config_dir, library, samples, dummy):
    make_group(library, "Home/Slatwall/Shelf", G_SHELF)
    make_model(library, "Home/Slatwall/Shelf/Cloud", files=("cloud.stl",))
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url=BASE)


def test_edit_page_offers_the_action(client):
    """OWN-01, OWN-06: the preview names the members, their files and what stays (SPEC-063 INE-17)."""
    assert f'href="/groups/{G_DUMMY}/member-folders"' in client.get(f"/groups/{G_DUMMY}/edit").text
    page = html.unescape(client.get(f"/groups/{G_DUMMY}/member-folders").text)
    assert "2 new members of the group “Droid7”, each in a folder of its own:" in page
    assert "<td>base</td><td>base.stl</td>" in page
    assert "<td>droid7</td><td>droid7.3mf, droid7.stl, droid7.txt</td>" in page
    assert "Staying with the group: Droid.webloc, notes.txt." in page


def test_preview_for_one_member(client):
    page = html.unescape(client.get(f"/groups/{G_SAMPLES}/member-folders").text)
    assert "1 new member of the group “Samples”, in a folder of its own:" in page
    assert "<td>FilamentTester</td><td>Filament Samples.webloc, FilamentTester.scad</td>" in page


def test_not_offered_without_own_model_files(client):
    """AC-7 (OWN-01)."""
    page = client.get(f"/groups/{G_SHELF}/edit").text
    assert "/member-folders" not in page


def test_run_from_the_edit_page(client, samples):
    """AC-1 through the web: the group page then lists three members."""
    response = client.post(f"/groups/{G_SAMPLES}/member-folders", follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == f"/groups/{G_SAMPLES}"
    page = html.unescape(client.get(f"/groups/{G_SAMPLES}").text)
    for title in ("Box", "FilamentTester", "Sample Tiles"):
        assert title in page
    assert "3 members" in html.unescape(client.get("/").text)
    member = read_sidecar(samples / "FilamentTester")
    assert client.get(f"/models/{member.id}").status_code == 200


def test_without_own_model_files_nothing_changes(client, library):
    before = snapshot(library)
    response = client.post(f"/groups/{G_SHELF}/member-folders", follow_redirects=False)
    assert response.status_code == 400
    assert snapshot(library) == before


def test_failure_is_reported_on_the_edit_page(client, dummy, monkeypatch):
    """OWN-07 through the web."""
    original = Path.rename

    def rename(self, target):
        if self.name == "droid7.stl":
            raise PermissionError(13, "Permission denied")
        return original(self, target)

    monkeypatch.setattr(Path, "rename", rename)
    response = client.post(f"/groups/{G_DUMMY}/member-folders")
    assert response.status_code == 500
    assert "droid7.stl could not be moved into droid7" in html.unescape(response.text)


def test_unknown_group(client):
    assert client.post("/groups/00000000-0000-4000-8000-000000000000/member-folders").status_code == 404


# --- version -------------------------------------------------------------------------------------------------

def test_version_and_release_notes():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert tuple(map(int, project["project"]["version"].split("."))) >= (0, 9, 2)
    metainfo = ROOT / "src" / "threedbutler" / "io.github.urskr.threedbutler-app.metainfo.xml"
    assert "0.9.2" in [r.get("version") for r in ET.parse(metainfo).getroot().iter("release")]
