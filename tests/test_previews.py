"""The view on the details page (specs/areas/previews.md, PRV-01 to PRV-12, IMG-05, FCP-02)."""

import re
import struct
import zlib
from html import unescape

import pytest
from conftest import STL_BYTES, client_for, make_group, make_model
from meshes import LARGE, binary_stl, fcstd, gcode, obj
from project_files import ROOT

from threedbutler.library import list_files
from threedbutler.preview import (
    PREVIEW_LIMIT,
    file_in_view,
    is_previewable,
    preview_format,
    thumbnail_source,
)
from threedbutler.sidecar import read_sidecar

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
GROUP = "9a1e0c6e-0000-4000-8000-00000000d013"
MEMBER = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e72"
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8ea1"
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8ea2"
G_DUMMY = "9a1e0c6e-0000-4000-8000-00000000d013"
G_SHELF = "9a1e0c6e-0000-4000-8000-0000000005e1"
CORE = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
GYM = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e72"
STATIC = ROOT / "src" / "threedbutler" / "web" / "static"


@pytest.fixture
def cache_dir(tmp_path):
    return tmp_path / "cache"


@pytest.fixture
def cached_client(config_dir, library, cache_dir):
    return client_for(config_dir, library, cache_dir=cache_dir)


def viewer(page_text):
    start = page_text.index('class="viewer')
    return page_text[start:page_text.index("</section>", start)]


def view(web, address):
    """What the view shows at first, and the marked rows."""
    page = web.get(address).text
    name = re.search(r'class="viewer-name" title="([^"]*)"', page)
    rows = [row for row in page.split("<tr>") if 'thumb-badge"' in row]
    return name and name[1], page, rows


def png(width: int = 2, height: int = 1) -> bytes:
    """A small valid PNG."""
    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + b"\xff\x00\x00" * width for _ in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def model(library, rel="Home/Shelf", files=(), images=(), **fields):
    directory = make_model(library, rel, id=fields.pop("id", ID), files=files, **fields)
    for name in images:
        (directory / name).write_bytes(png())
    return directory


def write(directory, name, text):
    directory.mkdir(parents=True, exist_ok=True)
    (directory / name).write_text(text, encoding="utf-8")
    return directory / name


@pytest.fixture
def gcode_client(config_dir, library):
    directory = make_model(library, "Desk/Clip", id=ID, files=())
    write(directory, "clip.gcode", gcode())
    return client_for(config_dir, library), directory


def group(library, **fields):
    make_model(library, "Shelf/Hook", id=HOOK, files=())
    return make_group(library, "Shelf", SHELF, **fields)


@pytest.fixture
def gcode_group_client(config_dir, library):
    group = make_group(library, "Desk/Organisers", GROUP)
    member = make_model(library, "Desk/Organisers/Clip", id=MEMBER, files=("clip.stl",))
    write(member, "clip.gcode", gcode())
    write(group, "tray.gcode", gcode())
    write(member, "bare.gcode", "G28\n")
    return client_for(config_dir, library)


@pytest.fixture
def collection(library):
    """G-3 and G-1 as adopted groups, and two ordinary models."""
    dummy = make_group(library, "Toys & Gaming/Miniatures/Droid7", G_DUMMY, description="Print the 3MF.")
    (dummy / "droid7.3mf").write_bytes(b"3mf")
    make_model(library, "Toys & Gaming/Miniatures/Droid7/Core", id=CORE, files=("parts, frame.stl",),
               keywords=["auto-adopted"], updated_at="2026-03-01T00:00:00+00:00")
    make_model(library, "Toys & Gaming/Miniatures/Droid7/Fitted Torso", files=("frame.stl", "guide.pdf"),
               keywords=["auto-adopted"], creator_name="Lucky")
    make_model(library, "Toys & Gaming/Miniatures/Droid7/Gear Set", id=GYM, files=("gear setup.stl",),
               keywords=["auto-adopted"], creator_name="Polish guy", license="CC BY",
               source_urls=["https://www.printables.com/model/2"])
    make_group(library, "Home/Slatwall/Shelf", G_SHELF)
    for name in ("Cloud", "4mm Hooks Spacer", "5mm Hooks Spacer"):
        make_model(library, f"Home/Slatwall/Shelf/{name}", files=(f"{name} 80 x 80.stl",))
    make_model(library, "Home/Slatwall/Hook", files=("hook.stl",))
    make_model(library, "Home/Kitchen/Lid rack", files=("lid.3mf",), updated_at="2026-02-01T00:00:00+00:00")
    return library


@pytest.fixture
def collection_client(config_dir, collection, opener):
    return client_for(config_dir, collection, opener=opener)


def card_shows(web):
    """The thumbnail of the only card: what it shows or what it is made from, otherwise "neutral"."""
    image = re.search(r'<img class="thumbnail[^>]*>', web.get("/").text)[0]
    if made_from := re.search('data-thumb-source="([^"]*)"', image):
        return made_from[1]
    return "neutral" if "placeholder" in image else unescape(re.search('src="([^"]*)"', image)[1])


# --- the view (DET-03, PRV-06, PRV-11) ----------------------------------------------------------------------

def test_previewable_types():
    assert is_previewable("a.stl") and is_previewable("B.STL") and is_previewable("c.3MF")
    assert not is_previewable("d.FCStd") and not is_previewable("e.pdf") and not is_previewable("stl")


def test_file_in_view_follows_request(library):
    """PRV-11, DET-03."""
    directory = make_model(library, "Clip", id=ID, files=("a.3mf", "b.stl", "info.pdf"))
    record, files = read_sidecar(directory), list_files(directory)
    assert file_in_view(files, None, thumbnail_source(record, files)).name == "a.3mf"
    assert file_in_view(files, "b.stl", thumbnail_source(record, files)).name == "b.stl"
    assert file_in_view(files, "info.pdf", thumbnail_source(record, files)).name == "a.3mf"
    assert file_in_view(files, "../x.stl", thumbnail_source(record, files)).name == "a.3mf"


def test_details_page_shows_viewer(cached_client, library):
    """PRV-11, DET-03: the default file, with loading indicator, dimensions and reset view."""
    make_model(library, "Clip", id=ID, files=("b.stl", "a.3mf"))
    text = cached_client.get(f"/models/{ID}").text
    view = viewer(text)
    assert f'data-src="/models/{ID}/files/a.3mf"' in view and 'data-format="3mf"' in view
    assert 'role="status"' in view and "Loading a.3mf" in view
    assert 'class="dimensions"' in view and 'aria-label="Reset view"' in view
    assert text.index('class="viewer') < text.index('class="file-list"')
    assert 'type="importmap"' in text and "vendor/three/" in text


def test_preview_icons_in_file_rows(cached_client, library):
    """PRV-11, DET-03: not for CAD and other files; the current file is marked."""
    make_model(library, "Clip", id=ID, files=("b.stl", "a.3mf", "lid.FCStd", "info.pdf"))
    text = cached_client.get(f"/models/{ID}").text
    table = text[text.index("<table"):text.index("</table>")]
    assert 'href="?preview=b.stl" aria-label="Preview b.stl" title="Preview b.stl"' in table
    assert 'href="?preview=a.3mf" aria-current="true" aria-label="Preview a.3mf (current thumbnail)"' in table
    assert "Preview lid.FCStd" not in table and "Preview info.pdf" not in table


def test_choosing_another_file(cached_client, library):
    """PRV-11, DET-03: the link shows the chosen file; the group choice is kept."""
    make_model(library, "Clip", id=ID, files=("b.stl", "a.3mf"))
    view = viewer(cached_client.get(f"/models/{ID}?preview=b.stl").text)
    assert f'data-src="/models/{ID}/files/b.stl"' in view and 'data-format="stl"' in view
    assert f'data-src="/models/{ID}/files/a.3mf"' in viewer(cached_client.get(f"/models/{ID}?preview=nope.stl").text)


def test_details_without_previewable_file(cached_client, library):
    """AC-PRV-08 (DET-03)."""
    make_model(library, "Clip", id=ID, files=("lid.FCStd",))
    view = viewer(cached_client.get(f"/models/{ID}").text)
    assert "placeholder.svg" in view and "data-src" not in view
    assert "No 3D preview: this model has no STL, 3MF or OBJ file." in view


# --- OBJ files (PRV-01) -------------------------------------------------------------------------------------

def test_obj_is_previewable():
    assert is_previewable("a.obj") and is_previewable("A.OBJ")
    assert preview_format("a.Obj") == "obj"
    assert not is_previewable("a.mtl")


def test_details_page_shows_obj_in_the_viewer(client, library):
    directory = make_model(library, "Shelf", id=ID, files=())
    obj(directory / "shelf.obj")
    text = unescape(client.get(f"/models/{ID}").text)
    assert 'data-format="obj"' in text
    assert 'aria-label="Preview shelf.obj (current thumbnail)"' in text
    assert client.get(f"/models/{ID}/files/shelf.obj").status_code == 200


# --- images in the view (IMG-05) ----------------------------------------------------------------------------

def test_image_rows_have_the_preview_icon(client, library):
    model(library, files=("part.stl",), images=("photo.webp",))
    page = client.get(f"/models/{ID}").text
    assert 'aria-label="Preview photo.webp"' in page


def test_preview_of_an_image_in_the_view(client, library):
    """AC-PRV-05: the image in the place of the 3D view, with the choice as thumbnail."""
    model(library, files=("part.stl",), images=("photo.webp",))
    page = client.get(f"/models/{ID}?preview=photo.webp").text
    view = page.split('<section class="viewer', 1)[1].split("</section>", 1)[0]
    assert f'<img src="/models/{ID}/files/photo.webp"' in view
    assert "data-src" not in view  # no 3D loading
    assert 'aria-label="Use photo.webp as thumbnail"' in view


def test_image_as_only_preview_is_shown_first(client, library):
    model(library, images=("photo.png",))
    view = client.get(f"/models/{ID}").text.split('<section class="viewer', 1)[1].split("</section>", 1)[0]
    assert f'<img src="/models/{ID}/files/photo.png"' in view


def test_group_page_image_preview(client, library):
    make_group(library, "Toys/Minis/Knights", GROUP)
    model(library, "Toys/Minis/Knights/Knight", id=MEMBER, files=("knight.stl",), images=("knight.png",))
    page = client.get(f"/groups/{GROUP}?preview=Knight/knight.png").text
    assert 'aria-label="Preview knight.png"' in page
    view = page.split('<section class="viewer', 1)[1].split("</section>", 1)[0]
    assert f'<img src="/groups/{GROUP}/files/Knight/knight.png"' in view


# --- G-code pictures in the view (PRV-11, FCP-02) -----------------------------------------------------------

def test_gcode_row_with_picture_has_the_preview_icon(gcode_client):
    """AC-PRV-06, PRV-11, FCP-02."""
    gcode_client, directory = gcode_client
    (directory / "clip.stl").write_bytes(STL_BYTES)
    write(directory, "bare.gcode", "G28\n")
    gcode_client.post("/rescan", data={"next": "/"})
    page = gcode_client.get(f"/models/{ID}").text
    assert 'aria-label="Preview clip.gcode"' in page
    assert 'aria-label="Preview bare.gcode"' not in page  # no picture, no icon


def test_preview_of_the_gcode_picture(gcode_client):
    """AC-PRV-06: the picture in place of the 3D view; the STL stays the thumbnail."""
    gcode_client, directory = gcode_client
    (directory / "clip.stl").write_bytes(STL_BYTES)
    gcode_client.post("/rescan", data={"next": "/"})
    page = gcode_client.get(f"/models/{ID}?preview=clip.gcode").text
    view = page.split('<section class="viewer', 1)[1].split("</section>", 1)[0]
    assert f"/models/{ID}/picture/clip.gcode" in view and "Picture saved by the slicer" in view
    assert "data-src" not in view
    stl_row = re.search(r"<tr><td>clip\.stl</td>.*?</tr>", page, re.DOTALL).group(0)
    gcode_row = re.search(r"<tr><td>clip\.gcode</td>.*?</tr>", page, re.DOTALL).group(0)
    assert "current thumbnail" in stl_row and "current thumbnail" not in gcode_row
    assert 'aria-current="true"' in gcode_row
    served = gcode_client.get(f"/models/{ID}/picture/clip.gcode")
    assert served.status_code == 200 and served.content == LARGE


def test_group_rows_with_picture_have_the_preview_icon(gcode_group_client):
    page = gcode_group_client.get(f"/groups/{GROUP}").text
    assert 'aria-label="Preview clip.gcode"' in page and 'aria-label="Preview tray.gcode"' in page
    assert 'aria-label="Preview bare.gcode"' not in page


@pytest.mark.parametrize("name", ["Clip/clip.gcode", "tray.gcode"])
def test_group_preview_of_a_gcode_picture(gcode_group_client, name):
    """AC-PRV-06."""
    page = gcode_group_client.get(f"/groups/{GROUP}?preview={name}").text
    view = page.split('<section class="viewer', 1)[1].split("</section>", 1)[0]
    assert f"/groups/{GROUP}/picture/{name}" in view and "Picture saved by the slicer" in view
    assert "data-src" not in view
    served = gcode_group_client.get(f"/groups/{GROUP}/picture/{name}")
    assert served.status_code == 200 and served.content == LARGE


# --- large files (PRV-07) -----------------------------------------------------------------------------------

def test_large_file_on_demand(cached_client, library):
    """AC-PRV-09 (PRV-07): a button with the size instead of loading."""
    directory = make_model(library, "Clip", id=ID, files=())
    with open(directory / "huge.stl", "wb") as f:
        f.truncate(PREVIEW_LIMIT + 1)
    view = viewer(cached_client.get(f"/models/{ID}").text)
    assert 'data-on-demand="true"' in view and "Show preview (300.0 MB)" in view
    small = make_model(library, "Small", files=("s.stl",))
    other = read_sidecar(small).id
    cached_client.post("/rescan", data={"next": "/"})
    assert 'data-on-demand="false"' in viewer(cached_client.get(f"/models/{other}").text)


# --- the files that are served ------------------------------------------------------------------------------

def test_model_files_are_served_for_preview(cached_client, library):
    """Only STL and 3MF files directly in the model folder."""
    directory = make_model(library, "Clip", id=ID, files=("info.pdf",))
    binary_stl(directory / "cube.stl")
    response = cached_client.get(f"/models/{ID}/files/cube.stl")
    assert response.status_code == 200 and response.content == (directory / "cube.stl").read_bytes()
    assert cached_client.get(f"/models/{ID}/files/info.pdf").status_code == 404
    assert cached_client.get(f"/models/{ID}/files/3dbutler.json").status_code == 404
    assert cached_client.get(f"/models/{ID}/files/..%2F..%2Fsecret.stl").status_code == 404
    assert cached_client.get(f"/models/{ID}/files/missing.stl").status_code == 404
    assert cached_client.get("/models/unknown/files/cube.stl").status_code == 404


def test_image_file_is_served_with_its_type(client, library):
    model(library, images=("photo.png", "shot.webp", "pic.jpeg"))
    for name, media in (("photo.png", "image/png"), ("shot.webp", "image/webp"), ("pic.jpeg", "image/jpeg")):
        response = client.get(f"/models/{ID}/files/{name}")
        assert response.status_code == 200 and response.headers["content-type"] == media


def test_group_files_only_its_own(collection_client, collection):
    """Only previewable files of the group and its members are served."""
    assert collection_client.get(f"/groups/{G_SHELF}/files/../Hook/hook.stl").status_code == 404
    assert collection_client.get(f"/groups/{G_DUMMY}/files/Fitted Torso/guide.pdf").status_code == 404
    assert collection_client.get(f"/groups/{G_DUMMY}/files/droid7.3mf").status_code == 200
    assert collection_client.get("/groups/no-such-group").status_code == 404


def test_a_file_without_a_picture_has_none(web, library):
    folder = group(library)
    fcstd(folder / "frame.FCStd")
    assert card_shows(web) == "neutral"
    assert web.get(f"/groups/{SHELF}/picture/frame.FCStd").status_code == 404


def test_group_picture_only_for_gcode_files_of_the_group(gcode_group_client):
    assert gcode_group_client.get(f"/groups/{GROUP}/picture/Clip/bare.gcode").status_code == 404
    assert gcode_group_client.get(f"/groups/{GROUP}/picture/Clip/clip.stl").status_code == 404
    assert gcode_group_client.get(f"/groups/{GROUP}/picture/../x.gcode").status_code == 404


# --- OBJ files (PRV-01) -------------------------------------------------------------------------------------

def test_viewer_uses_the_obj_loader():
    viewer = (STATIC / "viewer.js").read_text(encoding="utf-8")
    assert 'import { OBJLoader } from "three/addons/loaders/OBJLoader.js";' in viewer
    assert re.search(r'format === "obj"', viewer)
