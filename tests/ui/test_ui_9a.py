"""Step 9a in a real browser: OBJ in the 3D view and as thumbnail (SPEC-020 OBJ-02, OBJ-05; AC-2, AC-3).

Smoke tests only (Q-027): the file loads and the dimensions are right.
"""

import re
import socket
import threading
import time

import pytest
import uvicorn
from conftest import make_model
from meshes import obj
from playwright.sync_api import expect

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

pytestmark = pytest.mark.ui
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
THUMBNAIL = re.compile(rf"/thumbnails/{ID}/[0-9a-f]{{32}}\.png$")


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    directory = make_model(library, "Home/Shelf", id=ID, files=())
    config = tmp_path / "config"
    save_settings(config, Settings(library))
    port = free_port()
    app = create_app(config, cache_dir=tmp_path / "cache")
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}", directory
    server.should_exit = True
    thread.join(timeout=5)


def open_viewer(page, url):
    page.goto(url)
    viewer = page.locator(".viewer")
    expect(viewer).to_have_attribute("data-state", "ready", timeout=15000)
    return viewer


def test_obj_cube(page, live):
    """AC-2: millimetres, as for STL (Q-194); the position in space does not matter."""
    url, directory = live
    obj(directory / "cube.obj", offset=(214, 235, 17))
    viewer = open_viewer(page, f"{url}/models/{ID}")
    expect(viewer.locator(".dimensions")).to_have_text("20 × 20 × 20 mm")


def test_obj_with_missing_material_file(page, live):
    """AC-3: materials are ignored; a missing .mtl does not matter."""
    url, directory = live
    obj(directory / "cube.obj", size=12.5, header="mtllib missing.mtl\nusemtl red")
    viewer = open_viewer(page, f"{url}/models/{ID}")
    expect(viewer.locator(".dimensions")).to_have_text("12.5 × 12.5 × 12.5 mm")


def test_obj_without_faces_shows_message(page, live):
    url, directory = live
    (directory / "empty.obj").write_text("# nothing\n", encoding="ascii")
    page.goto(f"{url}/models/{ID}")
    viewer = page.locator(".viewer")
    expect(viewer).to_have_attribute("data-state", "error", timeout=15000)
    expect(viewer.locator(".viewer-status")).to_have_text("empty.obj could not be shown: the file contains no objects.")


def test_overview_thumbnail_from_obj(page, live):
    """OBJ-05: a model with only an OBJ file gets a thumbnail."""
    url, directory = live
    obj(directory / "cube.obj")
    page.goto(url)
    expect(page.locator(f'[data-model-id="{ID}"] img')).to_have_attribute("src", THUMBNAIL, timeout=15000)
