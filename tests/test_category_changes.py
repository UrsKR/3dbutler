"""Changing the category of a model or group (specs/areas/categories.md, CAT-04, CAT-05, CAT-13, DEP-14 to DEP-16, DEP-19)."""

import html
import json
import re

import pytest
from conftest import client_for, make_group, make_model, snapshot

from threedbutler import moving
from threedbutler.library import Library
from threedbutler.moving import MoveRefused, move_model, remove_empty_directories

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
RACK = "9a1e0c6e-0000-4000-8000-000000001811"
GROUP = "9a1e0c6e-0000-4000-8000-000000001812"
G_SHELF = "9a1e0c6e-0000-4000-8000-0000000018e1"
G_KIT = "9a1e0c6e-0000-4000-8000-0000000018e2"
HOOK = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b18e1"
CLOUD = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b18e2"
PEG = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b18e3"
LOOSE = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b18e4"


@pytest.fixture
def lid(library):
    return make_model(library, "Home/Kitchen/Lid rack", id=ID, files=("lid.stl", "lid.FCStd"))


@pytest.fixture
def kitchen(library):
    """AC-CAT-08: "Lid rack" and "Pot stand" in Home / Kitchen."""
    make_model(library, "Home/Kitchen/Lid rack", id=RACK)
    make_model(library, "Home/Kitchen/Pot stand")
    return library


@pytest.fixture
def http(config_dir, kitchen):
    return client_for(config_dir, kitchen)


def refused(library, directory, category, subcategory, text):
    before = snapshot(library)
    with pytest.raises(MoveRefused) as caught:
        move_model(library, directory, category, subcategory)
    assert text in str(caught.value)
    assert snapshot(library) == before


@pytest.fixture
def client(config_dir, library, lid):
    make_model(library, "Garden/Hose clip")
    return client_for(config_dir, library)


@pytest.fixture
def shelf(library):
    """AC-CAT-12 to AC-CAT-14, AC-GRP-05: "Hook" in Home / Slatwall; group "Shelf" there with "Cloud" (wall) and "Peg" (gift);
    group "Kit" in Workshop; "Loose" in the library folder; a "hook" folder in Garden for a clash."""
    make_model(library, "Home/Slatwall/Hook", id=HOOK)
    make_group(library, "Home/Slatwall/Shelf", G_SHELF)
    make_model(library, "Home/Slatwall/Shelf/Cloud", id=CLOUD, keywords=["wall"])
    make_model(library, "Home/Slatwall/Shelf/Peg", id=PEG, keywords=["gift", "Wall"])
    make_group(library, "Workshop/Kit", G_KIT)
    make_model(library, "Workshop/Kit/Part")
    make_model(library, "Loose", id=LOOSE)
    make_model(library, "Garden/hook")
    return library


@pytest.fixture
def shelf_http(config_dir, shelf):
    return client_for(config_dir, shelf)


def page_text(response):
    return html.unescape(response.text)


def chips(page):  # TRL-05: in place of the pen icon
    return re.search(r'<div class="category-path"[^>]*>', page).group(0)


def category_blocks(page):
    return re.findall(r'<(?:div|td) class="location card-category"[^>]*>[^<]*', page)


# --- moving the folder (CAT-04, CAT-09) ---------------------------------------------------------------------

def test_move_to_new_subcategory(library, lid):
    """AC-CAT-09: the files move along, the emptied directory is deleted."""
    target = move_model(library, lid, "Home", "Storage")
    assert target == library / "Home" / "Storage" / "Lid rack"
    assert sorted(p.name for p in target.iterdir()) == ["3dbutler.json", "lid.FCStd", "lid.stl"]
    assert not (library / "Home" / "Kitchen").exists()
    assert (library / "Home").is_dir()


def test_existing_spelling_is_reused(library, lid):
    """AC-CAT-08, AC-CAT-09, CAT-09, CAT-04."""
    (library / "Garden").mkdir()
    target = move_model(library, lid, " garden ", None)
    assert target == library / "Garden" / "Lid rack"
    assert not (library / "Home").exists()


def test_new_names_follow_naming_rule(library, lid):
    """CAT-09, CAT-04, LIB-05; "/" separates levels (DEP-06)."""
    assert move_model(library, lid, "Tools: Hand", "a/b") == library / "Tools- Hand" / "a" / "b" / "Lid rack"


def test_out_of_every_category(library, lid):
    """TRL-05, DEP-06: an empty path means "Uncategorized"."""
    assert move_model(library, lid, "", "") == library / "Lid rack"


def test_unchanged_location_does_nothing(library, lid):
    """TRL-05, DEP-06."""
    before = snapshot(library)
    assert move_model(library, lid, "home", "KITCHEN") == lid
    assert snapshot(library) == before


def test_sidecar_is_unchanged(library, lid):
    """CAT-03: the location is not stored in the sidecar."""
    before = (lid / "3dbutler.json").read_bytes()
    target = move_model(library, lid, "Garden", None)
    assert (target / "3dbutler.json").read_bytes() == before


def test_move_into_a_new_deeper_level(http, kitchen):
    """AC-CAT-08 (DEP-06): the level Lids is created; Home / Kitchen keeps its other model."""
    response = http.post(f"/models/{RACK}/category", data={"new_path": "Home / Kitchen / Lids"})  # DEP-16
    assert response.status_code == 200
    assert (kitchen / "Home" / "Kitchen" / "Lids" / "Lid rack" / "3dbutler.json").is_file()
    assert (kitchen / "Home" / "Kitchen" / "Pot stand").is_dir()
    assert Library(kitchen).get(RACK).path == ("Home", "Kitchen", "Lids")


def test_existing_levels_keep_their_spelling(http, kitchen):
    """AC-CAT-08 (CAT-09, CAT-13): `home / kitchen / Lids` uses the folders Home and Kitchen."""
    http.post(f"/models/{RACK}/category", data={"new_path": "home / kitchen / Lids"})
    assert sorted(p.name for p in kitchen.iterdir()) == ["Home"]
    assert (kitchen / "Home" / "Kitchen" / "Lids" / "Lid rack").is_dir()


def test_move_a_group_into_a_deeper_level(http, kitchen):
    """DEP-06 (GRP-17): the group moves with its members."""
    make_group(kitchen, "Toys/Set", GROUP)
    make_model(kitchen, "Toys/Set/Member")
    http.post("/rescan", data={"next": "/"})
    response = http.post(f"/groups/{GROUP}/category", data={"new_path": "Toys / Figures / Sets"})  # DEP-16
    assert response.status_code == 200
    assert (kitchen / "Toys" / "Figures" / "Sets" / "Set" / "Member" / "3dbutler.json").is_file()


# --- refusals (CAT-13, LIB-16) ------------------------------------------------------------------------------

def test_target_exists(library, lid):
    """AC-LIB-07."""
    make_model(library, "Home/Storage/lid RACK")
    refused(library, lid, "Home", "Storage", "already exists")


def test_target_exists_as_file(library, lid):
    (library / "Garden").mkdir()
    (library / "Garden" / "Lid rack").write_text("x")
    refused(library, lid, "Garden", None, "already exists")


def test_into_a_model_directory(library, lid):
    """AC-CAT-10, LIB-13."""
    make_model(library, "Garden Clip")
    refused(library, lid, "Garden Clip", None, "is a model folder, not a category")
    make_model(library, "Home/Hook")
    refused(library, lid, "Home", "hook", "Home / Hook is a model folder, not a category")


def test_subcategory_needs_category(library, lid):
    """CAT-02."""
    refused(library, lid, "", "Kitchen", "needs a category")


def test_unusable_name_of_a_level(library, lid):
    refused(library, lid, "...", None, "usable")


def test_model_directory_gone(library, lid):
    gone = library / "Home" / "Gone"
    refused(library, gone, "Garden", None, "no longer exists")


def test_failed_rename_restores(library, lid, monkeypatch):
    """AC-CAT-11, LIB-16: created directories are removed again."""
    def fail(source, target):
        raise PermissionError(13, "Permission denied")
    monkeypatch.setattr(moving, "_rename", fail)
    before = snapshot(library)
    with pytest.raises(MoveRefused) as caught:
        move_model(library, lid, "Garden", "Tools")
    assert "Permission denied" in str(caught.value)
    assert snapshot(library) == before


def test_move_refuses_an_empty_level(http, kitchen):
    """CAT-09, CAT-13: nothing moves; the message names the problem."""
    response = http.post(f"/models/{RACK}/category", data={"new_path": "Home //Lids"})
    assert response.status_code == 400 and "empty level" in response.json()["error"]
    assert (kitchen / "Home" / "Kitchen" / "Lid rack").is_dir()


def test_move_refuses_a_model_folder_as_level(kitchen):
    """DEP-13 (server side): a level that is a model folder is refused (LIB-13)."""
    with pytest.raises(MoveRefused, match="model folder"):
        move_model(kitchen, kitchen / "Home" / "Kitchen" / "Lid rack", "Home / Kitchen / Pot stand")


# --- levels that become empty (CAT-05, LIB-19) --------------------------------------------------------------

def test_metadata_files_count_as_empty(library, lid):
    """AC-CAT-09."""
    (library / "Home" / "Kitchen" / ".DS_Store").write_bytes(b"x")
    (library / "Home" / "Thumbs.db").write_bytes(b"x")
    move_model(library, lid, "Garden", None)
    assert not (library / "Home").exists()


def test_other_files_keep_the_directory(library, lid):
    """AC-CAT-09: a hidden file other than metadata keeps the directory."""
    (library / "Home" / "Kitchen" / ".notes").write_text("x")
    move_model(library, lid, "Garden", None)
    assert (library / "Home" / "Kitchen" / ".notes").exists()


def test_sibling_model_keeps_the_directory(library, lid):
    make_model(library, "Home/Hook")
    move_model(library, lid, "Garden", None)
    assert not (library / "Home" / "Kitchen").exists()
    assert (library / "Home" / "Hook").is_dir()


def test_root_is_never_removed(library):
    directory = make_model(library, "Clip")
    (library / "Clip" / "3dbutler.json").unlink()
    for p in directory.iterdir():
        p.unlink()
    directory.rmdir()
    assert remove_empty_directories(library, library) == []
    assert library.is_dir()


def test_failed_cleanup_keeps_the_move(library, lid, monkeypatch):
    """LIB-19: the move counts as done."""
    def fail(path):
        raise PermissionError(13, "Permission denied")
    monkeypatch.setattr(moving, "_rmdir", fail)
    target = move_model(library, lid, "Garden", None)
    assert target.is_dir() and (library / "Home" / "Kitchen").is_dir()


def test_empty_levels_are_deleted_at_any_depth(kitchen):
    """CAT-05, LIB-19: the levels left empty by a move are deleted, however deep."""
    deep = make_model(kitchen, "A/B/C/D/Deep part")
    move_model(kitchen, deep, "Home")
    assert not (kitchen / "A").exists()


# --- the panel on the pages (DEP-14, DEP-16, TRL-05) --------------------------------------------------------

def test_move_panel_data(client):
    """TRL-05, DEP-06: prefilled, with suggestions (DEP-16)."""
    page = client.get(f"/models/{ID}").text
    assert 'data-path="Home / Kitchen"' in page
    assert '<option value="Garden">' in page and '<option value="Home / Kitchen">' in page


def test_move_via_panel(client, library):
    """AC-CAT-08, AC-CAT-09: same address afterwards, overview counts updated."""
    response = client.post(f"/models/{ID}/category", data={"new_path": "garden"})
    assert response.json() == {"path": "Garden", "url": f"/models/{ID}"}
    assert (library / "Garden" / "Lid rack").is_dir() and not (library / "Home").exists()
    page = client.get(f"/models/{ID}").text
    assert '<a href="/?cat=Garden" title="Garden">Garden</a>' in page  # TRL-01
    overview = client.get("/").text
    assert "Home" not in overview.split('class="categories"')[1].split("</nav>")[0]


def test_refusal_when_moving_a_model_via_panel(client, library):
    make_model(library, "Garden/Lid rack")
    response = client.post(f"/models/{ID}/category", data={"new_path": "Garden"})
    assert response.status_code == 400 and "already exists" in response.json()["error"]
    assert (library / "Home" / "Kitchen" / "Lid rack").is_dir()


def test_sidecar_untouched_via_panel(client, library):
    before = json.loads((library / "Home" / "Kitchen" / "Lid rack" / "3dbutler.json").read_text(encoding="utf-8"))
    client.post(f"/models/{ID}/category", data={"new_path": "Garden / Tools"})
    after = json.loads((library / "Garden" / "Tools" / "Lid rack" / "3dbutler.json").read_text(encoding="utf-8"))
    assert after == before


def test_details_page_has_the_path_for_the_panel(http):
    """DEP-06, DEP-16: the whole path for the panel's one field; suggestions of every existing level."""
    page = http.get(f"/models/{RACK}").text
    assert 'data-path="Home / Kitchen"' in page
    assert '<option value="Home / Kitchen">' in page and '<option value="Home">' in page


def test_move_a_model(shelf_http, shelf):
    """AC-CAT-12: the answer gives the new path; the index follows without a rescan."""
    response = shelf_http.post(f"/models/{HOOK}/category", data={"new_path": "workshop / Wall"})
    assert response.status_code == 200
    assert response.json() == {"path": "Workshop / Wall", "url": f"/models/{HOOK}"}
    assert (shelf / "Workshop" / "Wall" / "Hook").is_dir()
    assert not (shelf / "Home" / "Slatwall" / "Hook").exists()
    assert shelf_http.app.state.butler.library().get(HOOK).path == ("Workshop", "Wall")


def test_move_to_uncategorized(shelf_http, shelf):
    response = shelf_http.post(f"/models/{HOOK}/category", data={"new_path": ""})
    assert response.json() == {"path": "", "url": f"/models/{HOOK}"}
    assert (shelf / "Hook").is_dir()


def test_unchanged_path_moves_nothing(shelf_http, shelf):
    response = shelf_http.post(f"/models/{CLOUD}/category", data={"new_path": "Home / Slatwall"})
    assert response.json() == {"path": "Home / Slatwall", "url": f"/models/{CLOUD}"}
    assert (shelf / "Home" / "Slatwall" / "Shelf" / "Cloud").is_dir()
    assert shelf_http.app.state.butler.library().get(CLOUD).group == G_SHELF


def test_category_takes_a_member_out_of_its_group(shelf_http, shelf):
    """AC-CAT-13: the model leaves the group; the group keeps its other member."""
    response = shelf_http.post(f"/models/{CLOUD}/category", data={"new_path": "Workshop"})
    assert response.json() == {"path": "Workshop", "url": f"/models/{CLOUD}"}
    assert (shelf / "Workshop" / "Cloud").is_dir()
    lib = shelf_http.app.state.butler.library()
    assert lib.get(CLOUD).group is None
    assert [m.record.title for m in lib.get_group(G_SHELF).member_models] == ["Peg"]
    assert f"/groups/{G_SHELF}" not in page_text(shelf_http.get(f"/models/{CLOUD}"))


def test_last_member_leaving_removes_the_group(shelf_http, shelf):
    """GRP-26: the page then says the empty group was removed."""
    shelf_http.post(f"/models/{CLOUD}/category", data={"new_path": "Workshop"})
    response = shelf_http.post(f"/models/{PEG}/category", data={"new_path": "Workshop"})
    assert response.json() == {"path": "Workshop", "url": f"/models/{PEG}?group_removed=Shelf"}
    assert not (shelf / "Home" / "Slatwall" / "Shelf").exists()
    assert shelf_http.app.state.butler.library().get_group(G_SHELF) is None


def test_move_a_group_with_its_members(shelf_http, shelf):
    """AC-CAT-14."""
    response = shelf_http.post(f"/groups/{G_SHELF}/category", data={"new_path": "Workshop"})
    assert response.json() == {"path": "Workshop", "url": f"/groups/{G_SHELF}"}
    assert (shelf / "Workshop" / "Shelf" / "Cloud").is_dir() and (shelf / "Workshop" / "Shelf" / "Peg").is_dir()
    lib = shelf_http.app.state.butler.library()
    assert lib.get_group(G_SHELF).path == ("Workshop",) and len(lib.get_group(G_SHELF).member_models) == 2
    assert Library(shelf).get(CLOUD).path == ("Workshop",)


def test_refusal_when_moving_a_model_or_group(shelf_http, shelf):
    response = shelf_http.post(f"/models/{HOOK}/category", data={"new_path": "Garden"})
    assert response.status_code == 400 and "already exists" in response.json()["error"]
    assert (shelf / "Home" / "Slatwall" / "Hook").is_dir()
    response = shelf_http.post(f"/groups/{G_SHELF}/category", data={"new_path": "Workshop / Kit"})
    assert response.status_code == 400 and "group folder" in response.json()["error"]


def test_unknown_model_or_group(shelf_http):
    assert shelf_http.post("/models/unknown/category", data={"new_path": "Home"}).status_code == 404
    assert shelf_http.post("/groups/unknown/category", data={"new_path": "Home"}).status_code == 404


def test_model_page_offers_category_and_grouping(shelf_http):
    """DEP-16, MEM-08, AC-GRP-19."""
    page = page_text(shelf_http.get(f"/models/{HOOK}"))
    button = chips(page)
    assert f'data-edit-category="/models/{HOOK}/category"' in button
    assert f'data-describe="model={HOOK}"' in button and 'data-path="Home / Slatwall"' in button
    assert 'data-title="Hook"' in button
    assert f'href="/models/{HOOK}/group" aria-label="Add to a group"' in page
    assert '/move"' not in page
    member = page_text(shelf_http.get(f"/models/{CLOUD}"))
    assert f'href="/models/{CLOUD}/group" aria-label="Change group"' in member
    assert 'data-path="Home / Slatwall"' in chips(member)


def test_old_move_addresses_are_gone(shelf_http):
    """CAT-04 (Q-304): the category is changed in place only."""
    assert shelf_http.get(f"/models/{HOOK}/move").status_code == 404
    assert shelf_http.post(f"/models/{HOOK}/move", data={"category": "Workshop"}).status_code == 404
    assert shelf_http.get(f"/groups/{G_SHELF}/move").status_code == 404
    assert shelf_http.post(f"/groups/{G_SHELF}/move", data={"category": "Workshop"}).status_code == 404


# --- the overview's cards (DEP-19) --------------------------------------------------------------------------

@pytest.mark.parametrize("view", ["grid", "list"])
def test_cards_carry_the_category_for_the_panel(shelf_http, view):
    page = page_text(shelf_http.get(f"/?view={view}"))
    blocks = category_blocks(page)
    hook = next(b for b in blocks if f"/models/{HOOK}/category" in b)
    assert f'data-describe="model={HOOK}"' in hook and 'data-title="Hook"' in hook
    assert hook.endswith(">Home / Slatwall")
    shelf_card = next(b for b in blocks if f"/groups/{G_SHELF}/category" in b)  # Q-307
    assert f'data-describe="group={G_SHELF}"' in shelf_card and shelf_card.endswith(">Home / Slatwall")
    loose = next(b for b in blocks if f"/models/{LOOSE}/category" in b)  # Q-308: "Add category" from the script
    assert loose.endswith(">")
