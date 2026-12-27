"""Making and storing thumbnails (specs/areas/previews.md, PRV-03, PRV-04, PRV-13, IMG-04)."""

import os
import re
import struct
import zlib

import pytest
from conftest import client_for, make_group, make_model, snapshot
from meshes import PNG

from threedbutler.library import list_files
from threedbutler.preview import (
    PREVIEW_LIMIT,
    InvalidThumbnail,
    ThumbnailCache,
)
from threedbutler.settings import default_cache_dir

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
G_DUMMY = "9a1e0c6e-0000-4000-8000-00000000d013"
G_SHELF = "9a1e0c6e-0000-4000-8000-0000000005e1"
CORE = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
GYM = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e72"
OTHER = "5d0e9a2b-7c41-4b8e-a6f3-1e2d3c4b5a69"


@pytest.fixture
def cache_dir(tmp_path):
    return tmp_path / "cache"


@pytest.fixture
def cached_client(config_dir, library, cache_dir):
    return client_for(config_dir, library, cache_dir=cache_dir)


def card(page_text, model_id):
    start = page_text.index(f'data-model-id="{model_id}"')
    return page_text[start:page_text.index("</article>", start)]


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


def card_thumbnail(page: str) -> dict:
    """The thumbnail attributes of the only card on the overview."""
    (tag,) = re.findall(r'<img class="thumbnail[^>]*>', page)
    return dict(re.findall(r'data-thumb-(source|format|key)="([^"]*)"', tag)) | (
        {"src": re.search(r' src="([^"]*)"', tag).group(1)})


@pytest.fixture
def clip(library):
    directory = make_model(library, "Clip", id=ID, files=("clip.stl",))
    return directory, list_files(directory)[0]


# --- the card (PRV-03, PRV-04) ------------------------------------------------------------------------------

def test_card_without_thumbnail_asks_for_one(cached_client, library):
    """PRV-04: the overview knows what to render."""
    make_model(library, "Clip", id=ID, files=("b.stl", "a.3mf"))
    text = card(cached_client.get("/").text, ID)
    assert "placeholder.svg" in text
    assert f'data-thumb-source="/models/{ID}/files/a.3mf"' in text and 'data-thumb-format="3mf"' in text
    assert re.search(r'data-thumb-key="[0-9a-f]{32}"', text)


def test_card_with_only_cad_file(cached_client, library):
    """AC-PRV-08, PRV-03: placeholder, nothing to render."""
    make_model(library, "Clip", id=ID, files=("lid.FCStd",))
    text = card(cached_client.get("/").text, ID)
    assert "placeholder.svg" in text and "data-thumb-source" not in text


def test_card_with_large_file(cached_client, library):
    """PRV-03, PRV-05: no thumbnail above 300 MB."""
    directory = make_model(library, "Clip", id=ID, files=())
    with open(directory / "huge.stl", "wb") as f:
        f.truncate(PREVIEW_LIMIT + 1)  # sparse, no disk space used
    text = card(cached_client.get("/").text, ID)
    assert "placeholder.svg" in text and "data-thumb-source" not in text


def test_card_renders_the_group_thumbnail(collection_client):
    """PRV-04 for groups: the card asks for the member file through the group."""
    page = collection_client.get("/").text
    card = page[page.index(f'data-model-id="{G_SHELF}"'):]
    assert f'data-thumb-source="/groups/{G_SHELF}/files/4mm%20Hooks%20Spacer/' in card[:card.index("</article>")]
    response = collection_client.get(f"/groups/{G_SHELF}/files/4mm Hooks Spacer/4mm Hooks Spacer 80 x 80.stl")
    assert response.status_code == 200
    assert collection_client.post(f"/thumbnails/{G_SHELF}/0123456789abcdef0123456789abcdef", content=b"x").status_code == 409


# --- a thumbnail from the browser (PRV-04, IMG-04) ----------------------------------------------------------

def test_thumbnail_upload_and_display(cached_client, library, cache_dir):
    """PRV-04: stored outside the library, then shown in grid and list."""
    make_model(library, "Clip", id=ID, files=("clip.stl",))
    before = snapshot(library)
    key = re.search(r'data-thumb-key="([0-9a-f]{32})"', cached_client.get("/").text).group(1)
    response = cached_client.post(f"/thumbnails/{ID}/{key}", content=PNG, headers={"content-type": "image/png"})
    assert response.status_code == 200
    url = response.json()["url"]
    assert url == f"/thumbnails/{ID}/{key}.png"
    assert snapshot(library) == before and any(cache_dir.rglob("*.png"))
    assert f'src="{url}"' in card(cached_client.get("/").text, ID)
    assert f'src="{url}"' in cached_client.get("/?view=list").text
    image = cached_client.get(url)
    assert image.status_code == 200 and image.content == PNG and image.headers["content-type"] == "image/png"


def test_thumbnail_of_an_image_is_cached(client, library):
    """IMG-04: the browser sends the scaled copy as PNG, as for 3D files."""
    model(library, images=("photo.png",))
    thumb = card_thumbnail(client.get("/").text)
    stored = client.post(f"/thumbnails/{ID}/{thumb['key']}", content=png(4, 3), headers={"Content-Type": "image/png"})
    assert stored.status_code == 200
    assert card_thumbnail(client.get("/").text)["src"] == stored.json()["url"]


def test_outdated_upload_is_refused(cached_client, library):
    """AC-PRV-22: a thumbnail of the old file is not stored for the new one."""
    make_model(library, "Clip", id=ID, files=("clip.stl",))
    response = cached_client.post(f"/thumbnails/{ID}/{'a' * 32}", content=PNG, headers={"content-type": "image/png"})
    assert response.status_code == 409
    assert "data-thumb-source" in card(cached_client.get("/").text, ID)


def test_replaced_image_gets_a_new_thumbnail(client, library):
    """AC-PRV-22."""
    directory = model(library, images=("photo.png",))
    key = card_thumbnail(client.get("/").text)["key"]
    (directory / "photo.png").write_bytes(png(8, 8))
    client.post("/rescan", data={"next": "/"})  # file details are read on scan, as for 3D files (PRV-04)
    assert card_thumbnail(client.get("/").text)["key"] != key


def test_invalid_upload_is_refused(cached_client, library):
    make_model(library, "Clip", id=ID, files=("clip.stl",))
    key = re.search(r'data-thumb-key="([0-9a-f]{32})"', cached_client.get("/").text).group(1)
    assert cached_client.post(f"/thumbnails/{ID}/{key}", content=b"GIF89a").status_code == 400
    assert cached_client.post(f"/thumbnails/unknown/{key}", content=PNG).status_code == 404
    assert cached_client.get(f"/thumbnails/{ID}/{key}.png").status_code == 404


def test_cross_site_upload_is_refused(cached_client, library):
    """RUN-02: the local-only protection covers the new address."""
    make_model(library, "Clip", id=ID, files=("clip.stl",))
    response = cached_client.post(f"/thumbnails/{ID}/{'a' * 32}", content=PNG, headers={"origin": "http://evil.example"})
    assert response.status_code == 403


# --- the stored thumbnails (PRV-04, LIB-09) -----------------------------------------------------------------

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
    """AC-PRV-22, PRV-04: a different size or modification time gives a different key."""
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
    """PRV-04: only the thumbnail of the present file is kept."""
    cache = ThumbnailCache(tmp_path / "cache")
    first = cache.store(ID, "a" * 32, PNG)
    other_model = cache.store("other-id", "a" * 32, PNG)
    second = cache.store(ID, "b" * 32, PNG)
    assert not first.exists() and second.exists() and other_model.exists()


@pytest.mark.parametrize("data", [b"", b"GIF89a....", PNG + b"x" * (2 * 1024 * 1024)])
def test_invalid_thumbnails_are_refused(tmp_path, data):
    """PRV-04: PNG only, at most 2 MB."""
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


# --- thumbnails of models that are gone (PRV-13) ------------------------------------------------------------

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


def test_rescan_removes_thumbnails_of_deleted_models(cached_client, library, cache_dir):
    """AC-PRV-23."""
    make_model(library, "Clip", id=ID, files=("clip.stl",))
    hook = make_model(library, "Hook", id=OTHER, files=("hook.stl",))
    page = cached_client.get("/").text
    for model_id in (ID, OTHER):
        key = re.search(rf'data-model-id="{model_id}".*?data-thumb-key="([0-9a-f]{{32}})"', page, re.DOTALL).group(1)
        assert cached_client.post(f"/thumbnails/{model_id}/{key}", content=PNG).status_code == 200
    assert len(list(cache_dir.rglob("*.png"))) == 2
    for path in hook.iterdir():
        path.unlink()
    hook.rmdir()
    cached_client.post("/rescan", data={"next": "/"})
    remaining = list(cache_dir.rglob("*.png"))
    assert len(remaining) == 1 and remaining[0].name.startswith(ThumbnailCache._prefix(ID))
