"""Which file becomes the thumbnail (specs/areas/previews.md, DET-09, PRV-05, PRV-14, PRV-15, GRP-14)."""

import io
import json
import re
import struct
import zipfile
import zlib
from html import unescape
from urllib.parse import quote

import pytest
from conftest import STL_BYTES, client_for, make_group, make_model, put, put_model
from meshes import f3d, fcstd, gcode, png_image

from threedbutler import preview
from threedbutler.groups import read_group_record
from threedbutler.library import Library, list_files, model_files
from threedbutler.preview import (
    can_be_thumbnail,
    group_thumbnail_source,
    is_previewable,
    picture_source,
    thumbnail_source,
)
from threedbutler.sidecar import read_sidecar
from threedbutler.web import files

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8ea1"
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8ea2"
RED, BLUE = png_image(rgb=(200, 0, 0)), png_image(rgb=(0, 0, 200))
PICTURE = png_image()
G_DUMMY = "9a1e0c6e-0000-4000-8000-00000000d013"
G_SHELF = "9a1e0c6e-0000-4000-8000-0000000005e1"
CORE = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
GYM = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e72"
GROUP = "9a1e0c6e-0000-4000-8000-00000000d013"
MEMBER = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e72"
AUTOMATIC = ("Choose the thumbnail automatically (first 3MF, otherwise first STL, otherwise first OBJ, otherwise first image, "
             "otherwise a picture stored in a G-code or CAD file)")
CLOUD = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e73"
AUTOMATIC_ACTIVE = ("The thumbnail is chosen automatically: first 3MF, otherwise first STL, otherwise first OBJ, otherwise first image, "
                    "otherwise a picture stored in a G-code or CAD file")
STORED = "otherwise first image, otherwise a picture stored in a G-code or CAD file"


def source(library, files, **fields):
    directory = make_model(library, "Clip", id=ID, files=files, **fields)
    return thumbnail_source(read_sidecar(directory), list_files(directory))


def group(library, **fields):
    make_model(library, "Shelf/Hook", id=HOOK, files=())
    return make_group(library, "Shelf", SHELF, **fields)


def card_shows(web):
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


def fcstd_with_picture() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("Document.xml", "<Document/>")
        archive.writestr("thumbnails/Thumbnail.png", png())
    return buffer.getvalue()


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


def viewer(page_text):
    start = page_text.index('class="viewer')
    return page_text[start:page_text.index("</section>", start)]


def files_header(page_text):
    start = page_text.index('class="files-header"')
    return page_text[start:page_text.index("<table", start)]


def row(page_text, name):
    start = page_text.index(f"<tr><td>{name}</td>")
    return page_text[start:page_text.index("</tr>", start)]


@pytest.fixture
def gcode_client(config_dir, library):
    directory = make_model(library, "Desk/Clip", id=ID, files=())
    write(directory, "clip.gcode", gcode())
    return client_for(config_dir, library), directory


def choose(gcode_client, name, shown=None):
    data = {"name": name}
    if shown:
        data["shown"] = shown
    return gcode_client.post(f"/models/{ID}/thumbnail-file", data=data, follow_redirects=False)


def test_a_file_outside_the_model_is_not_read(gcode_client, library, monkeypatch):
    """DET-09: only files of the model are looked into."""
    client, _ = gcode_client
    write(library, "outside.gcode", gcode())
    read = []
    monkeypatch.setattr(files, "stored_picture", lambda path: read.append(path.name) or b"")
    for name in ("../../outside.gcode", str(library / "outside.gcode"), "missing.gcode"):
        assert client.post(f"/models/{ID}/thumbnail-file", data={"name": name}).status_code == 400
    assert read == []
    client.post(f"/models/{ID}/thumbnail-file", data={"name": "clip.gcode"})
    assert "clip.gcode" in read


@pytest.fixture
def edit_collection(library):
    """G-3 (Droid7 with an own file) and G-1 (Shelf, members only)."""
    dummy = make_group(library, "Toys & Gaming/Miniatures/Droid7", G_DUMMY, description="Print the 3MF.")
    (dummy / "droid7_v2.3mf").write_bytes(b"3mf")
    make_model(library, "Toys & Gaming/Miniatures/Droid7/Core", id=CORE, files=("frame.stl",))
    make_model(library, "Toys & Gaming/Miniatures/Droid7/Gear Set", id=GYM, files=("gear setup.stl",))
    make_group(library, "Home/Slatwall/Shelf", G_SHELF)
    make_model(library, "Home/Slatwall/Shelf/Cloud", id=CLOUD, files=("Cloud 80 x 80.stl",))
    make_model(library, "Home/Slatwall/Shelf/Hooks", files=("hooks.stl",))
    make_model(library, "Home/Slatwall/Hook", files=("hook.stl",))
    return library


@pytest.fixture
def edit_client(config_dir, edit_collection):
    return client_for(config_dir, edit_collection)


@pytest.fixture
def gcode_group_client(config_dir, library):
    group = make_group(library, "Desk/Organisers", GROUP)
    member = make_model(library, "Desk/Organisers/Clip", id=MEMBER, files=("clip.stl",))
    write(member, "clip.gcode", gcode())
    write(group, "tray.gcode", gcode())
    write(member, "bare.gcode", "G28\n")
    return client_for(config_dir, library)


def thumbnail_file(page):
    return re.sub("<[^>]*>", "", re.search("<dt>Thumbnail file</dt><dd>(.*?)</dd>", page)[1])


# --- the automatic choice (PRV-05) --------------------------------------------------------------------------

def test_first_3mf_before_stl(library):
    """AC-PRV-12."""
    assert source(library, ("b.stl", "a.3mf")).name == "a.3mf"


def test_first_stl_alphabetically(library):
    assert source(library, ("b.stl", "A.stl", "c.FCStd")).name == "A.stl"


def test_stl_before_obj(library):
    """AC-PRV-12."""
    assert source(library, ("a.obj", "b.stl")).name == "b.stl"


def test_3mf_before_obj(library):
    assert source(library, ("a.obj", "b.3mf")).name == "b.3mf"


def test_first_obj_alphabetically(library):
    assert source(library, ("b.obj", "A.obj", "c.FCStd")).name == "A.obj"


def test_no_preview_for_step():
    """PRV-01, PRV-03."""
    assert not is_previewable("bracket.step") and not can_be_thumbnail("bracket.stp")


def test_no_previewable_file(library):
    """PRV-03."""
    assert source(library, ("lid.FCStd", "info.pdf")) is None


def test_files_in_the_model_folder_come_first(library):
    """AC-PRV-14, PRV-05: files directly in the model folder come first, whatever their type."""
    directory = put_model(library, "Dragon", "dragon.stl", "A/plate.3mf", "A/a.png")
    index = Library(library)
    assert [m.title for m in index.search(file_types=["3mf"])] == ["Dragon"]
    record = read_sidecar(directory)
    assert thumbnail_source(record, model_files(directory)).name == "dragon.stl"
    (directory / "dragon.stl").unlink()
    assert thumbnail_source(record, model_files(directory)).name == "A/plate.3mf"


def test_large_files_are_passed_over(web, library, small_limit):
    """AC-PRV-15: for models and groups, on the card and on the page."""
    folder = group(library)
    (folder / "a.3mf").write_bytes(small_limit)
    (folder / "Hook/b.stl").write_bytes(STL_BYTES)
    (folder / "Hook/a.3mf").write_bytes(small_limit)
    assert card_shows(web) == f"/groups/{SHELF}/files/Hook/b.stl"
    assert view(web, f"/groups/{SHELF}")[0] == "Hook/b.stl"
    shown, page, rows = view(web, f"/models/{HOOK}")
    assert shown == "b.stl" and "Show preview" not in page and "b.stl" in rows[0]


@pytest.mark.parametrize(("other", "shown"), [("photo.png", "/files/photo.png"), ("lid.FCStd", "/picture/lid.FCStd")])
def test_images_and_stored_pictures_before_large_files(web, library, small_limit, other, shown):
    """PRV-05."""
    directory = make_model(library, "Hook", id=HOOK, files=())
    (directory / "a.3mf").write_bytes(small_limit)
    (directory / other).write_bytes(RED) if other == "photo.png" else fcstd(directory / other, RED)
    assert shown in card_shows(web)
    assert view(web, f"/models/{HOOK}")[0] == other
    assert "Show preview" in view(web, f"/models/{HOOK}?preview=a.3mf")[1]


def test_a_large_file_that_is_alone_or_chosen(web, library, small_limit):
    """PRV-03, PRV-07: the neutral picture on the card, "Show preview" on the page."""
    directory = make_model(library, "Hook", id=HOOK, files=())
    (directory / "a.3mf").write_bytes(small_limit)
    assert card_shows(web) == "neutral" and "Show preview" in view(web, f"/models/{HOOK}")[1]
    (directory / "b.stl").write_bytes(STL_BYTES)
    web.post("/rescan")
    assert card_shows(web).endswith("b.stl")
    web.post(f"/models/{HOOK}/thumbnail-file", data={"name": "a.3mf"})
    assert card_shows(web) == "neutral" and view(web, f"/models/{HOOK}")[0] == "a.3mf"


# --- images (PRV-05) ----------------------------------------------------------------------------------------

def test_3d_files_come_first(client, library):
    """AC-PRV-12: an image only without 3MF, STL or OBJ."""
    model(library, files=("part.stl",), images=("b.png", "a.jpg"))
    assert card_thumbnail(client.get("/").text)["source"] == f"/models/{ID}/files/part.stl"


def test_first_image_alphabetically(client, library):
    """AC-PRV-12."""
    model(library, images=("b.png", "a.jpg"))
    thumb = card_thumbnail(client.get("/").text)
    assert thumb["source"] == f"/models/{ID}/files/a.jpg" and thumb["format"] == "image"


def test_image_before_the_picture_of_a_cad_file(client, library):
    """AC-PRV-13."""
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
    """PRV-05, SUB-01."""
    directory = model(library, files=("part.obj",))
    (directory / "Images").mkdir()
    (directory / "Images" / "photo.jpg").write_bytes(png())
    (directory / "part.obj").unlink()
    page = client.get("/").text
    assert f'data-thumb-source="/models/{ID}/files/Images/photo.jpg"' in page
    assert client.get(f"/models/{ID}/files/{quote('Images/photo.jpg')}").status_code == 200


# --- pictures in files: only without a printable file (PRV-05) ----------------------------------------------

def test_source_is_first_fcstd_with_picture(library):
    """PRV-05: alphabetical, case ignored; files without picture are skipped."""
    directory = make_model(library, "Lid", id=ID, files=("info.pdf",))
    fcstd(directory / "a.FCStd")
    fcstd(directory / "B.FCStd", PICTURE)
    fcstd(directory / "c.FCStd", png_image(rgb=(1, 2, 3)))
    assert picture_source(directory, list_files(directory)).name == "B.FCStd"


def test_no_freecad_picture_with_printable_files(library):
    """PRV-05, AC-PRV-13."""
    directory = make_model(library, "Lid", id=ID, files=("lid.stl",))
    fcstd(directory / "lid.FCStd", PICTURE)
    assert picture_source(directory, list_files(directory)) is None


def test_printable_file_wins_over_freecad_picture(cached_client, library):
    """AC-PRV-13."""
    directory = make_model(library, "Lid", id=ID, files=("lid.stl",))
    fcstd(directory / "lid.FCStd", PICTURE)
    text = card(cached_client.get("/").text, ID)
    assert "/picture/" not in text and f'data-thumb-source="/models/{ID}/files/lid.stl"' in text


def test_picture_of_a_fusion_file_alone(library):
    directory = model_dir(library, "box.f3d")
    assert picture_source(directory, list_files(directory)).name == "box.f3d"


def test_freecad_picture_before_fusion_picture(library):
    directory = model_dir(library, "z.FCStd", "a.f3d")
    assert picture_source(directory, list_files(directory)).name == "z.FCStd"


def test_no_fusion_picture_with_printable_files(library):
    directory = model_dir(library, "box.f3d", "box.stl")
    assert picture_source(directory, list_files(directory)) is None


def test_no_picture_of_an_f3z_file(library):
    directory = model_dir(library, "box.f3z")
    assert picture_source(directory, list_files(directory)) is None


def test_printable_file_wins_over_fusion_picture(client, library):
    model_dir(library, "box.f3d", "box.stl")
    assert f"/models/{ID}/picture/" not in box_card(client.get("/").text)


def test_picture_order(library):
    """PRV-05: after printable files and images, before a picture stored in a CAD file."""
    directory = library / "Clip"
    write(directory, "clip.gcode", gcode())
    fcstd(directory / "clip.FCStd", picture=png_image())
    assert picture_source(directory, list_files(directory)).name == "clip.gcode"
    (directory / "photo.png").write_bytes(png_image())
    assert picture_source(directory, list_files(directory)) is None
    (directory / "photo.png").unlink()
    (directory / "clip.stl").write_bytes(STL_BYTES)
    assert picture_source(directory, list_files(directory)) is None


# --- groups (GRP-14) ----------------------------------------------------------------------------------------

def test_group_thumbnail_source(collection):
    """AC-PRV-16."""
    from threedbutler.preview import group_thumbnail_source

    lib = Library(collection)
    dummy, shelf = lib.get_group(G_DUMMY), lib.get_group(G_SHELF)
    assert group_thumbnail_source(dummy).name == "droid7.3mf"
    assert group_thumbnail_source(shelf).name == "4mm Hooks Spacer/4mm Hooks Spacer 80 x 80.stl"


def test_group_order_with_obj(library):
    """GRP-14 with OBJ: the group's own files first, then 3MF, STL, OBJ."""
    group = put(library / "Home" / "Slatwall" / "Shelf", "own.obj")
    make_group(library, "Home/Slatwall/Shelf")
    put(group / "Left", "left.stl")
    put(group / "Right", "right.stl")
    lib = Library(library)
    lib.refresh(adopt=True)
    assert group_thumbnail_source(lib.groups[0]).name == "own.obj"
    put(group, "own.stl")
    lib.refresh(adopt=True)
    assert group_thumbnail_source(lib.groups[0]).name == "own.stl"


def test_group_thumbnail_follows_the_member_order(library):
    put_model(library, "Set/A", "z.stl", "Sub/a.stl")
    put_model(library, "Set/B", "b.stl")
    make_group(library, "Set")
    assert group_thumbnail_source(Library(library).groups[0]).name == "A/z.stl"


def test_group_3d_files_of_members_before_own_images(client, library):
    group = make_group(library, "Toys/Minis/Knights", GROUP)
    (group / "cover.png").write_bytes(png())
    model(library, "Toys/Minis/Knights/Knight", id=MEMBER, files=("knight.stl",))
    assert card_thumbnail(client.get("/").text)["source"] == f"/groups/{GROUP}/files/Knight/knight.stl"


def test_group_own_image_before_member_images(client, library):
    group = make_group(library, "Toys/Minis/Knights", GROUP)
    (group / "cover.png").write_bytes(png())
    model(library, "Toys/Minis/Knights/Knight", id=MEMBER, images=("a.png",))
    assert card_thumbnail(client.get("/").text)["source"] == f"/groups/{GROUP}/files/cover.png"


@pytest.mark.parametrize("name", ["frame.FCStd", "Hook/lid.FCStd", "Hook/clip.gcode", "Hook/Parts/lid.FCStd"])
def test_a_stored_picture_for_a_group(web, library, name):
    """AC-PRV-17: on its card and its page, which marks the file."""
    path = group(library) / name
    path.parent.mkdir(exist_ok=True)
    path.write_text(gcode(), encoding="utf-8") if name.endswith("gcode") else fcstd(path, RED)
    address = card_shows(web)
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
    assert card_shows(web).endswith("/frame.FCStd")
    (folder / "Hook/photo.png").write_bytes(BLUE)
    web.post("/rescan")
    assert card_shows(web) == f"/groups/{SHELF}/files/Hook/photo.png"


# --- choosing the thumbnail (DET-09, PRV-15) ----------------------------------------------------------------

def test_selected_preview_file_wins(library):
    assert source(library, ("b.stl", "a.3mf"), preview_file="b.stl").name == "b.stl"


def test_offer_to_use_shown_file(cached_client, library):
    make_model(library, "Clip", id=ID, files=("b.stl", "a.3mf"))
    view = viewer(cached_client.get(f"/models/{ID}?preview=b.stl").text)
    assert f'action="/models/{ID}/thumbnail-file"' in view and 'name="name" value="b.stl"' in view
    assert 'aria-label="Use b.stl as thumbnail" title="Use b.stl as thumbnail"' in view


def test_choosing_a_file_as_thumbnail(cached_client, library):
    directory = make_model(library, "Clip", id=ID, files=("b.stl", "a.3mf"))
    response = cached_client.post(f"/models/{ID}/thumbnail-file", data={"name": "b.stl"}, follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == f"/models/{ID}?preview=b.stl"
    record = read_sidecar(directory)
    assert record.preview_file == "b.stl" and record.updated_at != "2026-01-01T00:00:00+00:00"
    text = cached_client.get(f"/models/{ID}?preview=b.stl").text
    assert "Current thumbnail" in row(text, "b.stl") and AUTOMATIC in files_header(text)
    assert f'data-thumb-source="/models/{ID}/files/b.stl"' in card(cached_client.get("/").text, ID)  # PRV-05


def test_back_to_automatic(cached_client, library):
    directory = make_model(library, "Clip", id=ID, files=("b.stl", "a.3mf"), preview_file="b.stl")
    response = cached_client.post(f"/models/{ID}/thumbnail-file", data={"name": "", "shown": "b.stl"},
                           follow_redirects=False)
    assert response.headers["location"] == f"/models/{ID}?preview=b.stl"
    assert read_sidecar(directory).preview_file is None


def test_only_the_thumbnail_file_is_written(cached_client, library):
    """DET-09: read fresh, so a change made elsewhere since the page was opened is kept."""
    directory = make_model(library, "Clip", id=ID, files=("b.stl", "a.3mf"))
    cached_client.get(f"/models/{ID}")
    sidecar = directory / "3dbutler.json"
    data = json.loads(sidecar.read_text(encoding="utf-8"))
    data.update(description="Written by hand", custom_field=[1, 2])
    sidecar.write_text(json.dumps(data), encoding="utf-8")
    cached_client.post(f"/models/{ID}/thumbnail-file", data={"name": "b.stl"})
    after = json.loads(sidecar.read_text(encoding="utf-8"))
    assert after["description"] == "Written by hand" and after["custom_field"] == [1, 2]
    assert after["preview_file"] == "b.stl"


@pytest.mark.parametrize("name", ["info.pdf", "missing.stl", "../b.stl"])
def test_invalid_thumbnail_file_is_refused(cached_client, library, name):
    directory = make_model(library, "Clip", id=ID, files=("b.stl", "info.pdf"))
    response = cached_client.post(f"/models/{ID}/thumbnail-file", data={"name": name})
    assert response.status_code == 400 and f"{name} is not an STL, 3MF or OBJ file or an image of this model." in response.text
    assert read_sidecar(directory).preview_file is None


def test_choosing_a_thumbnail_for_an_unknown_model(cached_client):
    assert cached_client.post("/models/unknown/thumbnail-file", data={"name": "a.stl"}).status_code == 404


def test_edit_page_has_no_thumbnail_choice(cached_client, library):
    """DET-09: the choice is made in the view; saving "Edit files" keeps it."""
    directory = make_model(library, "Clip", id=ID, files=("b.stl", "a.stl"), preview_file="b.stl")
    page = cached_client.get(f"/models/{ID}/edit").text
    assert "preview_file" not in page and "Thumbnail file" not in page
    stamp = re.search(r'name="fingerprint" value="([^"]+)"', page).group(1)
    cached_client.post(f"/models/{ID}/edit", data={"fingerprint": stamp, "part_file": "a.stl", "part_name": "arm",
                                            "preview_file": "a.stl"})
    record = read_sidecar(directory)
    assert record.file_info["a.stl"] == {"part_name": "arm"} and record.preview_file == "b.stl"


def test_chosen_obj_wins(library):
    assert source(library, ("a.obj", "b.stl"), preview_file="a.obj").name == "a.obj"


def test_choose_an_image_as_thumbnail(client, library):
    """AC-PRV-18: the chosen image beats the STL; no file of the model changes but the sidecar."""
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


# --- a chosen G-code picture (DET-09, PRV-14) ---------------------------------------------------------------

def test_offered_where_the_picture_is_shown(gcode_client):
    gcode_client, directory = gcode_client
    (directory / "clip.stl").write_bytes(STL_BYTES)
    gcode_client.post("/rescan", data={"next": "/"})
    view = gcode_client.get(f"/models/{ID}?preview=clip.gcode").text.split('<section class="viewer', 1)[1]
    assert 'aria-label="Use clip.gcode as thumbnail"' in view.split("</section>", 1)[0]


def test_gcode_picture_as_chosen_thumbnail(gcode_client):
    """AC-PRV-19."""
    gcode_client, directory = gcode_client
    (directory / "clip.stl").write_bytes(STL_BYTES)
    gcode_client.post("/rescan", data={"next": "/"})
    assert choose(gcode_client, "clip.gcode").status_code == 303
    assert read_sidecar(directory).preview_file == "clip.gcode"
    card = gcode_client.get("/").text.split(f'data-model-id="{ID}"', 1)[1].split("</article>", 1)[0]
    assert f"/models/{ID}/picture/clip.gcode" in card and "data-thumb-source" not in card
    page = gcode_client.get(f"/models/{ID}").text
    view = page.split('<section class="viewer', 1)[1].split("</section>", 1)[0]
    assert f"/models/{ID}/picture/clip.gcode" in view
    assert 'aria-label="Use clip.gcode as thumbnail"' not in view
    gcode_row = re.search(r"<tr><td>clip\.gcode</td>.*?</tr>", page, re.DOTALL).group(0)
    stl_row = re.search(r"<tr><td>clip\.stl</td>.*?</tr>", page, re.DOTALL).group(0)
    assert "Current thumbnail" in gcode_row and "Current thumbnail" not in stl_row
    assert "Choose the thumbnail automatically" in page
    choose(gcode_client, "")
    assert read_sidecar(directory).preview_file is None
    page = gcode_client.get(f"/models/{ID}").text
    assert "Current thumbnail" in re.search(r"<tr><td>clip\.stl</td>.*?</tr>", page, re.DOTALL).group(0)


def test_gcode_without_picture_cannot_be_chosen(gcode_client):
    gcode_client, directory = gcode_client
    write(directory, "bare.gcode", "G28\n")
    gcode_client.post("/rescan", data={"next": "/"})
    assert choose(gcode_client, "bare.gcode").status_code == 400


# --- choosing the thumbnail of a group (DET-09) -------------------------------------------------------------

def test_chosen_thumbnail_in_a_member(collection):
    """GRP-14: the chosen file may be a member's; a file that no longer exists falls back."""
    from threedbutler.preview import group_thumbnail_source

    make_group(collection, "Home/Slatwall/Shelf", G_SHELF, preview_file="Cloud/Cloud 80 x 80.stl")
    assert group_thumbnail_source(Library(collection).get_group(G_SHELF)).name == "Cloud/Cloud 80 x 80.stl"
    make_group(collection, "Home/Slatwall/Shelf", G_SHELF, preview_file="Gone/x.stl")
    assert group_thumbnail_source(Library(collection).get_group(G_SHELF)).name.startswith("4mm")


def test_choose_member_file_as_thumbnail(edit_client, edit_collection):
    page = edit_client.get(f"/groups/{G_DUMMY}?preview=Core/frame.stl").text
    assert 'aria-label="Use Core/frame.stl as thumbnail"' in page
    response = edit_client.post(f"/groups/{G_DUMMY}/thumbnail-file", data={"name": "Core/frame.stl"},
                           follow_redirects=False)
    assert response.status_code == 303
    assert read_group_record(edit_collection / "Toys & Gaming/Miniatures/Droid7").preview_file == "Core/frame.stl"
    page = edit_client.get(f"/groups/{G_DUMMY}").text
    assert 'data-name="Core/frame.stl"' in page  # the 3D view starts with it (GRP-14)
    assert "Choose the thumbnail automatically" in page
    edit_client.post(f"/groups/{G_DUMMY}/thumbnail-file", data={"name": ""})
    assert read_group_record(edit_collection / "Toys & Gaming/Miniatures/Droid7").preview_file is None


def test_thumbnail_must_be_a_previewable_file_of_the_group(edit_client):
    for name in ("elsewhere.stl", "../Hook/hook.stl", "Core/missing.stl"):
        assert edit_client.post(f"/groups/{G_DUMMY}/thumbnail-file", data={"name": name}).status_code == 400


@pytest.mark.parametrize("name", ["Clip/clip.gcode", "tray.gcode"])
def test_gcode_picture_as_group_thumbnail(gcode_group_client, library, name):
    """AC-PRV-19, DET-09."""
    from threedbutler.groups import read_group_record
    view = gcode_group_client.get(f"/groups/{GROUP}?preview={name}").text.split('<section class="viewer', 1)[1]
    display = name.split("/")[-1]
    assert f'aria-label="Use {display} as thumbnail"' in view.split("</section>", 1)[0] \
        or f'aria-label="Use {name} as thumbnail"' in view.split("</section>", 1)[0]
    response = gcode_group_client.post(f"/groups/{GROUP}/thumbnail-file", data={"name": name}, follow_redirects=False)
    assert response.status_code == 303
    assert read_group_record(library / "Desk" / "Organisers").preview_file == name
    card = gcode_group_client.get("/").text.split(f'data-model-id="{GROUP}"', 1)[1].split("</article>", 1)[0]
    assert f"/groups/{GROUP}/picture/{name}" in card
    page = gcode_group_client.get(f"/groups/{GROUP}").text
    assert f"/groups/{GROUP}/picture/{name}" in page.split('<section class="viewer', 1)[1].split("</section>", 1)[0]
    row = re.search(rf"<tr><td>{re.escape(display)}</td>.*?</tr>", page, re.DOTALL).group(0)
    assert "Group thumbnail" in row
    assert "Choose the thumbnail automatically" in page


def test_group_gcode_without_picture_cannot_be_chosen(gcode_group_client):
    response = gcode_group_client.post(f"/groups/{GROUP}/thumbnail-file", data={"name": "Clip/bare.gcode"},
                                 follow_redirects=False)
    assert response.status_code == 400


def test_member_image_as_group_thumbnail(client, library):
    """AC-PRV-19."""
    make_group(library, "Toys/Minis/Knights", GROUP)
    model(library, "Toys/Minis/Knights/Knight", id=MEMBER, files=("knight.stl",), images=("knight.png",))
    response = client.post(f"/groups/{GROUP}/thumbnail-file", data={"name": "Knight/knight.png"},
                           follow_redirects=False)
    assert response.status_code == 303
    thumb = card_thumbnail(client.get("/").text)
    assert thumb["source"] == f"/groups/{GROUP}/files/Knight/knight.png" and thumb["format"] == "image"
    served = client.get(f"/groups/{GROUP}/files/Knight/knight.png")
    assert served.status_code == 200 and served.headers["content-type"] == "image/png"


def test_only_what_can_be_chosen_is_offered_for_a_group(web, library):
    """DET-09: the picture of a CAD file is shown, but not offered as thumbnail; that of a G-code file is."""
    folder = group(library)
    fcstd(folder / "frame.FCStd", RED)
    assert "as thumbnail" not in web.get(f"/groups/{SHELF}").text
    (folder / "frame.FCStd").unlink()
    (folder / "clip.gcode").write_text(gcode(), encoding="utf-8")
    web.post("/rescan")
    assert "Use clip.gcode as thumbnail" in web.get(f"/groups/{SHELF}").text


# --- a chosen file that is gone (PRV-14) --------------------------------------------------------------------

def test_unusable_selection_falls_back(library):
    """PRV-14: the file is missing or cannot be a thumbnail."""
    assert source(library, ("b.stl",), preview_file="gone.stl").name == "b.stl"
    assert source(library, ("b.stl", "info.pdf"), preview_file="info.pdf").name == "b.stl"


def test_stale_choice_counts_as_automatic(cached_client, library):
    make_model(library, "Clip", id=ID, files=("b.stl",), preview_file="gone.stl")
    assert AUTOMATIC_ACTIVE in files_header(cached_client.get(f"/models/{ID}").text)


def test_chosen_gcode_that_lost_its_picture_counts_as_no_choice(gcode_client):
    """PRV-11, DET-09, PRV-14, PRV-05."""
    gcode_client, directory = gcode_client
    (directory / "clip.stl").write_bytes(STL_BYTES)
    gcode_client.post("/rescan", data={"next": "/"})
    choose(gcode_client, "clip.gcode")
    write(directory, "clip.gcode", gcode(pictures=()))
    gcode_client.post("/rescan", data={"next": "/"})
    card = gcode_client.get("/").text.split(f'data-model-id="{ID}"', 1)[1].split("</article>", 1)[0]
    assert "clip.stl" in card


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
    assert thumbnail_file(web.get(address).text) == "old.stl" and card_shows(web).endswith("old.stl")


# --- what the page says (PRV-15) ----------------------------------------------------------------------------

def test_bar_has_no_marker_for_the_thumbnail(cached_client, library):
    """PRV-15: the markers are in the file list."""
    make_model(library, "Clip", id=ID, files=("b.stl", "a.3mf"), preview_file="a.3mf")
    view = viewer(cached_client.get(f"/models/{ID}").text)
    assert "as thumbnail" not in view and "Current thumbnail" not in view and "automatically" not in view


def test_current_thumbnail_marked_in_its_row(cached_client, library):
    """PRV-15: the icon with the checkmark, left of the preview icon; only in that row."""
    make_model(library, "Clip", id=ID, files=("b.stl", "a.3mf", "info.pdf"))
    text = cached_client.get(f"/models/{ID}?preview=b.stl").text
    marked = row(text, "a.3mf")
    assert 'role="img" aria-label="Current thumbnail" title="Current thumbnail"' in marked  # an icon, no text
    assert 'class="check"' in marked  # the green checkmark
    assert marked.index("Current thumbnail") < marked.index("Preview a.3mf")
    assert "Current thumbnail" not in row(text, "b.stl") and "Current thumbnail" not in row(text, "info.pdf")


def test_automatic_choice_shown_as_active(cached_client, library):
    """PRV-15: always in the header line; active and not clickable while automatic."""
    make_model(library, "Clip", id=ID, files=("b.stl", "a.3mf"))
    header = files_header(cached_client.get(f"/models/{ID}").text)
    assert f'aria-label="{AUTOMATIC_ACTIVE}" title="{AUTOMATIC_ACTIVE}"' in header
    assert 'class="auto-thumbnail active" role="img"' in header
    assert "thumbnail-file" not in header


def test_chosen_file_offers_automatic(cached_client, library):
    make_model(library, "Clip", id=ID, files=("b.stl", "a.3mf"), preview_file="b.stl")
    text = cached_client.get(f"/models/{ID}?preview=a.3mf").text  # whichever file is shown
    header = files_header(text)
    assert f'aria-label="{AUTOMATIC}" title="{AUTOMATIC}"' in header and ">Automatic<" not in header
    assert f'action="/models/{ID}/thumbnail-file"' in header and 'name="name" value=""' in header
    assert 'name="shown" value="a.3mf"' in header
    assert "Current thumbnail" in row(text, "b.stl")


def test_no_automatic_icon_without_previewable_files(cached_client, library):
    make_model(library, "Clip", id=ID, files=("lid.FCStd",))
    assert "auto-thumbnail" not in cached_client.get(f"/models/{ID}").text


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
