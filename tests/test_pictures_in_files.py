"""Pictures that FreeCAD, Fusion and slicers save in their files (specs/areas/file-types.md, FCP-03)."""

import re
from html import unescape

import pytest
from conftest import STL_BYTES, client_for, make_model
from meshes import LARGE, f3d, fcstd, gcode, png_image

from threedbutler.gcode import gcode_picture, print_details
from threedbutler.preview import (
    freecad_picture,
    fusion_picture,
    stored_picture,
)

PICTURE = png_image()
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"


@pytest.fixture
def cache_dir(tmp_path):
    return tmp_path / "cache"


@pytest.fixture
def cached_client(config_dir, library, cache_dir):
    return client_for(config_dir, library, cache_dir=cache_dir)


def card(page_text, model_id):
    start = page_text.index(f'data-model-id="{model_id}"')
    return page_text[start:page_text.index("</article>", start)]


def model_dir(library, *names):
    directory = make_model(library, "Box", id=ID, files=())
    for name in names:
        if name.lower().endswith(".fcstd"):
            fcstd(directory / name, PICTURE)
        elif name.lower().endswith((".f3d", ".f3z")):
            f3d(directory / name, PICTURE)
        else:
            (directory / name).write_bytes(STL_BYTES)
    return directory


def box_card(page):
    return re.search(rf'data-model-id="{ID}".*?</article>', page, re.DOTALL).group(0)


def write(directory, name, text):
    directory.mkdir(parents=True, exist_ok=True)
    (directory / name).write_text(text, encoding="utf-8")
    return directory / name


@pytest.fixture
def gcode_client(config_dir, library):
    directory = make_model(library, "Desk/Clip", id=ID, files=())
    write(directory, "clip.gcode", gcode())
    return client_for(config_dir, library), directory


# --- FreeCAD ------------------------------------------------------------------------------------------------

def test_freecad_picture_is_read(tmp_path):
    assert freecad_picture(fcstd(tmp_path / "a.FCStd", PICTURE)) == PICTURE
    assert freecad_picture(fcstd(tmp_path / "b.FCStd")) is None


@pytest.mark.parametrize("content", [b"not a zip", None])
def test_broken_freecad_files_have_no_picture(tmp_path, content):
    """FCP-03: broken archive, or an entry that is not a PNG."""
    path = tmp_path / "a.FCStd"
    if content is None:
        fcstd(path, b"GIF89a not a png")
    else:
        path.write_bytes(content)
    assert freecad_picture(path) is None


def test_oversized_picture_is_ignored(tmp_path):
    assert freecad_picture(fcstd(tmp_path / "a.FCStd", PICTURE + b"\0" * (2 * 1024 * 1024))) is None


def test_card_shows_the_freecad_picture(cached_client, library):
    """AC-TYP-10."""
    directory = make_model(library, "Lid", id=ID, files=())
    fcstd(directory / "lid.FCStd", PICTURE)
    text = card(cached_client.get("/").text, ID)
    url = re.search(rf'src="(/models/{ID}/picture/lid\.FCStd\?v=[0-9a-f]{{32}})"', text).group(1)
    assert "placeholder" not in text and "data-thumb-source" not in text
    response = cached_client.get(url)
    assert response.status_code == 200 and response.content == PICTURE
    assert response.headers["content-type"] == "image/png"
    assert f'src="{url.replace("&", "&amp;")}"' in cached_client.get("/?view=list").text


def test_details_page_shows_the_freecad_picture(cached_client, library):
    """AC-PRV-07, FCP-02."""
    directory = make_model(library, "Lid", id=ID, files=("notes.pdf",))
    fcstd(directory / "lid.FCStd", PICTURE)
    text = cached_client.get(f"/models/{ID}").text
    view = text[text.index('class="viewer'):text.index("</section>", text.index('class="viewer'))]
    assert f'src="/models/{ID}/picture/lid.FCStd?v=' in view
    assert "lid.FCStd" in view and "Picture saved by FreeCAD" in view
    assert "data-src" not in view and "dimensions" not in view and "Reset view" not in view
    lid_row = text[text.index("<tr><td>lid.FCStd</td>"):text.index("</tr>", text.index("<tr><td>lid.FCStd</td>"))]
    assert "Current thumbnail" in lid_row
    header = text[text.index('class="files-header"'):text.index("<table")]
    assert "auto-thumbnail active" in header  # PRV-15 (Q-462)


def test_no_picture_means_placeholder(cached_client, library):
    """AC-TYP-10."""
    directory = make_model(library, "Lid", id=ID, files=())
    fcstd(directory / "lid.FCStd")
    (directory / "broken.FCStd").write_bytes(b"not a zip")
    assert "placeholder.svg" in card(cached_client.get("/").text, ID)
    text = cached_client.get(f"/models/{ID}").text
    assert "No 3D preview: this model has no STL, 3MF or OBJ file." in text and "Current thumbnail" not in text


def test_address_of_the_freecad_picture_is_guarded(cached_client, library):
    directory = make_model(library, "Lid", id=ID, files=("lid.stl", "info.pdf"))
    fcstd(directory / "lid.FCStd", PICTURE)
    fcstd(directory / "empty.FCStd")
    assert cached_client.get(f"/models/{ID}/picture/empty.FCStd").status_code == 404
    assert cached_client.get(f"/models/{ID}/picture/info.pdf").status_code == 404
    assert cached_client.get(f"/models/{ID}/picture/missing.FCStd").status_code == 404
    assert cached_client.get("/models/unknown/picture/lid.FCStd").status_code == 404
    assert cached_client.get(f"/models/{ID}/picture/lid.FCStd").status_code == 200  # FCP-02: also when STL exists


def test_reading_a_picture_writes_nothing(cached_client, library):
    """FCP-03."""
    from conftest import snapshot
    directory = make_model(library, "Lid", id=ID, files=())
    fcstd(directory / "lid.FCStd", PICTURE)
    before = snapshot(library)
    cached_client.get("/")
    cached_client.get(f"/models/{ID}")
    cached_client.get(re.search(r'src="(/models/[^"]+/picture/[^"]+)"', cached_client.get("/").text).group(1))
    assert snapshot(library) == before


# --- Fusion -------------------------------------------------------------------------------------------------

def test_fusion_picture_is_read(tmp_path):
    assert fusion_picture(f3d(tmp_path / "a.f3d", PICTURE)) == PICTURE
    assert fusion_picture(f3d(tmp_path / "b.f3d", PICTURE, folder="Other name")) == PICTURE
    assert fusion_picture(f3d(tmp_path / "c.f3d")) is None


@pytest.mark.parametrize("content", [b"not a zip file", b""])
def test_broken_fusion_files_have_no_picture(tmp_path, content):
    path = tmp_path / "a.f3d"
    path.write_bytes(content)
    assert fusion_picture(path) is None


def test_fusion_picture_must_be_a_small_png(tmp_path):
    assert fusion_picture(f3d(tmp_path / "a.f3d", b"GIF89a")) is None
    assert fusion_picture(f3d(tmp_path / "b.f3d", PICTURE + b"\0" * (2 * 1024 * 1024))) is None


def test_stored_picture_by_type(tmp_path):
    assert stored_picture(fcstd(tmp_path / "a.FCStd", PICTURE)) == PICTURE
    assert stored_picture(f3d(tmp_path / "b.f3d", PICTURE)) == PICTURE
    assert stored_picture(f3d(tmp_path / "c.f3z", PICTURE)) is None  # FIL-02, OTH-05: no picture for F3Z


def test_card_shows_the_fusion_picture(client, library):
    """AC-TYP-10, AC-PRV-13."""
    model_dir(library, "box.f3d")
    url = re.search(rf'src="(/models/{ID}/picture/box\.f3d\?v=[0-9a-f]{{32}})"', client.get("/").text).group(1)
    response = client.get(url)
    assert response.status_code == 200 and response.content == PICTURE
    assert response.headers["content-type"] == "image/png"


def test_details_page_shows_the_fusion_picture(client, library):
    model_dir(library, "box.f3d")
    view = unescape(client.get(f"/models/{ID}").text)
    assert f'src="/models/{ID}/picture/box.f3d?v=' in view
    assert "Picture saved by Fusion" in view and "Picture saved by FreeCAD" not in view


def test_address_of_the_fusion_picture_is_guarded(client, library):
    model_dir(library, "box.f3d", "box.f3z", "box.scad")
    assert client.get(f"/models/{ID}/picture/box.f3z").status_code == 404
    assert client.get(f"/models/{ID}/picture/box.scad").status_code == 404
    assert client.get(f"/models/{ID}/picture/missing.f3d").status_code == 404
    assert client.get(f"/models/{ID}/picture/box.f3d").status_code == 200


@pytest.mark.parametrize("name", ["box.scad", "box.f3z"])
def test_placeholder_for_openscad_and_f3z(client, library, name):
    model_dir(library, name)
    page = box_card(client.get("/").text)
    assert "placeholder" in page and "data-thumb-source" not in page and "/picture/" not in page
    view = unescape(client.get(f"/models/{ID}").text)
    assert "No 3D preview: this model has no STL, 3MF or OBJ file." in view


# --- G-code -------------------------------------------------------------------------------------------------

def test_largest_picture(tmp_path):
    """AC-TYP-11."""
    assert gcode_picture(write(tmp_path, "clip.gcode", gcode())) == LARGE


def test_windows_line_endings(tmp_path):
    """GCO-02, FCP-03, PRV-05: a file with CRLF line endings (written on Windows) is read as one with LF."""
    path = tmp_path / "clip.gcode"
    path.write_bytes(gcode().replace("\n", "\r\n").encode("utf-8"))
    assert gcode_picture(path) == LARGE
    assert print_details(path) == print_details(write(tmp_path, "lf.gcode", gcode()))


def test_no_or_damaged_gcode_picture(tmp_path):
    """AC-TYP-10: no picture, or one that is not a PNG, counts as none."""
    assert gcode_picture(write(tmp_path, "a.gcode", gcode(pictures=()))) is None
    assert gcode_picture(write(tmp_path, "b.gcode", gcode(pictures=((b"not a png", 300, 300),)))) is None
    broken = gcode().replace("; thumbnail end\n", "", 1)
    assert gcode_picture(write(tmp_path, "c.gcode", broken.split("; thumbnail begin 300x300", 1)[0])) is None


def test_gcode_picture_in_place_of_the_view(gcode_client):
    """AC-TYP-11: the card and the details page show the G-code picture."""
    gcode_client, _ = gcode_client
    page = gcode_client.get(f"/models/{ID}").text
    view = page.split('<section class="viewer', 1)[1].split("</section>", 1)[0]
    assert f'/models/{ID}/picture/clip.gcode' in view
    assert "Picture saved by the slicer" in view
    served = gcode_client.get(f"/models/{ID}/picture/clip.gcode")
    assert served.status_code == 200 and served.content == LARGE
    card = gcode_client.get("/").text.split(f'data-model-id="{ID}"', 1)[1].split("</article>", 1)[0]
    assert f"/models/{ID}/picture/clip.gcode" in card
