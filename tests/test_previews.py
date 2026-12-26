"""Previews and thumbnails (specs/areas/previews.md): the corrections of version 1.4.8 (Q-457, Q-460 to Q-462)."""

import json
import re
from html import unescape

import pytest
from conftest import STL_BYTES, make_model
from fastapi.testclient import TestClient
from meshes import fcstd, png_image
from test_step_14b import gcode

from threedbutler import preview
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8ea1"
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8ea2"
RED, BLUE = png_image(rgb=(200, 0, 0)), png_image(rgb=(0, 0, 200))
STORED = "otherwise first image, otherwise a picture stored in a G-code or CAD file"


@pytest.fixture
def web(library, config_dir):
    save_settings(config_dir, Settings(library_root=library))
    return TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url="http://127.0.0.1:8765",
                      follow_redirects=False)


@pytest.fixture
def small_limit(monkeypatch):
    """What counts as a large file, so that no test needs 300 MB."""
    monkeypatch.setattr(preview, "PREVIEW_LIMIT", 100)
    return STL_BYTES * 10


def group(library, **fields):
    make_model(library, "Shelf/Hook", id=HOOK, files=())
    (library / "Shelf/3dbutler-group.json").write_text(json.dumps({
        "schema_version": 1, "id": SHELF, "title": "Shelf", "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00", **fields}), encoding="utf-8")
    return library / "Shelf"


def card(web):
    """The thumbnail of the only card: what it shows or what it is made from, otherwise "neutral"."""
    image = re.search(r'<img class="thumbnail[^>]*>', web.get("/").text)[0]
    if made_from := re.search('data-thumb-source="([^"]*)"', image):
        return made_from[1]
    return "neutral" if "placeholder" in image else unescape(re.search('src="([^"]*)"', image)[1])


def view(web, address):
    """What the view shows at first, and the marked rows."""
    page = web.get(address).text
    name = re.search(r'class="viewer-name" title="([^"]*)"', page)
    rows = [row for row in page.split("<tr>") if 'class="thumb-badge"' in row]
    return name and name[1], page, rows


def thumbnail_file(page):
    return re.sub("<[^>]*>", "", re.search("<dt>Thumbnail file</dt><dd>(.*?)</dd>", page)[1])


# --- stored pictures of groups (Q-457) --------------------------------------------------------------------------

@pytest.mark.parametrize("name", ["frame.FCStd", "Hook/lid.FCStd", "Hook/clip.gcode", "Hook/Parts/lid.FCStd"])
def test_a_stored_picture_for_a_group(web, library, name):
    """AC-PRV-17: on its card and its page, which marks the file."""
    path = group(library) / name
    path.parent.mkdir(exist_ok=True)
    path.write_text(gcode(), encoding="utf-8") if name.endswith("gcode") else fcstd(path, RED)
    address = card(web)
    assert address.startswith(f"/groups/{SHELF}/picture/{name}")
    picture = web.get(address)
    assert (picture.status_code, picture.headers["content-type"]) == (200, "image/png")
    shown, page, rows = view(web, f"/groups/{SHELF}")
    assert shown == name and f'src="/groups/{SHELF}/picture/{name}"' in page
    assert len(rows) == 1 and name.split("/")[-1] in rows[0]


def test_the_order_of_stored_pictures_in_a_group(web, library):
    """GRP-14: the group's own first, then the members'; and only if there is nothing else."""
    folder = group(library)
    fcstd(folder / "frame.FCStd", RED)
    (folder / "Hook/clip.gcode").write_text(gcode(), encoding="utf-8")
    assert card(web).endswith("/frame.FCStd")
    (folder / "Hook/photo.png").write_bytes(BLUE)
    web.post("/rescan")
    assert card(web) == f"/groups/{SHELF}/files/Hook/photo.png"


def test_only_what_can_be_chosen_is_offered_for_a_group(web, library):
    """DET-09: the picture of a CAD file is shown, but not offered as thumbnail; that of a G-code file is."""
    folder = group(library)
    fcstd(folder / "frame.FCStd", RED)
    assert "as thumbnail" not in web.get(f"/groups/{SHELF}").text
    (folder / "frame.FCStd").unlink()
    (folder / "clip.gcode").write_text(gcode(), encoding="utf-8")
    web.post("/rescan")
    assert "Use clip.gcode as thumbnail" in web.get(f"/groups/{SHELF}").text


def test_a_file_without_a_picture_has_none(web, library):
    folder = group(library)
    fcstd(folder / "frame.FCStd")
    assert card(web) == "neutral"
    assert web.get(f"/groups/{SHELF}/picture/frame.FCStd").status_code == 404


# --- large files (Q-460) ----------------------------------------------------------------------------------------

def test_large_files_are_passed_over(web, library, small_limit):
    """AC-PRV-15: for models and groups, on the card and on the page."""
    folder = group(library)
    (folder / "a.3mf").write_bytes(small_limit)
    (folder / "Hook/b.stl").write_bytes(STL_BYTES)
    (folder / "Hook/a.3mf").write_bytes(small_limit)
    assert card(web) == f"/groups/{SHELF}/files/Hook/b.stl"
    assert view(web, f"/groups/{SHELF}")[0] == "Hook/b.stl"
    shown, page, rows = view(web, f"/models/{HOOK}")
    assert shown == "b.stl" and "Show preview" not in page and "b.stl" in rows[0]


@pytest.mark.parametrize(("other", "shown"), [("photo.png", "/files/photo.png"), ("lid.FCStd", "/picture/lid.FCStd")])
def test_images_and_stored_pictures_before_large_files(web, library, small_limit, other, shown):
    """PRV-05."""
    directory = make_model(library, "Hook", id=HOOK, files=())
    (directory / "a.3mf").write_bytes(small_limit)
    (directory / other).write_bytes(RED) if other == "photo.png" else fcstd(directory / other, RED)
    assert shown in card(web)
    assert view(web, f"/models/{HOOK}")[0] == other
    assert "Show preview" in view(web, f"/models/{HOOK}?preview=a.3mf")[1]


def test_a_large_file_that_is_alone_or_chosen(web, library, small_limit):
    """PRV-03, PRV-07: the neutral picture on the card, "Show preview" on the page."""
    directory = make_model(library, "Hook", id=HOOK, files=())
    (directory / "a.3mf").write_bytes(small_limit)
    assert card(web) == "neutral" and "Show preview" in view(web, f"/models/{HOOK}")[1]
    (directory / "b.stl").write_bytes(STL_BYTES)
    web.post("/rescan")
    assert card(web).endswith("b.stl")
    web.post(f"/models/{HOOK}/thumbnail-file", data={"name": "a.3mf"})
    assert card(web) == "neutral" and view(web, f"/models/{HOOK}")[0] == "a.3mf"


# --- a chosen file that is gone (Q-461) -------------------------------------------------------------------------

@pytest.mark.parametrize("kind", ["model", "group"])
def test_a_chosen_file_that_is_gone(web, library, kind):
    """AC-PRV-20."""
    if kind == "group":
        folder, address = group(library, preview_file="old.stl"), f"/groups/{SHELF}"
    else:
        folder, address = make_model(library, "Hook", id=HOOK, files=(), preview_file="old.stl"), f"/models/{HOOK}"
    (folder / "a.stl").write_bytes(STL_BYTES)
    page = web.get(address).text
    assert "old.stl" not in page and thumbnail_file(page) == "automatic"
    (folder / "old.stl").write_bytes(STL_BYTES)
    web.post("/rescan")
    assert thumbnail_file(web.get(address).text) == "old.stl" and card(web).endswith("old.stl")


# --- the automatic order in words (Q-462) -----------------------------------------------------------------------

def test_the_order_names_stored_pictures(web, library):
    """AC-PRV-21."""
    make_model(library, "Hook", id=HOOK)
    page = web.get(f"/models/{HOOK}").text
    assert f"The thumbnail is chosen automatically: first 3MF, otherwise first STL, otherwise first OBJ, {STORED}\"" in page


def test_the_order_is_shown_for_a_stored_picture(web, library):
    """PRV-15: also if there is nothing else; without any thumbnail there is no icon."""
    directory = make_model(library, "Hook", id=HOOK, files=())
    fcstd(directory / "lid.FCStd", RED)
    assert STORED in web.get(f"/models/{HOOK}").text
    fcstd(directory / "lid.FCStd")
    assert "auto-thumbnail" not in web.get(f"/models/{HOOK}").text
