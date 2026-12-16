"""Step 5b in a real browser: importing groups (SPEC-014 GRP-27, GRP-28, GRP-31; AC-18, AC-19)."""

import json
import socket
import threading
import time

import pytest
import uvicorn
from conftest import STL_BYTES
from playwright.sync_api import expect

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

pytestmark = pytest.mark.ui


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def folder(base, rel, *files):
    directory = base / rel
    directory.mkdir(parents=True, exist_ok=True)
    for name in files:
        (directory / name).write_bytes(STL_BYTES)
    return directory


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    library.mkdir()
    source = tmp_path / "3D Models"
    dummy = folder(source, "Toys & Gaming/Miniatures/Dummy13", "dummy13.3mf")
    for name in ("Core", "Feminine Torso", "Gym Equipment"):
        folder(dummy, name, "part.stl")
    for name in ("4dot8mm Hooks Clearance", "Cloud"):
        folder(source, f"Home/Skadis/Shelf/{name}", "shelf.stl")
    config = tmp_path / "config"
    save_settings(config, Settings(library))
    port = free_port()
    app = create_app(config, cache_dir=tmp_path / "cache")
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}", library, source
    server.should_exit = True
    thread.join(timeout=5)


def open_import(page, url, path):
    page.goto(f"{url}/")
    page.get_by_text("Import", exact=True).click()  # OVR-17
    page.get_by_role("link", name="Import folder").click()
    page.get_by_label("Folder").fill(str(path))
    page.get_by_role("button", name="Show preview").click()


def test_import_dummy13_as_group(page, live):
    """AC-18 (GRP-27, GRP-31)."""
    url, library, source = live
    open_import(page, url, source / "Toys & Gaming" / "Miniatures" / "Dummy13")
    expect(page.get_by_text("Group with 3 members")).to_be_visible()
    expect(page.get_by_role("cell", name="Feminine Torso")).to_be_visible()
    page.get_by_role("button", name="Import", exact=True).click()
    expect(page.get_by_role("heading", name="Import finished")).to_be_visible()
    expect(page.get_by_role("status")).to_contain_text("1 group was imported: Dummy13 (3 members)")
    group = library / "Toys & Gaming" / "Miniatures" / "Dummy13"
    assert json.loads((group / "3dbutler-group.json").read_text(encoding="utf-8"))["title"] == "Dummy13"
    assert (group / "dummy13.3mf").exists()


def test_import_shelf_as_one_group(page, live):
    """AC-19 (GRP-28)."""
    url, library, source = live
    open_import(page, url, source / "Home" / "Skadis" / "Shelf")
    expect(page.get_by_role("heading", name="2 folders found")).to_be_visible()
    page.get_by_label("Import as one group named “Shelf”").check()
    page.get_by_role("button", name="Update list").click()
    expect(page.get_by_label("Title")).to_have_value("Shelf")
    expect(page.get_by_label("Subcategory")).to_have_value("Skadis")
    page.get_by_role("button", name="Import selected folders").click()
    expect(page.get_by_role("status")).to_contain_text("1 group was imported: Shelf (2 members)")
    group = library / "Home" / "Skadis" / "Shelf"
    assert sorted(p.name for p in group.iterdir() if p.is_dir()) == ["4dot8mm Hooks Clearance", "Cloud"]
