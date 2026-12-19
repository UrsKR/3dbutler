"""Step 3+: cached thumbnails of removed models (task 3b, SPEC-009 PRV-13) and the picture stored in
FreeCAD files (task 3d, SPEC-012 FCP-01 to FCP-03)."""

import re

import pytest
from conftest import make_model
from fastapi.testclient import TestClient
from meshes import PNG, fcstd, png_image

from threedbutler.library import list_files
from threedbutler.preview import ThumbnailCache, freecad_picture, freecad_picture_source
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
OTHER = "5d0e9a2b-7c41-4b8e-a6f3-1e2d3c4b5a69"
PICTURE = png_image()


@pytest.fixture
def cache_dir(tmp_path):
    return tmp_path / "cache"


@pytest.fixture
def client(config_dir, library, cache_dir):
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir, cache_dir=cache_dir), base_url=BASE)


# --- 3b: removing thumbnails of models that are gone (PRV-13) -----------------------------------

def test_prune_keeps_only_given_models(cache_dir):
    cache = ThumbnailCache(cache_dir)
    kept = cache.store(ID, "a" * 32, PNG)
    gone = cache.store(OTHER, "b" * 32, PNG)
    leftover = cache.directory / ".0123abcd.tmp"
    leftover.write_bytes(b"x")
    assert cache.prune([ID]) == 2
    assert kept.exists() and not gone.exists() and not leftover.exists()


def test_prune_without_cache_directory(tmp_path):
    assert ThumbnailCache(tmp_path / "nothing").prune([ID]) == 0


def test_rescan_removes_thumbnails_of_deleted_models(client, library, cache_dir):
    """AC-7."""
    make_model(library, "Clip", id=ID, files=("clip.stl",))
    hook = make_model(library, "Hook", id=OTHER, files=("hook.stl",))
    page = client.get("/").text
    for model_id in (ID, OTHER):
        key = re.search(rf'data-model-id="{model_id}".*?data-thumb-key="([0-9a-f]{{32}})"', page, re.DOTALL).group(1)
        assert client.post(f"/thumbnails/{model_id}/{key}", content=PNG).status_code == 200
    assert len(list(cache_dir.rglob("*.png"))) == 2
    for path in hook.iterdir():
        path.unlink()
    hook.rmdir()
    client.post("/rescan", data={"next": "/"})
    remaining = list(cache_dir.rglob("*.png"))
    assert len(remaining) == 1 and remaining[0].name.startswith(ThumbnailCache._prefix(ID))


# --- 3d: picture stored in FreeCAD files (FCP-01 to FCP-03) ---------------------------------------

def test_picture_is_read_from_the_file(tmp_path):
    assert freecad_picture(fcstd(tmp_path / "a.FCStd", PICTURE)) == PICTURE
    assert freecad_picture(fcstd(tmp_path / "b.FCStd")) is None


@pytest.mark.parametrize("content", [b"not a zip", None])
def test_unusable_files_have_no_picture(tmp_path, content):
    """FCP-03: broken archive, or an entry that is not a PNG."""
    path = tmp_path / "a.FCStd"
    if content is None:
        fcstd(path, b"GIF89a not a png")
    else:
        path.write_bytes(content)
    assert freecad_picture(path) is None


def test_oversized_picture_is_ignored(tmp_path):
    assert freecad_picture(fcstd(tmp_path / "a.FCStd", PICTURE + b"\0" * (2 * 1024 * 1024))) is None


def test_source_is_first_fcstd_with_picture(library):
    """FCP-01: alphabetical, case ignored; files without picture are skipped."""
    directory = make_model(library, "Lid", id=ID, files=("info.pdf",))
    fcstd(directory / "a.FCStd")
    fcstd(directory / "B.FCStd", PICTURE)
    fcstd(directory / "c.FCStd", png_image(rgb=(1, 2, 3)))
    assert freecad_picture_source(directory, list_files(directory)).name == "B.FCStd"


def test_never_with_printable_files(library):
    """FCP-01, AC-2."""
    directory = make_model(library, "Lid", id=ID, files=("lid.stl",))
    fcstd(directory / "lid.FCStd", PICTURE)
    assert freecad_picture_source(directory, list_files(directory)) is None


def card(page_text, model_id):
    start = page_text.index(f'data-model-id="{model_id}"')
    return page_text[start:page_text.index("</article>", start)]


def test_overview_card_shows_picture(client, library):
    """AC-1."""
    directory = make_model(library, "Lid", id=ID, files=())
    fcstd(directory / "lid.FCStd", PICTURE)
    text = card(client.get("/").text, ID)
    url = re.search(rf'src="(/models/{ID}/freecad-picture/lid\.FCStd\?v=[0-9a-f]{{32}})"', text).group(1)
    assert "placeholder" not in text and "data-thumb-source" not in text
    response = client.get(url)
    assert response.status_code == 200 and response.content == PICTURE
    assert response.headers["content-type"] == "image/png"
    assert f'src="{url.replace("&", "&amp;")}"' in client.get("/?view=list").text


def test_overview_prefers_printable_file(client, library):
    """AC-2."""
    directory = make_model(library, "Lid", id=ID, files=("lid.stl",))
    fcstd(directory / "lid.FCStd", PICTURE)
    text = card(client.get("/").text, ID)
    assert "freecad-picture" not in text and f'data-thumb-source="/models/{ID}/files/lid.stl"' in text


def test_details_page_shows_picture(client, library):
    """AC-3, FCP-02."""
    directory = make_model(library, "Lid", id=ID, files=("notes.pdf",))
    fcstd(directory / "lid.FCStd", PICTURE)
    text = client.get(f"/models/{ID}").text
    view = text[text.index('class="viewer'):text.index("</section>", text.index('class="viewer'))]
    assert f'src="/models/{ID}/freecad-picture/lid.FCStd?v=' in view
    assert "lid.FCStd" in view and "Picture saved by FreeCAD" in view
    assert "data-src" not in view and "dimensions" not in view and "Reset view" not in view
    lid_row = text[text.index("<tr><td>lid.FCStd</td>"):text.index("</tr>", text.index("<tr><td>lid.FCStd</td>"))]
    assert "Current thumbnail" in lid_row
    header = text[text.index('class="files-header"'):text.index("<table")]
    assert "auto-thumbnail" not in header  # no choice among FreeCAD files


def test_no_picture_means_placeholder(client, library):
    """AC-4."""
    directory = make_model(library, "Lid", id=ID, files=())
    fcstd(directory / "lid.FCStd")
    (directory / "broken.FCStd").write_bytes(b"not a zip")
    assert "placeholder.svg" in card(client.get("/").text, ID)
    text = client.get(f"/models/{ID}").text
    assert "No 3D preview: this model has no STL, 3MF or OBJ file." in text and "Current thumbnail" not in text


def test_picture_address_is_guarded(client, library):
    directory = make_model(library, "Lid", id=ID, files=("lid.stl", "info.pdf"))
    fcstd(directory / "lid.FCStd", PICTURE)
    fcstd(directory / "empty.FCStd")
    assert client.get(f"/models/{ID}/freecad-picture/empty.FCStd").status_code == 404
    assert client.get(f"/models/{ID}/freecad-picture/info.pdf").status_code == 404
    assert client.get(f"/models/{ID}/freecad-picture/missing.FCStd").status_code == 404
    assert client.get("/models/unknown/freecad-picture/lid.FCStd").status_code == 404
    assert client.get(f"/models/{ID}/freecad-picture/lid.FCStd").status_code == 200  # FCP-02: also when STL exists


def test_library_stays_untouched(client, library):
    """FCP-03."""
    from conftest import snapshot
    directory = make_model(library, "Lid", id=ID, files=())
    fcstd(directory / "lid.FCStd", PICTURE)
    before = snapshot(library)
    client.get("/")
    client.get(f"/models/{ID}")
    client.get(re.search(r'src="(/models/[^"]+freecad-picture[^"]+)"', client.get("/").text).group(1))
    assert snapshot(library) == before
