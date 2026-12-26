"""Step 25b: the name of a model or group in place, with the preview of a rename (SPEC-063 INE-08)."""

import json
import re

import pytest
from conftest import make_model, snapshot
from fastapi.testclient import TestClient

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e81"
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e82"
CLOUD = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e83"
ADDRESSES = [f"/models/{HOOK}", f"/groups/{SHELF}"]


@pytest.fixture
def web(config_dir, library):
    make_model(library, "Home/Hook", id=HOOK, files=("Hook.stl", "Hook.pdf"))
    make_model(library, "Home/Taken", files=("Taken.stl",))
    make_model(library, "Home/Shelf/Cloud", id=CLOUD, files=("Cloud.stl",))
    folder = library / "Home" / "Shelf"
    (folder / "Shelf.stl").write_bytes(b"solid x\nendsolid x\n")
    data = {"schema_version": 1, "id": SHELF, "title": "Shelf", "created_at": "2026-01-01T00:00:00+00:00",
            "updated_at": "2026-01-01T00:00:00+00:00"}
    (folder / "3dbutler-group.json").write_text(json.dumps(data), encoding="utf-8")
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir), base_url="http://127.0.0.1:8765", follow_redirects=False)


def ask(web, address, title):
    """What the panel does: the stored title, then the typed one."""
    offered = web.get(f"{address}/fields/title").json()
    return web.post(f"{address}/fields/title", data={"value": title, "fingerprint": offered["fingerprint"]})


def form_of(page):
    return dict(re.findall(r'<input type="hidden" name="(\w+)" value="([^"]*)">', page))


def test_the_stored_title_is_offered(web):
    assert [web.get(f"{a}/fields/title").json()["value"] for a in ADDRESSES] == ["Hook", "Shelf"]


def test_a_rename_is_previewed_first(web, library):
    """AC-5: nothing is changed before the preview is confirmed."""
    before = snapshot(library)
    address = ask(web, ADDRESSES[0], " Wall hook ").json()["preview"]
    page = web.get(address).text
    assert "Folder Wall hook" in page and "Wall hook.stl" in page and "Wall hook.pdf" in page
    assert snapshot(library) == before
    answer = web.post(f"{ADDRESSES[0]}/rename", data=form_of(page), headers={"X-Dialog": "1"})
    assert answer.status_code == 204 and answer.headers["x-location"] == ADDRESSES[0]
    folder = library / "Home" / "Wall hook"
    assert sorted(p.name for p in folder.iterdir()) == ["3dbutler.json", "Wall hook.pdf", "Wall hook.stl"]
    assert "<h1>Wall hook</h1>" in web.get(ADDRESSES[0]).text


def test_a_group_and_its_members(web, library):
    """AC-7: the members keep their names."""
    page = web.get(ask(web, ADDRESSES[1], "Rack").json()["preview"]).text
    web.post(f"{ADDRESSES[1]}/rename", data=form_of(page))
    assert (library / "Home/Rack/Rack.stl").is_file() and (library / "Home/Rack/Cloud/Cloud.stl").is_file()
    assert "<h1>Rack</h1>" in web.get(ADDRESSES[1]).text


def test_no_preview_when_no_name_changes(web, library):
    """A title that differs only in what a folder name cannot hold."""
    page = web.get(ask(web, ADDRESSES[0], "Hook-1").json()["preview"]).text
    web.post(f"{ADDRESSES[0]}/rename", data=form_of(page))
    before = snapshot(library / "Home" / "Hook-1")
    assert ask(web, ADDRESSES[0], "Hook:1").json() == {"saved": True}
    after = snapshot(library / "Home" / "Hook-1")
    before.pop("3dbutler.json"), after.pop("3dbutler.json")
    assert after == before and "<h1>Hook:1</h1>" in web.get(ADDRESSES[0]).text


def test_the_same_title_changes_nothing(web, library):
    before = snapshot(library)
    assert ask(web, ADDRESSES[0], "Hook").json() == {"saved": True} and snapshot(library) == before


@pytest.mark.parametrize("address", ADDRESSES)
@pytest.mark.parametrize("title", ["", "  ", "..."])
def test_a_name_is_needed(web, library, address, title):
    """MOD-02; a name of which nothing is left for the folder."""
    before = snapshot(library)
    answer = ask(web, address, title)
    assert answer.status_code == 400 and answer.json()["error"] and snapshot(library) == before


def test_a_conflict(web, library):
    """AC-6."""
    before = snapshot(library)
    page = web.get(ask(web, ADDRESSES[0], "Taken").json()["preview"]).text
    assert "already exists" in page and "Rename and save" not in page
    forced = {"title": "Taken", "fingerprint": web.get(f"{ADDRESSES[0]}/fields/title").json()["fingerprint"],
              "signature": "x"}
    assert "already exists" in web.post(f"{ADDRESSES[0]}/rename", data=forced).text
    assert snapshot(library) == before


def test_changed_elsewhere(web, library):
    """MOD-09: in the panel and in the preview."""
    offered = web.get(f"{ADDRESSES[0]}/fields/title").json()["fingerprint"]
    page = web.get(ask(web, ADDRESSES[0], "Wall hook").json()["preview"]).text
    path = library / "Home/Hook/3dbutler.json"
    path.write_text(path.read_text(encoding="utf-8").replace('"title"', '"license": "CC0", "title"'), encoding="utf-8")
    answer = web.post(f"{ADDRESSES[0]}/fields/title", data={"value": "Wall hook", "fingerprint": offered})
    assert answer.status_code == 409
    answer = web.post(f"{ADDRESSES[0]}/rename", data=form_of(page))
    assert answer.status_code == 409 and "Nothing was" in answer.text and (library / "Home/Hook/Hook.stl").is_file()


def test_other_files_than_previewed(web, library):
    """SPEC-001 D-1: only what was shown is carried out; otherwise the new preview is shown."""
    page = web.get(ask(web, ADDRESSES[0], "Wall hook").json()["preview"]).text
    (library / "Home/Hook/Hook.3mf").write_bytes(b"x")
    answer = web.post(f"{ADDRESSES[0]}/rename", data=form_of(page))
    assert answer.status_code == 200 and "Wall hook.3mf" in answer.text and (library / "Home/Hook/Hook.stl").is_file()
    assert web.post(f"{ADDRESSES[0]}/rename", data=form_of(answer.text)).status_code == 303
    assert (library / "Home/Wall hook/Wall hook.3mf").is_file()


def test_unknown_entries(web):
    assert web.get("/models/none/rename?title=x").status_code == 404
    assert web.post("/groups/none/rename", data={"title": "x"}).status_code == 404
    assert web.get(f"/other/{HOOK}/rename?title=x").status_code == 404
