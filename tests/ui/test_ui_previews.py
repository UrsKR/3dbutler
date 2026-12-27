"""The view and the thumbnails in a real browser (specs/areas/previews.md)."""

import os
import re
import struct
import zlib

import pytest
from browser import open_viewer
from conftest import make_model
from meshes import ascii_stl, binary_stl, obj, three_mf
from playwright.sync_api import expect

pytestmark = pytest.mark.ui

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8eb1"
NO_OBJECTS = "the file contains no objects"
NOT_STL = "it is not a readable STL file"
THUMBNAIL = re.compile(rf"/thumbnails/{ID}/[0-9a-f]{{32}}\.png$")


@pytest.fixture
def live_cube(tmp_path, serve):
    library = tmp_path / "library"
    directory = make_model(library, "Home/Cube", id=ID, files=())
    return serve(library), directory, tmp_path / "cache"


@pytest.fixture
def live_obj(tmp_path, serve):
    library = tmp_path / "library"
    directory = make_model(library, "Home/Shelf", id=ID, files=())
    return serve(library), directory


def png(width: int, height: int) -> bytes:
    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + b"\xff\x00\x00" * width for _ in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


@pytest.fixture
def live_photo(tmp_path, serve):
    library = tmp_path / "library"
    directory = make_model(library, "Home/Photo", id=ID, files=())
    return serve(library), directory, tmp_path / "cache"


@pytest.fixture
def live_hook(tmp_path, serve):
    library = tmp_path / "library"
    directory = make_model(library, "Hook", id=HOOK, files=())
    return serve(library), directory


def message(page):
    expect(page.locator(".viewer")).to_have_attribute("data-state", "error", timeout=15000)
    return page.locator(".viewer-status")


# --- 3D files (PRV-01, PRV-06, PRV-12) ----------------------------------------------------------------------

def test_binary_stl(page, live_cube):
    """AC-PRV-01, PRV-01, PRV-06: shown, rotatable with the mouse, 20 x 20 x 20 mm."""
    url, directory, _ = live_cube
    binary_stl(directory / "cube.stl")
    viewer = open_viewer(page, f"{url}/models/{ID}")
    expect(viewer.locator(".dimensions")).to_have_text("20 × 20 × 20 mm")
    canvas = viewer.locator("canvas")
    before = canvas.screenshot()
    box = canvas.bounding_box()
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    page.mouse.down()
    page.mouse.move(box["x"] + box["width"] / 2 + 120, box["y"] + box["height"] / 2 + 40, steps=8)
    page.mouse.up()
    page.wait_for_timeout(300)
    rotated = canvas.screenshot()
    assert rotated != before
    viewer.get_by_role("button", name="Reset view").click()  # PRV-01
    page.wait_for_timeout(300)
    assert canvas.screenshot() == before


def test_the_page_does_not_wait_for_a_large_file(page, live_cube):
    """AC-VIS-04 (Q-503): the delivery is held back, in place of a file of 250 MB."""
    url, directory, _ = live_cube
    binary_stl(directory / "cube.stl")
    held = []
    page.route("**/files/cube.stl*", held.append)
    page.goto(f"{url}/models/{ID}")
    expect(page.get_by_role("cell", name="cube.stl", exact=True)).to_be_visible()
    viewer = page.locator(".viewer")
    page.wait_for_timeout(300)
    assert held and viewer.get_attribute("data-state") != "ready"
    for route in held:
        route.continue_()
    expect(viewer).to_have_attribute("data-state", "ready", timeout=15000)


def test_ascii_stl(page, live_cube):
    """AC-PRV-01."""
    url, directory, _ = live_cube
    ascii_stl(directory / "cube.stl", size=12.5)
    viewer = open_viewer(page, f"{url}/models/{ID}")
    expect(viewer.locator(".dimensions")).to_have_text("12.5 × 12.5 × 12.5 mm")


def test_3mf_with_two_objects(page, live_cube):
    """AC-PRV-02 (PRV-01): both objects, side by side with a 10 mm gap."""
    url, directory, _ = live_cube
    three_mf(directory / "pair.3mf", offsets=((0, 0, 0), (30, 0, 0)))
    viewer = open_viewer(page, f"{url}/models/{ID}")
    expect(viewer).to_have_attribute("data-objects", "2")
    expect(viewer.locator(".dimensions")).to_have_text("50 × 20 × 20 mm")


@pytest.mark.parametrize(("unit", "size", "expected"), [
    ("centimeter", 2, "20 × 20 × 20 mm"),
    ("inch", 1, "25.4 × 25.4 × 25.4 mm"),
    ("micron", 20000, "20 × 20 × 20 mm"),
    ("meter", 0.02, "20 × 20 × 20 mm"),
    ("foot", 0.1, "30.5 × 30.5 × 30.5 mm"),
    (None, 20, "20 × 20 × 20 mm"),  # default: millimetre
    ("parsec", 20, "20 × 20 × 20 mm"),  # unknown values count as millimetres
])
def test_3mf_units(page, live_cube, unit, size, expected):
    """AC-PRV-03 (PRV-12)."""
    url, directory, _ = live_cube
    three_mf(directory / "cube.3mf", size=size, unit=unit)
    viewer = open_viewer(page, f"{url}/models/{ID}")
    expect(viewer.locator(".dimensions")).to_have_text(expected)


def test_obj_cube(page, live_obj):
    """AC-PRV-01: millimetres, as for STL; the position in space does not matter."""
    url, directory = live_obj
    obj(directory / "cube.obj", offset=(214, 235, 17))
    viewer = open_viewer(page, f"{url}/models/{ID}")
    expect(viewer.locator(".dimensions")).to_have_text("20 × 20 × 20 mm")


def test_obj_with_missing_material_file(page, live_obj):
    """AC-PRV-04: materials are ignored; a missing .mtl does not matter."""
    url, directory = live_obj
    obj(directory / "cube.obj", size=12.5, header="mtllib missing.mtl\nusemtl red")
    viewer = open_viewer(page, f"{url}/models/{ID}")
    expect(viewer.locator(".dimensions")).to_have_text("12.5 × 12.5 × 12.5 mm")


# --- another file in the view (PRV-11, IMG-05) --------------------------------------------------------------

def test_preview_icon_switches_file(page, live_cube):
    """PRV-11, DET-03."""
    url, directory, _ = live_cube
    three_mf(directory / "a.3mf")
    binary_stl(directory / "b.stl", size=10)
    viewer = open_viewer(page, f"{url}/models/{ID}")
    expect(viewer.locator(".dimensions")).to_have_text("20 × 20 × 20 mm")
    page.get_by_role("link", name="Preview b.stl").click()
    viewer = open_viewer(page, page.url)
    expect(viewer.locator(".dimensions")).to_have_text("10 × 10 × 10 mm")


def test_image_shown_in_the_view(page, live_photo):
    """AC-PRV-05, IMG-05: the image in the place of the 3D view."""
    url, directory, _ = live_photo
    (directory / "photo.png").write_bytes(png(40, 30))
    page.goto(f"{url}/models/{ID}")
    page.get_by_role("link", name="Preview photo.png").click()
    view = page.locator(".image-view")
    expect(view.get_by_role("img", name="photo.png")).to_be_visible()
    assert view.locator("img").evaluate("i => i.naturalWidth") == 40


# --- what cannot be shown (IMG-06) --------------------------------------------------------------------------

def test_broken_file_shows_message(page, live_cube):
    url, directory, _ = live_cube
    (directory / "broken.3mf").write_bytes(b"not a zip file")
    page.goto(f"{url}/models/{ID}")
    viewer = page.locator(".viewer")
    expect(viewer).to_have_attribute("data-state", "error", timeout=15000)
    expect(viewer.locator(".viewer-status")).to_have_text("broken.3mf could not be shown: it is not a readable 3MF file.")


def test_obj_without_faces_shows_message(page, live_obj):
    url, directory = live_obj
    (directory / "empty.obj").write_text("# nothing\n", encoding="ascii")
    page.goto(f"{url}/models/{ID}")
    viewer = page.locator(".viewer")
    expect(viewer).to_have_attribute("data-state", "error", timeout=15000)
    expect(viewer.locator(".viewer-status")).to_have_text("empty.obj could not be shown: the file contains no objects.")


def test_damaged_image_shows_a_message(page, live_photo):
    """IMG-06."""
    url, directory, _ = live_photo
    (directory / "photo.png").write_bytes(b"not an image")
    page.goto(f"{url}/models/{ID}?preview=photo.png")
    expect(page.locator(".image-view").get_by_role("status")).to_have_text(
        "photo.png could not be shown: it is not a readable image.")


@pytest.mark.parametrize(("content", "reason"), [
    (b"", NOT_STL), (b"This is no model at all, but a text. " * 5, NOT_STL), (b"x" * 80 + b"\2\0\0\0" + b"\0" * 60, NOT_STL),
    (b"x" * 80 + b"\0\0\0\0", NO_OBJECTS), (b"solid nothing\nendsolid nothing\n" + b" " * 80, NO_OBJECTS)])
def test_the_reason_in_plain_words(page, live_hook, content, reason):
    """AC-PRV-10: for STL files; the card keeps the neutral picture."""
    url, directory = live_hook
    (directory / "t.stl").write_bytes(content)
    page.goto(f"{url}/models/{HOOK}")
    expect(message(page)).to_have_text(f"t.stl could not be shown: {reason}.")
    with page.expect_console_message(lambda m: "no thumbnail for" in m.text):
        page.goto(url)
    expect(page.locator(".thumbnail")).to_have_class("thumbnail placeholder")


def test_without_3d_in_the_browser(page, live_hook):
    """AC-PRV-11."""
    url, directory = live_hook
    binary_stl(directory / "cube.stl")
    page.add_init_script("""const original = HTMLCanvasElement.prototype.getContext;
        HTMLCanvasElement.prototype.getContext = function (kind, ...rest) {
          return kind.startsWith("webgl") ? null : original.call(this, kind, ...rest); };""")
    page.goto(f"{url}/models/{HOOK}")
    expect(message(page)).to_have_text("cube.stl could not be shown: this browser cannot show 3D views.")


def test_without_an_answer(page, live_hook):
    """IMG-06: 3D Butler was quit meanwhile."""
    url, directory = live_hook
    binary_stl(directory / "cube.stl")
    page.route("**/files/cube.stl", lambda route: route.abort())
    page.goto(f"{url}/models/{HOOK}")
    expect(message(page)).to_have_text("cube.stl could not be shown: 3D Butler did not answer.")


def test_a_damaged_image(page, live_hook):
    url, directory = live_hook
    (directory / "p.png").write_bytes(b"no image")
    page.goto(f"{url}/models/{HOOK}")
    expect(page.locator(".viewer-status")).to_have_text("p.png could not be shown: it is not a readable image.")


# --- thumbnails (DET-09, PRV-04, IMG-04) --------------------------------------------------------------------

def test_overview_creates_thumbnails(page, live_cube):
    """PRV-04, AC-PRV-22: created in the background, stored, and created anew after the file changed."""
    url, directory, cache = live_cube
    binary_stl(directory / "cube.stl")
    page.goto(url)
    image = page.locator(f'[data-model-id="{ID}"] img')
    expect(image).to_have_attribute("src", THUMBNAIL, timeout=15000)
    first = image.get_attribute("src")
    assert len(list(cache.rglob("*.png"))) == 1
    page.reload()
    expect(image).to_have_attribute("src", first)  # from the cache, not rendered again
    binary_stl(directory / "cube.stl", size=30)
    os.utime(directory / "cube.stl", ns=(2_000_000_000_000_000_000, 2_000_000_000_000_000_000))
    page.get_by_role("button", name="Rescan library").click()
    expect(image).not_to_have_attribute("src", first, timeout=15000)
    expect(image).to_have_attribute("src", THUMBNAIL, timeout=15000)
    assert len(list(cache.rglob("*.png"))) == 1  # PRV-04, PRV-13: the old one is gone


def test_use_as_thumbnail(page, live_cube):
    """AC-PRV-18 (DET-09, PRV-15): chosen in the view, marked in the file list, undone in its header line."""
    url, directory, _ = live_cube
    three_mf(directory / "a.3mf")
    binary_stl(directory / "b.stl", size=10)
    page.goto(f"{url}/models/{ID}?preview=b.stl")
    expect(page.locator("tr", has_text="a.3mf").get_by_role("img", name="Current thumbnail")).to_be_visible()
    expect(page.get_by_role("img", name="The thumbnail is chosen automatically")).to_be_visible()
    page.locator(".viewer").get_by_role("button", name="Use b.stl as thumbnail").click()
    expect(page).to_have_url(f"{url}/models/{ID}?preview=b.stl")
    expect(page.locator("tr", has_text="b.stl").get_by_role("img", name="Current thumbnail")).to_be_visible()
    expect(page.locator("tr", has_text="a.3mf").get_by_role("img", name="Current thumbnail")).to_have_count(0)
    expect(page.locator(".viewer").get_by_role("button", name="Use b.stl as thumbnail")).to_have_count(0)
    page.locator(".files-header").get_by_role("button", name="Choose the thumbnail automatically").click()
    expect(page).to_have_url(f"{url}/models/{ID}?preview=b.stl")
    expect(page.locator("tr", has_text="a.3mf").get_by_role("img", name="Current thumbnail")).to_be_visible()
    expect(page.locator(".viewer").get_by_role("button", name="Use b.stl as thumbnail")).to_be_visible()


def test_overview_thumbnail_from_obj(page, live_obj):
    """PRV-05: a model with only an OBJ file gets a thumbnail."""
    url, directory = live_obj
    obj(directory / "cube.obj")
    page.goto(url)
    expect(page.locator(f'[data-model-id="{ID}"] img')).to_have_attribute("src", THUMBNAIL, timeout=15000)


def test_overview_thumbnail_from_an_image(page, live_photo):
    """IMG-04: a scaled copy in the cache; the image itself stays unchanged."""
    url, directory, cache = live_photo
    original = png(800, 200)
    (directory / "photo.png").write_bytes(original)
    page.goto(url)
    image = page.locator(f'[data-model-id="{ID}"] img')
    expect(image).to_have_attribute("src", THUMBNAIL, timeout=15000)
    stored = list(cache.rglob("*.png"))
    assert len(stored) == 1
    width, height = struct.unpack(">II", stored[0].read_bytes()[16:24])
    assert (width, height) == (400, 300)
    assert (directory / "photo.png").read_bytes() == original
