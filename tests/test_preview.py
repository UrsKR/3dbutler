"""Step 3: preview and thumbnails, server side (SPEC-009 PRV-03 to PRV-05, PRV-07, PRV-11;
SPEC-006 DET-03, DET-09; SPEC-001 LIB-09; decisions D-1 to D-8 of SPEC-009)."""

import json
import os
import re

import pytest
from conftest import make_model, snapshot
from fastapi.testclient import TestClient
from meshes import PNG, binary_stl

from threedbutler.library import list_files
from threedbutler.preview import (
    PREVIEW_LIMIT,
    InvalidThumbnail,
    ThumbnailCache,
    file_in_view,
    is_previewable,
    thumbnail_source,
)
from threedbutler.settings import Settings, default_cache_dir, save_settings
from threedbutler.sidecar import read_sidecar
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
AUTOMATIC = ("Choose the thumbnail automatically (first 3MF, otherwise first STL, otherwise first OBJ, otherwise first image, "
             "otherwise a picture stored in a G-code or CAD file)")
AUTOMATIC_ACTIVE = ("The thumbnail is chosen automatically: first 3MF, otherwise first STL, otherwise first OBJ, otherwise first image, "
                    "otherwise a picture stored in a G-code or CAD file")


def source(library, files, **fields):
    directory = make_model(library, "Clip", id=ID, files=files, **fields)
    return thumbnail_source(read_sidecar(directory), list_files(directory))


# --- which file (PRV-05, DET-03) -------------------------------------------------------------

def test_previewable_types():
    assert is_previewable("a.stl") and is_previewable("B.STL") and is_previewable("c.3MF")
    assert not is_previewable("d.FCStd") and not is_previewable("e.pdf") and not is_previewable("stl")


def test_first_3mf_before_stl(library):
    """AC-6."""
    assert source(library, ("b.stl", "a.3mf")).name == "a.3mf"


def test_first_stl_alphabetically(library):
    assert source(library, ("b.stl", "A.stl", "c.FCStd")).name == "A.stl"


def test_selected_preview_file_wins(library):
    assert source(library, ("b.stl", "a.3mf"), preview_file="b.stl").name == "b.stl"


def test_unusable_selection_falls_back(library):
    """D-7: missing file or not STL/3MF."""
    assert source(library, ("b.stl",), preview_file="gone.stl").name == "b.stl"
    assert source(library, ("b.stl", "info.pdf"), preview_file="info.pdf").name == "b.stl"


def test_no_previewable_file(library):
    """PRV-03."""
    assert source(library, ("lid.FCStd", "info.pdf")) is None


def test_file_in_view_follows_request(library):
    """D-6."""
    directory = make_model(library, "Clip", id=ID, files=("a.3mf", "b.stl", "info.pdf"))
    record, files = read_sidecar(directory), list_files(directory)
    assert file_in_view(files, None, thumbnail_source(record, files)).name == "a.3mf"
    assert file_in_view(files, "b.stl", thumbnail_source(record, files)).name == "b.stl"
    assert file_in_view(files, "info.pdf", thumbnail_source(record, files)).name == "a.3mf"
    assert file_in_view(files, "../x.stl", thumbnail_source(record, files)).name == "a.3mf"


# --- cache (PRV-04, LIB-09, D-1, D-2) -----------------------------------------------------------

@pytest.fixture
def clip(library):
    directory = make_model(library, "Clip", id=ID, files=("clip.stl",))
    return directory, list_files(directory)[0]


def test_cache_directory_is_separate(monkeypatch, tmp_path):
    """LIB-09: outside the library; replaceable for isolated runs."""
    monkeypatch.setenv("THREEDBUTLER_CACHE_DIR", str(tmp_path / "cache"))
    assert default_cache_dir() == tmp_path / "cache"
    monkeypatch.delenv("THREEDBUTLER_CACHE_DIR")
    assert "3DButler" in default_cache_dir().parts  # Windows: ...\\3DButler\\Cache (platformdirs)


def test_store_and_get(tmp_path, clip):
    cache = ThumbnailCache(tmp_path / "cache")
    key = cache.key(ID, clip[1])
    assert cache.get(ID, key) is None
    path = cache.store(ID, key, PNG)
    assert cache.get(ID, key) == path and path.read_bytes() == PNG
    assert path.is_relative_to(tmp_path / "cache")


def test_changed_source_has_no_thumbnail(tmp_path, clip):
    """AC-5, PRV-04: a different size or modification time gives a different key."""
    directory, entry = clip
    cache = ThumbnailCache(tmp_path / "cache")
    old = cache.key(ID, entry)
    cache.store(ID, old, PNG)
    (directory / "clip.stl").write_bytes(b"a different file")
    new = cache.key(ID, list_files(directory)[0])
    assert new != old and cache.get(ID, new) is None
    os.utime(directory / "clip.stl", ns=(1, 1))
    assert cache.key(ID, list_files(directory)[0]) != new


def test_key_depends_on_model_and_file_name(tmp_path, library, clip):
    cache = ThumbnailCache(tmp_path / "cache")
    entry = clip[1]
    assert cache.key(ID, entry) != cache.key("other-id", entry)
    renamed = type(entry)(name="other.stl", category=entry.category, size=entry.size, modified=entry.modified)
    assert cache.key(ID, entry) != cache.key(ID, renamed)


def test_new_thumbnail_replaces_older_ones(tmp_path, clip):
    """D-1."""
    cache = ThumbnailCache(tmp_path / "cache")
    first = cache.store(ID, "a" * 32, PNG)
    other_model = cache.store("other-id", "a" * 32, PNG)
    second = cache.store(ID, "b" * 32, PNG)
    assert not first.exists() and second.exists() and other_model.exists()


@pytest.mark.parametrize("data", [b"", b"GIF89a....", PNG + b"x" * (2 * 1024 * 1024)])
def test_invalid_thumbnails_are_refused(tmp_path, data):
    """D-2: PNG only, at most 2 MB."""
    cache = ThumbnailCache(tmp_path / "cache")
    with pytest.raises(InvalidThumbnail):
        cache.store(ID, "a" * 32, data)
    assert not (tmp_path / "cache").exists() or not any((tmp_path / "cache").rglob("*.png"))


@pytest.mark.parametrize("key", ["", "../x", "a" * 31, "A" * 32, "g" * 32])
def test_odd_keys_are_refused(tmp_path, key):
    cache = ThumbnailCache(tmp_path / "cache")
    with pytest.raises(InvalidThumbnail):
        cache.store(ID, key, PNG)
    assert cache.get(ID, key) is None


# --- pages (PRV-03, PRV-04, PRV-07, PRV-11, D-3, D-6, D-8) ----------------------------------------

@pytest.fixture
def cache_dir(tmp_path):
    return tmp_path / "cache"


@pytest.fixture
def client(config_dir, library, cache_dir):
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir, cache_dir=cache_dir), base_url=BASE)


def card(page_text, model_id):
    start = page_text.index(f'data-model-id="{model_id}"')
    return page_text[start:page_text.index("</article>", start)]


def test_card_without_thumbnail_asks_for_one(client, library):
    """D-8: the overview knows what to render."""
    make_model(library, "Clip", id=ID, files=("b.stl", "a.3mf"))
    text = card(client.get("/").text, ID)
    assert "placeholder.svg" in text
    assert f'data-thumb-source="/models/{ID}/files/a.3mf"' in text and 'data-thumb-format="3mf"' in text
    assert re.search(r'data-thumb-key="[0-9a-f]{32}"', text)


def test_card_with_only_cad_file(client, library):
    """AC-4, PRV-03: placeholder, nothing to render."""
    make_model(library, "Clip", id=ID, files=("lid.FCStd",))
    text = card(client.get("/").text, ID)
    assert "placeholder.svg" in text and "data-thumb-source" not in text


def test_card_with_large_file(client, library):
    """D-3: no thumbnail above 300 MB."""
    directory = make_model(library, "Clip", id=ID, files=())
    with open(directory / "huge.stl", "wb") as f:
        f.truncate(PREVIEW_LIMIT + 1)  # sparse, no disk space used
    text = card(client.get("/").text, ID)
    assert "placeholder.svg" in text and "data-thumb-source" not in text


def test_thumbnail_upload_and_display(client, library, cache_dir):
    """PRV-04: stored outside the library, then shown in grid and list."""
    make_model(library, "Clip", id=ID, files=("clip.stl",))
    before = snapshot(library)
    key = re.search(r'data-thumb-key="([0-9a-f]{32})"', client.get("/").text).group(1)
    response = client.post(f"/thumbnails/{ID}/{key}", content=PNG, headers={"content-type": "image/png"})
    assert response.status_code == 200
    url = response.json()["url"]
    assert url == f"/thumbnails/{ID}/{key}.png"
    assert snapshot(library) == before and any(cache_dir.rglob("*.png"))
    assert f'src="{url}"' in card(client.get("/").text, ID)
    assert f'src="{url}"' in client.get("/?view=list").text
    image = client.get(url)
    assert image.status_code == 200 and image.content == PNG and image.headers["content-type"] == "image/png"


def test_outdated_upload_is_refused(client, library):
    """AC-5: a thumbnail of the old file is not stored for the new one."""
    make_model(library, "Clip", id=ID, files=("clip.stl",))
    response = client.post(f"/thumbnails/{ID}/{'a' * 32}", content=PNG, headers={"content-type": "image/png"})
    assert response.status_code == 409
    assert "data-thumb-source" in card(client.get("/").text, ID)


def test_invalid_upload_is_refused(client, library):
    make_model(library, "Clip", id=ID, files=("clip.stl",))
    key = re.search(r'data-thumb-key="([0-9a-f]{32})"', client.get("/").text).group(1)
    assert client.post(f"/thumbnails/{ID}/{key}", content=b"GIF89a").status_code == 400
    assert client.post(f"/thumbnails/unknown/{key}", content=PNG).status_code == 404
    assert client.get(f"/thumbnails/{ID}/{key}.png").status_code == 404


def test_cross_site_upload_is_refused(client, library):
    """NFR-07: the local-only protection covers the new address."""
    make_model(library, "Clip", id=ID, files=("clip.stl",))
    response = client.post(f"/thumbnails/{ID}/{'a' * 32}", content=PNG, headers={"origin": "http://evil.example"})
    assert response.status_code == 403


def test_model_files_are_served_for_preview(client, library):
    """Only STL and 3MF files directly in the model folder."""
    directory = make_model(library, "Clip", id=ID, files=("info.pdf",))
    binary_stl(directory / "cube.stl")
    response = client.get(f"/models/{ID}/files/cube.stl")
    assert response.status_code == 200 and response.content == (directory / "cube.stl").read_bytes()
    assert client.get(f"/models/{ID}/files/info.pdf").status_code == 404
    assert client.get(f"/models/{ID}/files/3dbutler.json").status_code == 404
    assert client.get(f"/models/{ID}/files/..%2F..%2Fsecret.stl").status_code == 404
    assert client.get(f"/models/{ID}/files/missing.stl").status_code == 404
    assert client.get("/models/unknown/files/cube.stl").status_code == 404


def viewer(page_text):
    start = page_text.index('class="viewer')
    return page_text[start:page_text.index("</section>", start)]


def test_details_page_shows_viewer(client, library):
    """PRV-11, DET-03: the default file, with loading indicator, dimensions and reset view."""
    make_model(library, "Clip", id=ID, files=("b.stl", "a.3mf"))
    text = client.get(f"/models/{ID}").text
    view = viewer(text)
    assert f'data-src="/models/{ID}/files/a.3mf"' in view and 'data-format="3mf"' in view
    assert 'role="status"' in view and "Loading a.3mf" in view
    assert 'class="dimensions"' in view and 'aria-label="Reset view"' in view
    assert text.index('class="viewer') < text.index('class="file-list"')
    assert 'type="importmap"' in text and "vendor/three/" in text


def test_preview_icons_in_file_rows(client, library):
    """PRV-11, D-6: STL and 3MF rows only; the current file is marked."""
    make_model(library, "Clip", id=ID, files=("b.stl", "a.3mf", "lid.FCStd", "info.pdf"))
    text = client.get(f"/models/{ID}").text
    table = text[text.index("<table"):text.index("</table>")]
    assert 'href="?preview=b.stl" aria-label="Preview b.stl" title="Preview b.stl"' in table
    assert 'href="?preview=a.3mf" aria-current="true" aria-label="Preview a.3mf"' in table
    assert "Preview lid.FCStd" not in table and "Preview info.pdf" not in table


def test_choosing_another_file(client, library):
    """D-6: the link shows the chosen file; the group choice is kept."""
    make_model(library, "Clip", id=ID, files=("b.stl", "a.3mf"))
    view = viewer(client.get(f"/models/{ID}?preview=b.stl").text)
    assert f'data-src="/models/{ID}/files/b.stl"' in view and 'data-format="stl"' in view
    assert f'data-src="/models/{ID}/files/a.3mf"' in viewer(client.get(f"/models/{ID}?preview=nope.stl").text)


def test_details_without_previewable_file(client, library):
    """PRV-03, AC-4."""
    make_model(library, "Clip", id=ID, files=("lid.FCStd",))
    view = viewer(client.get(f"/models/{ID}").text)
    assert "placeholder.svg" in view and "data-src" not in view
    assert "No 3D preview: this model has no STL, 3MF or OBJ file." in view


def test_large_file_on_demand(client, library):
    """PRV-07, D-3: a button with the size instead of loading."""
    directory = make_model(library, "Clip", id=ID, files=())
    with open(directory / "huge.stl", "wb") as f:
        f.truncate(PREVIEW_LIMIT + 1)
    view = viewer(client.get(f"/models/{ID}").text)
    assert 'data-on-demand="true"' in view and "Show preview (300.0 MB)" in view
    small = make_model(library, "Small", files=("s.stl",))
    other = read_sidecar(small).id
    client.post("/rescan", data={"next": "/"})
    assert 'data-on-demand="false"' in viewer(client.get(f"/models/{other}").text)


# --- choosing the thumbnail file (DET-09, D-7, Q-110, Q-111) -----------------------------------------

def files_header(page_text):
    start = page_text.index('class="files-header"')
    return page_text[start:page_text.index("<table", start)]


def row(page_text, name):
    start = page_text.index(f"<tr><td>{name}</td>")
    return page_text[start:page_text.index("</tr>", start)]


def test_offer_to_use_shown_file(client, library):
    make_model(library, "Clip", id=ID, files=("b.stl", "a.3mf"))
    view = viewer(client.get(f"/models/{ID}?preview=b.stl").text)
    assert f'action="/models/{ID}/thumbnail-file"' in view and 'name="name" value="b.stl"' in view
    assert 'aria-label="Use b.stl as thumbnail" title="Use b.stl as thumbnail"' in view


def test_bar_has_no_marker_for_the_thumbnail(client, library):
    """Q-111: the markers live in the file list."""
    make_model(library, "Clip", id=ID, files=("b.stl", "a.3mf"), preview_file="a.3mf")
    view = viewer(client.get(f"/models/{ID}").text)
    assert "as thumbnail" not in view and "Current thumbnail" not in view and "automatically" not in view


def test_current_thumbnail_marked_in_its_row(client, library):
    """D-7: the icon with the checkmark, left of the preview icon; only in that row."""
    make_model(library, "Clip", id=ID, files=("b.stl", "a.3mf", "info.pdf"))
    text = client.get(f"/models/{ID}?preview=b.stl").text
    marked = row(text, "a.3mf")
    assert 'role="img" aria-label="Current thumbnail" title="Current thumbnail"' in marked  # an icon, no text
    assert 'class="check"' in marked  # the green checkmark
    assert marked.index("Current thumbnail") < marked.index("Preview a.3mf")
    assert "Current thumbnail" not in row(text, "b.stl") and "Current thumbnail" not in row(text, "info.pdf")


def test_automatic_choice_shown_as_active(client, library):
    """D-7: always in the header line; active and not clickable while automatic."""
    make_model(library, "Clip", id=ID, files=("b.stl", "a.3mf"))
    header = files_header(client.get(f"/models/{ID}").text)
    assert f'aria-label="{AUTOMATIC_ACTIVE}" title="{AUTOMATIC_ACTIVE}"' in header
    assert 'class="auto-thumbnail active" role="img"' in header
    assert "thumbnail-file" not in header


def test_chosen_file_offers_automatic(client, library):
    make_model(library, "Clip", id=ID, files=("b.stl", "a.3mf"), preview_file="b.stl")
    text = client.get(f"/models/{ID}?preview=a.3mf").text  # whichever file is shown
    header = files_header(text)
    assert f'aria-label="{AUTOMATIC}" title="{AUTOMATIC}"' in header and ">Automatic<" not in header
    assert f'action="/models/{ID}/thumbnail-file"' in header and 'name="name" value=""' in header
    assert 'name="shown" value="a.3mf"' in header
    assert "Current thumbnail" in row(text, "b.stl")


def test_no_automatic_icon_without_previewable_files(client, library):
    make_model(library, "Clip", id=ID, files=("lid.FCStd",))
    assert "auto-thumbnail" not in client.get(f"/models/{ID}").text


def test_stale_choice_counts_as_automatic(client, library):
    make_model(library, "Clip", id=ID, files=("b.stl",), preview_file="gone.stl")
    assert AUTOMATIC_ACTIVE in files_header(client.get(f"/models/{ID}").text)


def test_use_as_thumbnail(client, library):
    directory = make_model(library, "Clip", id=ID, files=("b.stl", "a.3mf"))
    response = client.post(f"/models/{ID}/thumbnail-file", data={"name": "b.stl"}, follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == f"/models/{ID}?preview=b.stl"
    record = read_sidecar(directory)
    assert record.preview_file == "b.stl" and record.updated_at != "2026-01-01T00:00:00+00:00"
    text = client.get(f"/models/{ID}?preview=b.stl").text
    assert "Current thumbnail" in row(text, "b.stl") and AUTOMATIC in files_header(text)
    assert f'data-thumb-source="/models/{ID}/files/b.stl"' in card(client.get("/").text, ID)  # PRV-05


def test_back_to_automatic(client, library):
    directory = make_model(library, "Clip", id=ID, files=("b.stl", "a.3mf"), preview_file="b.stl")
    response = client.post(f"/models/{ID}/thumbnail-file", data={"name": "", "shown": "b.stl"},
                           follow_redirects=False)
    assert response.headers["location"] == f"/models/{ID}?preview=b.stl"
    assert read_sidecar(directory).preview_file is None


def test_only_the_thumbnail_file_is_written(client, library):
    """D-7: read fresh, so a change made elsewhere since the page was opened is kept."""
    directory = make_model(library, "Clip", id=ID, files=("b.stl", "a.3mf"))
    client.get(f"/models/{ID}")
    sidecar = directory / "3dbutler.json"
    data = json.loads(sidecar.read_text(encoding="utf-8"))
    data.update(description="Written by hand", custom_field=[1, 2])
    sidecar.write_text(json.dumps(data), encoding="utf-8")
    client.post(f"/models/{ID}/thumbnail-file", data={"name": "b.stl"})
    after = json.loads(sidecar.read_text(encoding="utf-8"))
    assert after["description"] == "Written by hand" and after["custom_field"] == [1, 2]
    assert after["preview_file"] == "b.stl"


@pytest.mark.parametrize("name", ["info.pdf", "missing.stl", "../b.stl"])
def test_invalid_thumbnail_file_is_refused(client, library, name):
    directory = make_model(library, "Clip", id=ID, files=("b.stl", "info.pdf"))
    response = client.post(f"/models/{ID}/thumbnail-file", data={"name": name})
    assert response.status_code == 400 and f"{name} is not an STL, 3MF or OBJ file or an image of this model." in response.text
    assert read_sidecar(directory).preview_file is None


def test_unknown_model(client):
    assert client.post("/models/unknown/thumbnail-file", data={"name": "a.stl"}).status_code == 404


def test_edit_page_has_no_thumbnail_choice(client, library):
    """Q-110: the choice moved to the 3D view; saving the edit page keeps it."""
    directory = make_model(library, "Clip", id=ID, files=("b.stl", "a.stl"), preview_file="b.stl")
    page = client.get(f"/models/{ID}/edit").text
    assert "preview_file" not in page and "Thumbnail file" not in page
    stamp = re.search(r'name="fingerprint" value="([^"]+)"', page).group(1)
    client.post(f"/models/{ID}/edit", data={"fingerprint": stamp, "part_file": "a.stl", "part_name": "arm",
                                            "preview_file": "a.stl"})
    record = read_sidecar(directory)
    assert record.file_info["a.stl"] == {"part_name": "arm"} and record.preview_file == "b.stl"
