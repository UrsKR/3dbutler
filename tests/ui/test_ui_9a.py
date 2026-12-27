"""Step 9a in a real browser: OBJ in the 3D view and as thumbnail (SPEC-020 OBJ-02, OBJ-05; AC-2, AC-3).

Smoke tests only (Q-027): the file loads and the dimensions are right.
"""

import re

import pytest
from browser import open_viewer
from conftest import make_model
from meshes import obj
from playwright.sync_api import expect

pytestmark = pytest.mark.ui
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
THUMBNAIL = re.compile(rf"/thumbnails/{ID}/[0-9a-f]{{32}}\.png$")


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    directory = make_model(library, "Home/Shelf", id=ID, files=())
    return serve(library), directory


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
