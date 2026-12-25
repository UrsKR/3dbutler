"""Step 11: images as thumbnails (SPEC-046 IMG-01 to IMG-07; AC-1 to AC-8; Q-229 to Q-233, Q-258, Q-259)."""

import io
import json
import re
import struct
import zipfile
import zlib
from urllib.parse import quote

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler.filetypes import is_image, is_model_file
from threedbutler.settings import Settings, save_settings
from threedbutler.sidecar import read_sidecar
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
GROUP = "9a1e0c6e-0000-4000-8000-00000000d013"
MEMBER = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e72"


def png(width: int = 2, height: int = 1) -> bytes:
    """A small valid PNG."""
    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + b"\xff\x00\x00" * width for _ in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def fcstd_with_picture() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("Document.xml", "<Document/>")
        archive.writestr("thumbnails/Thumbnail.png", png())
    return buffer.getvalue()


def model(library, rel="Home/Shelf", files=(), images=(), **fields):
    directory = make_model(library, rel, id=fields.pop("id", ID), files=files, **fields)
    for name in images:
        (directory / name).write_bytes(png())
    return directory


@pytest.fixture
def client(config_dir, library):
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url=BASE)


def card_thumbnail(page: str) -> dict:
    """The thumbnail attributes of the only card on the overview."""
    (tag,) = re.findall(r'<img class="thumbnail[^>]*>', page)
    return dict(re.findall(r'data-thumb-(source|format|key)="([^"]*)"', tag)) | (
        {"src": re.search(r' src="([^"]*)"', tag).group(1)})


# --- IMG-01: which files are images ---------------------------------------------------------------------------

@pytest.mark.parametrize("name", ["a.jpg", "a.JPEG", "a.png", "a.webp", "photo.Jpg"])
def test_images(name):
    assert is_image(name)
    assert not is_model_file(name)  # an image alone does not make a model folder


@pytest.mark.parametrize("name", ["a.gif", "a.heic", "a.stl", "a.pdf", "jpg"])
def test_not_images(name):
    assert not is_image(name)


# --- IMG-03: the automatic order (Q-229, Q-258, Q-259) --------------------------------------------------------

def test_3d_files_come_first(client, library):
    """AC-2: an image only without 3MF, STL or OBJ."""
    model(library, files=("part.stl",), images=("b.png", "a.jpg"))
    assert card_thumbnail(client.get("/").text)["source"] == f"/models/{ID}/files/part.stl"


def test_first_image_alphabetically(client, library):
    """AC-2, Q-258."""
    model(library, images=("b.png", "a.jpg"))
    thumb = card_thumbnail(client.get("/").text)
    assert thumb["source"] == f"/models/{ID}/files/a.jpg" and thumb["format"] == "image"


def test_image_before_the_picture_of_a_cad_file(client, library):
    """AC-8, Q-259."""
    directory = model(library, images=("photo.png",))
    (directory / "lid.FCStd").write_bytes(fcstd_with_picture())
    assert card_thumbnail(client.get("/").text)["source"] == f"/models/{ID}/files/photo.png"
    page = client.get(f"/models/{ID}").text
    assert page.count('aria-label="Current thumbnail"') == 1  # the image only, not the CAD picture as well


def test_cad_picture_without_images_as_before(client, library):
    directory = model(library)
    (directory / "lid.FCStd").write_bytes(fcstd_with_picture())
    assert card_thumbnail(client.get("/").text)["src"].startswith(f"/models/{ID}/picture/lid.FCStd")


def test_images_in_sub_folders_count(client, library):
    """SPEC-059 SUB-07 (revises AC-3, Q-232)."""
    directory = model(library, files=("part.obj",))
    (directory / "Images").mkdir()
    (directory / "Images" / "photo.jpg").write_bytes(png())
    (directory / "part.obj").unlink()
    page = client.get("/").text
    assert f'data-thumb-source="/models/{ID}/files/Images/photo.jpg"' in page
    assert client.get(f"/models/{ID}/files/{quote('Images/photo.jpg')}").status_code == 200


# --- IMG-02: choosing an image ---------------------------------------------------------------------------------

def test_choose_an_image_as_thumbnail(client, library):
    """AC-1: the chosen image beats the STL; no file of the model changes but the sidecar."""
    directory = model(library, files=("part.stl",), images=("photo.jpg",))
    before = (directory / "photo.jpg").read_bytes()
    response = client.post(f"/models/{ID}/thumbnail-file", data={"name": "photo.jpg"}, follow_redirects=False)
    assert response.status_code == 303
    assert read_sidecar(directory).preview_file == "photo.jpg"
    assert card_thumbnail(client.get("/").text)["source"] == f"/models/{ID}/files/photo.jpg"
    assert (directory / "photo.jpg").read_bytes() == before


def test_other_files_cannot_be_chosen(client, library):
    directory = model(library, files=("part.stl",))
    (directory / "notes.pdf").write_bytes(b"%PDF")
    response = client.post(f"/models/{ID}/thumbnail-file", data={"name": "notes.pdf"})
    assert response.status_code == 400 and "notes.pdf is not" in response.text


# --- IMG-04: the cached copy -----------------------------------------------------------------------------------

def test_thumbnail_of_an_image_is_cached(client, library):
    """IMG-04: the browser sends the scaled copy as PNG, as for 3D files."""
    model(library, images=("photo.png",))
    thumb = card_thumbnail(client.get("/").text)
    stored = client.post(f"/thumbnails/{ID}/{thumb['key']}", content=png(4, 3), headers={"Content-Type": "image/png"})
    assert stored.status_code == 200
    assert card_thumbnail(client.get("/").text)["src"] == stored.json()["url"]


def test_replaced_image_gets_a_new_thumbnail(client, library):
    """AC-6."""
    directory = model(library, images=("photo.png",))
    key = card_thumbnail(client.get("/").text)["key"]
    (directory / "photo.png").write_bytes(png(8, 8))
    client.post("/rescan", data={"next": "/"})  # file details are read on scan, as for 3D files (PRV-04)
    assert card_thumbnail(client.get("/").text)["key"] != key


def test_image_file_is_served_with_its_type(client, library):
    model(library, images=("photo.png", "shot.webp", "pic.jpeg"))
    for name, media in (("photo.png", "image/png"), ("shot.webp", "image/webp"), ("pic.jpeg", "image/jpeg")):
        response = client.get(f"/models/{ID}/files/{name}")
        assert response.status_code == 200 and response.headers["content-type"] == media


# --- IMG-05, IMG-07: the details page ----------------------------------------------------------------------

def test_images_have_their_own_group_in_the_file_list(client, library):
    """AC-7: between "Printable files" and "Other files"."""
    directory = model(library, files=("part.stl",), images=("photo.jpg",))
    (directory / "README.txt").write_text("read me", encoding="utf-8")
    page = client.get(f"/models/{ID}").text
    rows = re.findall(r'scope="rowgroup">([^<]*)</th>', page)
    assert rows == ["Printable files · 1", "Images · 1", "Other files · 1"]
    images = page.split("Images · 1", 1)[1].split("Other files", 1)[0]
    assert "photo.jpg" in images and "README.txt" not in images


def test_image_rows_have_the_preview_icon(client, library):
    model(library, files=("part.stl",), images=("photo.webp",))
    page = client.get(f"/models/{ID}").text
    assert 'aria-label="Preview photo.webp"' in page


def test_preview_of_an_image_in_the_view(client, library):
    """AC-5: the image in the place of the 3D view, with the choice as thumbnail."""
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


def test_automatic_order_text_names_images(client, library):
    model(library, files=("part.stl",), images=("photo.jpg",), preview_file="photo.jpg")
    page = client.get(f"/models/{ID}").text
    assert "first 3MF, otherwise first STL, otherwise first OBJ, otherwise first image" in page


# --- groups (IMG-02, IMG-03 for groups; AC-4, Q-233) ---------------------------------------------------------

def make_group(library, rel, **fields):
    directory = library / rel
    directory.mkdir(parents=True, exist_ok=True)
    data = {"schema_version": 1, "id": GROUP, "title": directory.name, "created_at": "2026-01-01T00:00:00+00:00",
            "updated_at": "2026-01-01T00:00:00+00:00", **fields}
    (directory / "3dbutler-group.json").write_text(json.dumps(data), encoding="utf-8")
    return directory


def test_group_3d_files_of_members_before_own_images(client, library):
    group = make_group(library, "Toys/Minis/Knights")
    (group / "cover.png").write_bytes(png())
    model(library, "Toys/Minis/Knights/Knight", id=MEMBER, files=("knight.stl",))
    assert card_thumbnail(client.get("/").text)["source"] == f"/groups/{GROUP}/files/Knight/knight.stl"


def test_group_own_image_before_member_images(client, library):
    group = make_group(library, "Toys/Minis/Knights")
    (group / "cover.png").write_bytes(png())
    model(library, "Toys/Minis/Knights/Knight", id=MEMBER, images=("a.png",))
    assert card_thumbnail(client.get("/").text)["source"] == f"/groups/{GROUP}/files/cover.png"


def test_member_image_as_group_thumbnail(client, library):
    """AC-4."""
    make_group(library, "Toys/Minis/Knights")
    model(library, "Toys/Minis/Knights/Knight", id=MEMBER, files=("knight.stl",), images=("knight.png",))
    response = client.post(f"/groups/{GROUP}/thumbnail-file", data={"name": "Knight/knight.png"},
                           follow_redirects=False)
    assert response.status_code == 303
    thumb = card_thumbnail(client.get("/").text)
    assert thumb["source"] == f"/groups/{GROUP}/files/Knight/knight.png" and thumb["format"] == "image"
    served = client.get(f"/groups/{GROUP}/files/Knight/knight.png")
    assert served.status_code == 200 and served.headers["content-type"] == "image/png"


def test_group_page_image_preview(client, library):
    make_group(library, "Toys/Minis/Knights")
    model(library, "Toys/Minis/Knights/Knight", id=MEMBER, files=("knight.stl",), images=("knight.png",))
    page = client.get(f"/groups/{GROUP}?preview=Knight/knight.png").text
    assert 'aria-label="Preview knight.png"' in page
    view = page.split('<section class="viewer', 1)[1].split("</section>", 1)[0]
    assert f'<img src="/groups/{GROUP}/files/Knight/knight.png"' in view
