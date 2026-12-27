"""Previews and thumbnails (specs/areas/previews.md): the corrections of version 1.4.8 (Q-457, Q-460 to Q-462)."""

import re
from html import unescape

import pytest
from conftest import STL_BYTES, client_for, make_group, make_model
from meshes import LARGE, fcstd, gcode, obj, png_image

from threedbutler import preview

HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8ea1"
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8ea2"
RED, BLUE = png_image(rgb=(200, 0, 0)), png_image(rgb=(0, 0, 200))
STORED = "otherwise first image, otherwise a picture stored in a G-code or CAD file"
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
GROUP = "9a1e0c6e-0000-4000-8000-00000000d014"
MEMBER = "9a1e0c6e-0000-4000-8000-00000000e014"


def group(library, **fields):
    make_model(library, "Shelf/Hook", id=HOOK, files=())
    return make_group(library, "Shelf", SHELF, **fields)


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


@pytest.fixture
def small_limit(monkeypatch):
    """What counts as a large file, so that no test needs 300 MB."""
    monkeypatch.setattr(preview, "PREVIEW_LIMIT", 100)
    return STL_BYTES * 10


def thumbnail_file(page):
    return re.sub("<[^>]*>", "", re.search("<dt>Thumbnail file</dt><dd>(.*?)</dd>", page)[1])


def write(directory, name, text):
    directory.mkdir(parents=True, exist_ok=True)
    (directory / name).write_text(text, encoding="utf-8")
    return directory / name


@pytest.fixture
def gcode_client(config_dir, library):
    directory = make_model(library, "Desk/Clip", id=ID, files=())
    write(directory, "clip.gcode", gcode())
    return client_for(config_dir, library), directory


@pytest.fixture
def gcode_group_client(config_dir, library):
    group = make_group(library, "Desk/Organisers", GROUP)
    member = make_model(library, "Desk/Organisers/Clip", id=MEMBER, files=("clip.stl",))
    write(member, "clip.gcode", gcode())
    write(group, "tray.gcode", gcode())
    write(member, "bare.gcode", "G28\n")
    return client_for(config_dir, library)


# --- stored pictures of groups (Q-457) ----------------------------------------------------------------------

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


# --- large files (Q-460) ------------------------------------------------------------------------------------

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


# --- a chosen file that is gone (Q-461) ---------------------------------------------------------------------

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


# --- the automatic order in words (Q-462) -------------------------------------------------------------------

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


# --- what the pages say about OBJ files (PRV-01) ------------------------------------------------------------

def test_details_page_shows_obj_in_the_viewer(client, library):
    directory = make_model(library, "Shelf", id=ID, files=())
    obj(directory / "shelf.obj")
    text = unescape(client.get(f"/models/{ID}").text)
    assert 'data-format="obj"' in text
    assert 'aria-label="Preview shelf.obj"' in text
    assert client.get(f"/models/{ID}/files/shelf.obj").status_code == 200


def test_texts_name_obj(client, library):
    make_model(library, "Lid", id=ID, files=("lid.FCStd",))
    text = unescape(client.get(f"/models/{ID}").text)
    assert "No 3D preview: this model has no STL, 3MF or OBJ file." in text


# --- the G-code picture in place of the 3D view (PRV-11) ----------------------------------------------------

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
    assert "Current thumbnail" in stl_row and "Current thumbnail" not in gcode_row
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


def test_group_picture_only_for_gcode_files_of_the_group(gcode_group_client):
    assert gcode_group_client.get(f"/groups/{GROUP}/picture/Clip/bare.gcode").status_code == 404
    assert gcode_group_client.get(f"/groups/{GROUP}/picture/Clip/clip.stl").status_code == 404
    assert gcode_group_client.get(f"/groups/{GROUP}/picture/../x.gcode").status_code == 404
