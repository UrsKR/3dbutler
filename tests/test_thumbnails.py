"""Which file or picture becomes the thumbnail (specs/areas/previews.md, PRV-03 to PRV-05, PRV-13, PRV-14, GRP-14)."""

import re
from html import unescape

import pytest
from conftest import STL_BYTES, client_for, make_group, make_model, put, put_model
from meshes import PNG, f3d, fcstd, gcode, png_image

from threedbutler.groups import read_group_record
from threedbutler.library import Library, list_files, model_files
from threedbutler.preview import (
    ThumbnailCache,
    can_be_thumbnail,
    group_thumbnail_source,
    is_previewable,
    picture_source,
    preview_format,
    thumbnail_source,
)
from threedbutler.sidecar import read_sidecar

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
PICTURE = png_image()
GROUP = "9a1e0c6e-0000-4000-8000-00000000d014"
MEMBER = "9a1e0c6e-0000-4000-8000-00000000e014"
OTHER = "5d0e9a2b-7c41-4b8e-a6f3-1e2d3c4b5a69"
G_DUMMY = "9a1e0c6e-0000-4000-8000-00000000d013"
G_SHELF = "9a1e0c6e-0000-4000-8000-0000000005e1"
CORE = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
GYM = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e72"
CLOUD = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e73"


def source(library, files, **fields):
    directory = make_model(library, "Clip", id=ID, files=files, **fields)
    return thumbnail_source(read_sidecar(directory), list_files(directory))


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


def choose(gcode_client, name, shown=None):
    data = {"name": name}
    if shown:
        data["shown"] = shown
    return gcode_client.post(f"/models/{ID}/thumbnail-file", data=data, follow_redirects=False)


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


# --- the automatic choice (PRV-05) --------------------------------------------------------------------------

def test_obj_is_previewable():
    assert is_previewable("a.obj") and is_previewable("A.OBJ")
    assert preview_format("a.Obj") == "obj"
    assert not is_previewable("a.mtl")


def test_stl_before_obj(library):
    """AC-PRV-12."""
    assert source(library, ("a.obj", "b.stl")).name == "b.stl"


def test_3mf_before_obj(library):
    assert source(library, ("a.obj", "b.3mf")).name == "b.3mf"


def test_first_obj_alphabetically(library):
    assert source(library, ("b.obj", "A.obj", "c.FCStd")).name == "A.obj"


def test_chosen_obj_wins(library):
    assert source(library, ("a.obj", "b.stl"), preview_file="a.obj").name == "a.obj"


def test_no_preview_for_step():
    """FIL-02, PRV-03, Q-272."""
    assert not is_previewable("bracket.step") and not can_be_thumbnail("bracket.stp")


def test_files_in_the_model_folder_come_first(library):
    """PRV-05: files directly in the model folder come first, whatever their type."""
    directory = put_model(library, "Dragon", "dragon.stl", "A/plate.3mf", "A/a.png")
    index = Library(library)
    assert [m.title for m in index.search(file_types=["3mf"])] == ["Dragon"]
    record = read_sidecar(directory)
    assert thumbnail_source(record, model_files(directory)).name == "dragon.stl"
    (directory / "dragon.stl").unlink()
    assert thumbnail_source(record, model_files(directory)).name == "A/plate.3mf"


def test_automatic_thumbnail_text_names_obj(client, library):
    make_model(library, "Clip", id=ID, files=("a.stl", "b.obj"))
    text = unescape(client.get(f"/models/{ID}").text)
    assert "The thumbnail is chosen automatically: first 3MF, otherwise first STL, otherwise first OBJ" in text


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
    """Q-275: after printable files and images, before a picture stored in a CAD file."""
    directory = library / "Clip"
    write(directory, "clip.gcode", gcode())
    fcstd(directory / "clip.FCStd", picture=png_image())
    assert picture_source(directory, list_files(directory)).name == "clip.gcode"
    (directory / "photo.png").write_bytes(png_image())
    assert picture_source(directory, list_files(directory)) is None
    (directory / "photo.png").unlink()
    (directory / "clip.stl").write_bytes(STL_BYTES)
    assert picture_source(directory, list_files(directory)) is None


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


# --- groups (GRP-14) ----------------------------------------------------------------------------------------

def test_group_order_with_obj(library):
    """GRP-14 with OBJ: the group's own files first, then 3MF, STL, OBJ."""
    group = put(library / "Home" / "Slatwall" / "Shelf", "own.obj")
    make_group(library, "Home/Slatwall/Shelf")  # Q-291: a record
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


@pytest.mark.parametrize("name", ["Clip/clip.gcode", "tray.gcode"])
def test_gcode_picture_as_group_thumbnail(gcode_group_client, library, name):
    """AC-PRV-06, DET-09, PRV-14."""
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


# --- stored thumbnails of models that are gone (PRV-13) -----------------------------------------------------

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


# --- groups (GRP-14) ----------------------------------------------------------------------------------------

def test_group_thumbnail_source(collection):
    """AC-PRV-16."""
    from threedbutler.preview import group_thumbnail_source

    lib = Library(collection)
    dummy, shelf = lib.get_group(G_DUMMY), lib.get_group(G_SHELF)
    assert group_thumbnail_source(dummy).name == "droid7.3mf"
    assert group_thumbnail_source(shelf).name == "4mm Hooks Spacer/4mm Hooks Spacer 80 x 80.stl"


def test_chosen_thumbnail_in_a_member(collection):
    """GRP-14: the chosen file may be a member's; a file that no longer exists falls back."""
    from threedbutler.preview import group_thumbnail_source

    make_group(collection, "Home/Slatwall/Shelf", G_SHELF, preview_file="Cloud/Cloud 80 x 80.stl")
    assert group_thumbnail_source(Library(collection).get_group(G_SHELF)).name == "Cloud/Cloud 80 x 80.stl"
    make_group(collection, "Home/Slatwall/Shelf", G_SHELF, preview_file="Gone/x.stl")
    assert group_thumbnail_source(Library(collection).get_group(G_SHELF)).name.startswith("4mm")


def test_card_renders_the_group_thumbnail(collection_client):
    """PRV-04 for groups: the card asks for the member file through the group."""
    page = collection_client.get("/").text
    card = page[page.index(f'data-model-id="{G_SHELF}"'):]
    assert f'data-thumb-source="/groups/{G_SHELF}/files/4mm%20Hooks%20Spacer/' in card[:card.index("</article>")]
    response = collection_client.get(f"/groups/{G_SHELF}/files/4mm Hooks Spacer/4mm Hooks Spacer 80 x 80.stl")
    assert response.status_code == 200
    assert collection_client.post(f"/thumbnails/{G_SHELF}/0123456789abcdef0123456789abcdef", content=b"x").status_code == 409


def test_group_files_only_its_own(collection_client, collection):
    """Only previewable files of the group and its members are served."""
    assert collection_client.get(f"/groups/{G_SHELF}/files/../Hook/hook.stl").status_code == 404
    assert collection_client.get(f"/groups/{G_DUMMY}/files/Fitted Torso/guide.pdf").status_code == 404
    assert collection_client.get(f"/groups/{G_DUMMY}/files/droid7.3mf").status_code == 200
    assert collection_client.get("/groups/no-such-group").status_code == 404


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
