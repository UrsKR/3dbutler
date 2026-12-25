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
    dummy = folder(source, "Toys & Gaming/Miniatures/Droid7", "droid7.3mf")
    for name in ("Core", "Fitted Torso", "Gear Set"):
        folder(dummy, name, "part.stl")
    for name in ("4mm Hooks Spacer", "Cloud"):
        folder(source, f"Home/Slatwall/Shelf/{name}", "shelf.stl")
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
    page.get_by_text("Add", exact=True).click()  # OVR-17
    page.get_by_role("link", name="Add folder").click()
    page.get_by_label("Folder", exact=True).fill(str(path))
    page.get_by_role("button", name="Continue").click()


def test_import_droid7_as_group(page, live):
    """AC-18 (GRP-27, GRP-31)."""
    url, library, source = live
    open_import(page, url, source / "Toys & Gaming" / "Miniatures" / "Droid7")
    page.get_by_role("radio", name="A group of related models").check()  # SPEC-050 CLN-18: asked since step 20e
    expect(page.get_by_text("3 members: Core, Fitted Torso, Gear Set")).to_be_visible()
    page.get_by_role("button", name="Add folder").click()
    expect(page.get_by_role("heading", name="Import finished")).to_be_visible()
    expect(page.get_by_role("status")).to_contain_text("1 group was imported: Droid7 (3 members)")
    group = library / "Toys & Gaming" / "Miniatures" / "Droid7"
    assert json.loads((group / "3dbutler-group.json").read_text(encoding="utf-8"))["title"] == "Droid7"
    assert (group / "droid7.3mf").exists()


def test_import_shelf_as_one_group(page, live):
    """AC-19 (GRP-28)."""
    url, library, source = live
    open_import(page, url, source / "Home" / "Slatwall" / "Shelf")
    expect(page.get_by_role("heading", name="2 folders found")).to_be_visible()
    page.get_by_text("Options", exact=True).click()  # SPEC-050 CLN-19
    page.get_by_label("Import as one group named “Shelf”").check()
    page.get_by_role("button", name="Update list").click()
    expect(page.get_by_label("Title")).to_have_value("Shelf")
    expect(page.get_by_label("Category", exact=True)).to_have_value("Home / Slatwall")  # SPEC-048 DEP-06
    page.get_by_role("button", name="Import selected folders").click()
    expect(page.get_by_role("status")).to_contain_text("1 group was imported: Shelf (2 members)")
    group = library / "Home" / "Slatwall" / "Shelf"
    assert sorted(p.name for p in group.iterdir() if p.is_dir()) == ["4mm Hooks Spacer", "Cloud"]
