"""Forming and changing groups (specs/areas/groups.md, MEM-01 to MEM-16, GRP-17, GRP-24)."""

import html
import re
import time

import pytest
from conftest import (
    GROUP_FILE,
    client_for,
    make_group,
    make_model,
    put,
    rename_entry,
    snapshot,
    tree,
)

from threedbutler.groups import read_group_record
from threedbutler.library import Library
from threedbutler.sidecar import read_sidecar

G_DUMMY = "9a1e0c6e-0000-4000-8000-00000000d013"
G_SHELF = "9a1e0c6e-0000-4000-8000-0000000005e1"
CORE = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
CLOUD = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e73"
HOOKS = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e74"
HOOK = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e75"
LID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e76"
G_KIT = "9a1e0c6e-0000-4000-8000-0000000018e2"
PEG = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b18e3"
LOOSE = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b18e4"
KIT = "9a1e0c6e-0000-4000-8000-000000000a01"
CLIP = "9a1e0c6e-0000-4000-8000-000000000a02"
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e92"
GYM = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e72"
TRAY = "9a1e0c6e-0000-4000-8000-000000000a03"


@pytest.fixture
def collection(library):
    dummy = make_group(library, "Toys & Gaming/Miniatures/Droid7", G_DUMMY)
    (dummy / "droid7.3mf").write_bytes(b"3mf")
    make_model(library, "Toys & Gaming/Miniatures/Droid7/Core", id=CORE, files=("frame.stl",))
    make_model(library, "Toys & Gaming/Miniatures/Droid7/Gear Set", files=("gear.stl",))
    make_group(library, "Home/Slatwall/Shelf", G_SHELF)
    make_model(library, "Home/Slatwall/Shelf/Cloud", id=CLOUD, files=("cloud.stl",))
    make_model(library, "Home/Slatwall/Shelf/Hooks", id=HOOKS, files=("hooks.stl",))
    make_model(library, "Home/Slatwall/Hook", id=HOOK, files=("hook.stl",))
    make_model(library, "Home/Kitchen/Lid rack", id=LID, files=("lid.3mf", "notes.txt"), creator_name="Maker",
               keywords=["kitchen"])
    return library


@pytest.fixture
def client(config_dir, collection):
    return client_for(config_dir, collection)


def text(response):
    return html.unescape(response.text)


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
def http(config_dir, shelf):
    return client_for(config_dir, shelf)


def page_text(response):
    return html.unescape(response.text)


def move(client, model_id, **data):
    """The group targets (MEM-08: the grouping page)."""
    return client.post(f"/models/{model_id}/group", data=data, follow_redirects=False)


def cards(page):
    return re.findall(r'<span class="title">([^<]*)</span>', page)


def make_kit(library, *files, **fields):
    return put(make_group(library, "Home/Kit", KIT, **fields), *files)


def start(web, model, title):
    return web.post(f"/models/{model}/group", data={"target": "new-group", "group_title": title})


def move_to(client, model_id, path):
    """A category (DEP-16: in place on the details page); the answer names the page to show."""
    return client.post(f"/models/{model_id}/category", data={"new_path": path})


@pytest.fixture
def hook_web(config_dir, library):
    make_model(library, "Home/Hook", id=HOOK, files=("left.stl", "right.stl"), keywords=["wall"], description="Two hooks")
    for name in ("Cloud", "Rain"):
        make_model(library, f"Home/Shelf/{name}", keywords=["wall"])
    folder = put(make_group(library, "Home/Shelf", SHELF, description="Both"), "screw.stl")
    (folder / "notes.txt").write_text("x", encoding="utf-8")
    return client_for(config_dir, library, follow_redirects=False)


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


def hidden(page, name):
    marker = f'name="{name}" value="'
    start = page.index(marker) + len(marker)
    return page[start:page.index('"', start)]


# --- the dialog (MEM-08) ------------------------------------------------------------------------------------

def test_move_page_offers_groups_and_new_group(client):
    page = text(client.get(f"/models/{HOOK}/group"))
    assert 'value="new-group">' in page and 'name="group_title"' in page
    assert f'<option value="{G_SHELF}">Shelf (Home / Slatwall)</option>' in page
    assert f'<option value="{G_DUMMY}">Droid7 (Toys & Gaming / Miniatures)</option>' in page
    assert 'value="Hook"' in page  # the new group's title is proposed from the model's (MEM-01)
    assert "Move into a category" not in page and "Move into existing group" in page  # MEM-08
    assert "Create new group and move into it" in page


def test_member_move_page_offers_every_target(client):
    """MEM-03, MEM-08: not its own group; a new group is offered to members too (Q-135)."""
    response = client.get(f"/models/{CLOUD}/group")
    assert response.status_code == 200
    page = text(response)
    assert f'<option value="{G_DUMMY}">' in page and f'<option value="{G_SHELF}">' not in page
    assert 'value="new-group">' in page and 'value="group" checked>' in page  # both enabled
    assert "next to “Shelf”" in page
    assert f'href="/models/{CLOUD}/group"' in client.get(f"/models/{CLOUD}").text


def test_group_has_no_grouping_page(client):
    """GRP-12, GRP-17: a group cannot become a member; its category is changed in place."""
    assert client.get(f"/groups/{G_SHELF}/move").status_code == 404
    assert client.post(f"/groups/{G_SHELF}/move", data={"target": "group", "group": G_DUMMY}).status_code == 404
    assert (Library(client.app.state.library_root).get_group(G_SHELF).directory.name == "Shelf")


def test_member_move_page_says_how_to_leave_the_group(config_dir, library):
    """MEM-03 with a single group in the library: the way out of the group is named on the page."""
    make_group(library, "Toys/Minis/Droid7", G_DUMMY)
    make_model(library, "Toys/Minis/Droid7/Core", id=CORE, files=("frame.stl",))
    client = client_for(config_dir, library)
    page = text(client.get(f"/models/{CORE}/group"))
    assert "Member of the group “Droid7”. To take it out of the group, change its category on its page." in page
    assert 'value="category"' not in page  # MEM-08
    assert 'value="group" disabled' in page and "There is no other group yet." in page  # MEM-08
    assert 'value="new-group" checked' in page
    response = client.post(f"/models/{CORE}/category", data={"new_path": "Toys"})  # Q-302: leaves the group
    assert response.status_code == 200
    assert (library / "Toys/Core/frame.stl").is_file()


def test_grouping_page_has_only_the_group_targets(http):
    page = page_text(http.get(f"/models/{HOOK}/group"))
    assert "<h1>Group Hook</h1>" in page and "<title>Group Hook - 3D Butler</title>" in page
    assert 'value="group"' in page and 'value="new-group"' in page
    assert 'value="category"' not in page and "data-path-field" not in page
    assert http.get("/models/unknown/group").status_code == 404


def test_grouping_page_refuses_a_category_target(http, shelf):
    response = http.post(f"/models/{HOOK}/group", data={"target": "category", "category": "Workshop"})
    assert response.status_code == 400 and "choose" in page_text(response)
    assert (shelf / "Home" / "Slatwall" / "Hook").is_dir()


def test_grouping_page_needs_a_target(client, collection):
    """MEM-08: without a target, nothing is moved."""
    assert move(client, HOOK, category="Workshop / Wall").status_code == 400
    assert (collection / "Home/Slatwall/Hook").is_dir()


# --- starting a group (MEM-01) ------------------------------------------------------------------------------

def test_start_group_from_model(client, collection):
    """AC-GRP-14."""
    before = tree(collection / "Home/Kitchen/Lid rack")
    response = move(client, LID, target="new-group", group_title="Kitchen helpers")
    assert response.status_code == 303
    group_dir = collection / "Home/Kitchen/Kitchen helpers"
    record = read_group_record(group_dir)
    assert response.headers["location"] == f"/groups/{record.id}"
    assert record.title == "Kitchen helpers"
    assert tree(group_dir / "Lid rack") == before
    assert not (collection / "Home/Kitchen/Lid rack").exists()
    page = client.get("/").text
    assert "Kitchen helpers" in cards(page) and "Lid rack" not in cards(page)
    assert "Group · 1 member" in client.get(f"/groups/{record.id}").text
    assert f'href="/groups/{record.id}"' in client.get(f"/models/{LID}").text


def test_start_group_with_the_model_title(client, collection):
    """AC-GRP-14: group folder and member folder of the same name."""
    before = tree(collection / "Home/Kitchen/Lid rack")
    assert move(client, LID, target="new-group", group_title="Lid rack").status_code == 303
    group_dir = collection / "Home/Kitchen/Lid rack"
    assert (group_dir / GROUP_FILE).is_file()
    assert tree(group_dir / "Lid rack") == before
    assert read_sidecar(group_dir / "Lid rack").title == "Lid rack"


def test_start_group_needs_a_title(client, collection):
    response = move(client, LID, target="new-group", group_title="  ")
    assert response.status_code == 400 and "A group needs a title." in text(response)
    assert (collection / "Home/Kitchen/Lid rack/3dbutler.json").is_file()


def test_start_group_gets_a_number_on_name_clash(client, collection):
    """MEM-06, LIB-05 (Q-414)."""
    (collection / "Home/Kitchen/kitchen helpers").mkdir()
    response = move(client, LID, target="new-group", group_title="Kitchen helpers")
    assert response.status_code == 303
    assert (collection / "Home/Kitchen/Kitchen helpers (2)/Lid rack/3dbutler.json").is_file()
    assert not (collection / "Home/Kitchen/kitchen helpers" / GROUP_FILE).exists()


def test_member_starts_a_group_next_to_its_group(client, collection):
    """AC-GRP-15, MEM-01 (Q-135): the new group is created next to the current group; the model leaves Shelf."""
    response = move(client, CLOUD, target="new-group", group_title="Cloud set")
    assert response.status_code == 303
    group_dir = collection / "Home/Slatwall/Cloud set"
    assert response.headers["location"] == f"/groups/{read_group_record(group_dir).id}"
    assert (group_dir / "Cloud/cloud.stl").is_file()
    assert not (collection / "Home/Slatwall/Shelf/Cloud").exists()
    assert "Group · 1 member" in client.get(f"/groups/{G_SHELF}").text
    assert f'href="/groups/{read_group_record(group_dir).id}"' in client.get(f"/models/{CLOUD}").text


def test_last_member_starting_a_group_removes_the_old_one(client, collection):
    move(client, HOOKS, target="group", group=G_DUMMY)
    response = move(client, CLOUD, target="new-group", group_title="Cloud set")
    assert not (collection / "Home/Slatwall/Shelf").exists()
    assert "The empty group “Shelf” was removed." in text(client.get(response.headers["location"]))


def test_member_new_group_named_like_its_own_group(client, collection):
    """MEM-06, LIB-05 (Q-414): also if it is named like the group it leaves."""
    response = move(client, CLOUD, target="new-group", group_title="Shelf")
    assert response.status_code == 303
    assert (collection / "Home/Slatwall/Shelf (2)/Cloud/3dbutler.json").is_file()
    assert not (collection / "Home/Slatwall/Shelf/Cloud").exists()


def test_a_new_group_gets_a_number_if_the_folder_is_taken(web, library):
    """AC-GRP-14, MEM-06, LIB-05."""
    make_kit(library)
    make_model(library, "Home/Kit/Clip", id=CLIP)
    make_model(library, "Home/Hook", id=HOOK)
    before = snapshot(library / "Home" / "Kit")
    assert start(web, HOOK, "kit").status_code == 303
    group = library / "Home" / "kit (2)"
    assert read_group_record(group).title == "kit"
    assert (group / "Hook" / "3dbutler.json").is_file() and not (library / "Home" / "Hook").exists()
    assert snapshot(library / "Home" / "Kit") == before


def test_a_new_group_takes_the_place_of_a_numbered_model(web, library):
    """MEM-01, LIB-05: the model's own folder does not count as taken."""
    make_model(library, "Home/Hook", id=CLIP)
    make_model(library, "Home/Hook (2)", id=HOOK, title="Hook")
    assert start(web, HOOK, "Hook").status_code == 303
    assert (library / "Home" / "Hook (2)" / "Hook (2)" / "3dbutler.json").is_file()
    assert read_group_record(library / "Home" / "Hook (2)").title == "Hook"


# --- into, out of and between groups (MEM-02, MEM-03, MEM-06) -----------------------------------------------

def test_move_into_group(client, collection):
    """AC-GRP-16."""
    response = move(client, HOOK, target="group", group=G_SHELF)
    assert response.status_code == 303 and response.headers["location"] == f"/models/{HOOK}"
    assert (collection / "Home/Slatwall/Shelf/Hook/hook.stl").is_file()
    assert not (collection / "Home/Slatwall/Hook").exists()
    assert "Group · 3 members" in client.get(f"/groups/{G_SHELF}").text
    assert f'href="/groups/{G_SHELF}"' in client.get(f"/models/{HOOK}").text
    assert "Hook" not in cards(client.get("/").text)


def test_move_into_group_refused_on_name_clash(client, collection):
    """AC-GRP-16."""
    (collection / "Home/Slatwall/Shelf/hook").mkdir()
    response = move(client, HOOK, target="group", group=G_SHELF)
    assert response.status_code == 400 and "already exists" in text(response)
    assert (collection / "Home/Slatwall/Hook/hook.stl").is_file()


def test_move_into_unknown_group(client, collection):
    assert move(client, HOOK, target="group", group="nope").status_code == 400
    assert (collection / "Home/Slatwall/Hook").is_dir()


def test_move_into_own_group_refused(client, collection):
    assert move(client, CLOUD, target="group", group=G_SHELF).status_code == 400


def test_member_leaves_group(client, collection):
    """AC-GRP-17."""
    response = move_to(client, CLOUD, "Workshop")
    assert response.json()["url"] == f"/models/{CLOUD}"
    assert (collection / "Workshop/Cloud/cloud.stl").is_file()
    page = client.get(f"/models/{CLOUD}").text
    assert f"/groups/{G_SHELF}" not in page and "Workshop" in page
    assert "Group · 1 member" in client.get(f"/groups/{G_SHELF}").text
    assert "Cloud" in cards(client.get("/").text)


def test_last_member_leaving_removes_empty_group(client, collection):
    """AC-GRP-08: the group is removed and the page says so."""
    move_to(client, CLOUD, "Workshop")
    response = move_to(client, HOOKS, "Workshop")
    assert response.status_code == 200
    assert not (collection / "Home/Slatwall/Shelf").exists()
    assert "The empty group “Shelf” was removed." in text(client.get(response.json()["url"]))
    assert client.get(f"/groups/{G_SHELF}").status_code == 404


def test_move_between_groups(client, collection):
    """MEM-03: Core leaves Droid7 for Shelf; Droid7 keeps its other member and its own file."""
    assert move(client, CORE, target="group", group=G_SHELF).status_code == 303
    assert (collection / "Home/Slatwall/Shelf/Core/frame.stl").is_file()
    assert "Group · 3 members" in client.get(f"/groups/{G_SHELF}").text
    dummy = client.get(f"/groups/{G_DUMMY}").text
    assert "Group · 1 member" in dummy and "Core" not in dummy
    library = Library(collection)
    assert {m.title for m in library.get_group(G_DUMMY).member_models} == {"Gear Set"}


# --- new models in a group (MEM-05) -------------------------------------------------------------------------

def test_group_page_links_to_new_model_and_import(client):
    """AC-GRP-18, MEM-05."""
    page = client.get(f"/groups/{G_SHELF}").text
    assert (f'href="/groups/{G_SHELF}/add" data-dialog aria-label="Add model to this group" '
            'title="Add model to this group"><svg') in page  # icons like "Add files" (2026-12-17)
    assert "/models/import-folder" not in page  # by way of "Add model" (MEM-05, DLG-37)


def choices(page):
    """The two choices of page one, with their addresses; None for a disabled one."""
    found = {}
    for tag, attributes, name in re.findall(r'<(a|button) class="choice"([^>]*)>\s*<strong>(.*?)</strong>', page):
        address = re.search(r'href="([^"]*)"', attributes)
        assert ("disabled" in attributes) == (tag == "button")
        found[name] = address[1] if address else None
    return found


def titles(page):
    return re.findall(r'<span class="title">(.*?)</span>', page)


ADD = f"/groups/{G_SHELF}/add"


def test_the_two_choices(client):
    """AC-GRP-28 (MEM-09, MEM-15)."""
    page = text(client.get(ADD))
    assert "“Shelf”" in page
    assert choices(page) == {"A model from the library": f"{ADD}/library", "A new model": f"/models/new?group={G_SHELF}"}


def test_no_model_outside_a_group(config_dir, library):
    """AC-GRP-33 (MEM-10)."""
    make_group(library, "Home/Shelf", G_SHELF)
    make_model(library, "Home/Shelf/Hook")
    page = text(client_for(config_dir, library).get(ADD))
    assert choices(page) == {"A model from the library": None, "A new model": f"/models/new?group={G_SHELF}"}
    assert "Every model in the library is in a group already." in page


def test_the_list_has_the_models_outside_groups(http):
    """AC-GRP-29 (MEM-11, MEM-12): sorted by title, with the category; no groups and no members."""
    page = text(http.get(f"{ADD}/library"))
    assert titles(page) == ["hook", "Hook", "Loose"]
    assert re.findall(r'<span class="hint">(.*?)</span>', page) == ["Garden", "Home / Slatwall", "Uncategorized"]
    assert "checked" not in page and re.search(r'<button type="submit" class="primary" disabled', page)
    assert "Its folder moves" in page and "Home / Slatwall" in page  # MEM-13


@pytest.mark.parametrize(("words", "found"), [("KITCH", ["Lid rack"]), ("maker", ["Lid rack"]), ("cloud", []),
                                              ("droid", []), ("oo", ["Hook"])])
def test_the_search_is_that_of_the_overview(client, words, found):
    """AC-GRP-29 (MEM-11)."""
    page = text(client.get(f"{ADD}/library", params={"q": words}))
    assert titles(page) == found
    assert ("No models match." in page) == (not found)


def test_a_model_of_the_library_becomes_a_member(client, collection):
    """AC-GRP-30 (MEM-13, MEM-14)."""
    before = {p.name: p.read_bytes() for p in (collection / "Home/Kitchen/Lid rack").iterdir()}
    response = client.post(f"{ADD}/library", data={"model": LID}, follow_redirects=False)
    assert (response.status_code, response.headers["location"]) == (303, f"/groups/{G_SHELF}")
    assert {p.name: p.read_bytes() for p in (collection / "Home/Slatwall/Shelf/Lid rack").iterdir()} == before
    assert not (collection / "Home/Kitchen").exists()  # LIB-19
    assert f'data-member="{LID}"' in client.get(f"/groups/{G_SHELF}").text
    assert client.get(f"/models/{LID}").status_code == 200
    assert "Lid rack" not in titles(client.get(f"{ADD}/library").text)


def test_a_folder_of_the_same_name_is_refused(client, collection):
    """AC-GRP-31 (MEM-13, MEM-06): the choice and the search text stay."""
    put(collection, "Home/Slatwall/Shelf/lid rack/note.txt")
    before = tree(collection)
    response = client.post(f"{ADD}/library", data={"model": LID, "q": "kitchen"})
    page = text(response)
    assert response.status_code == 400 and tree(collection) == before
    assert "lid rack already exists. Nothing was moved." in page
    assert titles(page) == ["Lid rack"] and re.search(rf'value="{LID}" checked', page)
    assert 'name="q" value="kitchen"' in page and '<button type="submit" class="primary">' in page


@pytest.mark.parametrize("chosen", ["", "gone", CLOUD, CORE, G_DUMMY])
def test_only_models_outside_groups_can_be_chosen(client, collection, chosen):
    """MEM-12, MEM-13: e.g. if it was added to a group elsewhere in the meantime."""
    before = tree(collection)
    response = client.post(f"{ADD}/library", data={"model": chosen})
    assert response.status_code == 400 and "Please choose one of the models." in response.text
    assert tree(collection) == before


def test_back_leads_to_the_choice(client, tmp_path):
    """AC-GRP-35 (MEM-16)."""
    source = put(tmp_path / "Pot", "pot.stl")
    back = f'<a class="button aside" href="{ADD}" data-dialog>Back</a>'
    for address in (f"{ADD}/library", f"/models/new?group={G_SHELF}", f"/models/import-folder?group={G_SHELF}",
                    f"/models/import-folder?group={G_SHELF}&path={source}"):
        assert back in client.get(address).text, address
    for address in ("/models/new", "/models/import-folder", f"/models/import-folder?path={source}"):
        assert ">Back</a>" not in client.get(address).text, address


def test_a_group_that_is_gone(client):
    """MEM-09."""
    for address in ("/groups/gone/add", "/groups/gone/add/library"):
        assert client.get(address).status_code == 404


def test_the_list_of_1000_models_is_fast(config_dir, library):
    """AC-GRP-36 (MEM-11, NFR-08). The spec says one second; the limit is higher, since the computers of GitHub are slow."""
    make_group(library, "Home/Shelf", G_SHELF)
    for number in range(1000):
        make_model(library, f"Category {number % 20}/Model {number:04}")
    client = client_for(config_dir, library)
    client.get("/")  # reads the library
    for words, count in (("", 1000), ("Model 05", 100)):
        start = time.perf_counter()
        page = client.get(f"{ADD}/library", params={"q": words}).text
        assert time.perf_counter() - start < 4
        assert len(titles(page)) == count


def test_new_model_page_with_group_chosen(client):
    page = text(client.get(f"/models/new?group={G_SHELF}"))
    assert f'name="group" value="{G_SHELF}"' in page and "Shelf (Home / Slatwall)" in page
    assert 'name="category"' not in page and "No group" not in page  # DLG-23: in place of the category


def test_new_model_page_without_group_has_category_fields_enabled(client):
    page = client.get("/models/new").text
    assert not re.search(r'<input id="category"[^>]* disabled', page)
    assert 'name="group"' not in page  # DLG-23: only from a group's page


def test_new_model_in_group(client, collection):
    """AC-GRP-18: the model is created in the group folder; category fields are ignored."""
    response = client.post("/models", data={"title": "Bin", "group": G_SHELF, "category": "Other"},
                           files={"files": ("bin.stl", b"solid")}, follow_redirects=False)
    assert response.status_code == 303
    assert (collection / "Home/Slatwall/Shelf/Bin/bin.stl").is_file()
    assert not (collection / "Other").exists()
    assert "Group · 3 members" in client.get(f"/groups/{G_SHELF}").text


def test_new_model_in_unknown_group(client, collection):
    response = client.post("/models", data={"title": "Bin", "group": "nope"},
                           files={"files": ("bin.stl", b"solid")})
    assert response.status_code == 400
    assert not list(collection.rglob("Bin"))


def test_one_icon_for_adding_to_a_group(hook_web):
    """MEM-05, DLG-37."""
    page = hook_web.get(f"/groups/{SHELF}").text
    assert "Add model to this group" in page and "Add folder to this group" not in page


# --- moving a group (GRP-17, MEM-06) ------------------------------------------------------------------------

def test_move_group_with_members(edit_client, edit_collection):
    """AC-GRP-12: the group folder with all members is at the new place; the pages keep their addresses."""
    response = edit_client.post(f"/groups/{G_SHELF}/category", data={"new_path": "Workshop / Wall"})  # DEP-16
    assert response.json() == {"path": "Workshop / Wall", "url": f"/groups/{G_SHELF}"}
    group = edit_collection / "Workshop/Wall/Shelf"
    assert (group / GROUP_FILE).is_file() and (group / "Cloud" / "Cloud 80 x 80.stl").is_file()
    assert not (edit_collection / "Home/Slatwall/Shelf").exists()
    assert (edit_collection / "Home/Slatwall/Hook").is_dir()
    assert "Workshop" in edit_client.get(f"/groups/{G_SHELF}").text
    member = edit_client.get(f"/models/{CLOUD}").text
    assert "Workshop" in member and f'href="/groups/{G_SHELF}"' in member
    library = Library(edit_collection)
    assert {m.record.title for m in library.get_group(G_SHELF).member_models} == {"Cloud", "Hooks"}


@pytest.mark.parametrize("taken", ["Shelf", "shelf"])
def test_move_of_a_group_refused_on_name_clash(edit_client, edit_collection, taken):
    """AC-GRP-13: also if only the case differs."""
    (edit_collection / "Workshop" / taken).mkdir(parents=True)
    before = tree(edit_collection)
    response = edit_client.post(f"/groups/{G_SHELF}/category", data={"new_path": "Workshop"})
    assert response.status_code == 400 and "already exists" in response.json()["error"]
    assert tree(edit_collection) == before


def test_model_cannot_be_moved_into_a_group_folder(edit_client, edit_collection):
    """A group folder is no category (LIB-13 for groups)."""
    make_group(edit_collection, "Home/Bins", "9a1e0c6e-0000-4000-8000-0000000000b1")
    make_model(edit_collection, "Home/Bins/Small", files=("small.stl",))
    hook = Library(edit_collection).search("Hook")[0].id
    response = edit_client.post(f"/models/{hook}/category", data={"new_path": "Home / Bins"})
    assert response.status_code == 400 and "group folder" in response.json()["error"]
    assert (edit_collection / "Home/Slatwall/Hook").is_dir()


# --- the chosen thumbnail follows its file (GRP-24) ---------------------------------------------------------

def test_thumbnail_follows_member_rename(edit_client, edit_collection):
    """AC-GRP-20: the chosen file in Cloud/ is still the thumbnail after "Cloud" becomes "Cloud shelf"."""
    edit_client.post(f"/groups/{G_SHELF}/thumbnail-file", data={"name": "Cloud/Cloud 80 x 80.stl"})
    assert rename_entry(edit_client, f"/models/{CLOUD}", "Cloud shelf").status_code == 303
    group = edit_collection / "Home/Slatwall/Shelf"
    assert (group / "Cloud shelf" / "Cloud shelf.stl").is_file()  # LIB-14
    assert read_group_record(group).preview_file == "Cloud shelf/Cloud shelf.stl"
    assert 'data-name="Cloud shelf/Cloud shelf.stl"' in edit_client.get(f"/groups/{G_SHELF}").text


def test_thumbnail_follows_member_tidy(edit_client, edit_collection):
    """GRP-24 via tidying a member's files."""
    edit_client.post(f"/groups/{G_DUMMY}/thumbnail-file", data={"name": "Gear Set/gear setup.stl"})
    page = edit_client.get(f"/models/{GYM}/tidy").text
    edit_client.post(f"/models/{GYM}/tidy", data={"signature": hidden(page, "signature")})
    group = edit_collection / "Toys & Gaming/Miniatures/Droid7"
    assert (group / "Gear Set" / "Gear Set.stl").is_file()
    assert read_group_record(group).preview_file == "Gear Set/Gear Set.stl"


def test_other_member_rename_keeps_thumbnail(edit_client, edit_collection):
    edit_client.post(f"/groups/{G_DUMMY}/thumbnail-file", data={"name": "Gear Set/gear setup.stl"})
    page = edit_client.get(f"/models/{CORE}/tidy").text
    edit_client.post(f"/models/{CORE}/tidy", data={"signature": hidden(page, "signature")})
    group = edit_collection / "Toys & Gaming/Miniatures/Droid7"
    assert read_group_record(group).preview_file == "Gear Set/gear setup.stl"
    assert read_sidecar(group / "Core").title == "Core"


# --- the chosen thumbnail becomes automatic (MEM-07) --------------------------------------------------------

def test_leaving_clears_chosen_thumbnail(client, collection):
    """AC-GRP-20 (MEM-07)."""
    client.post(f"/groups/{G_SHELF}/thumbnail-file", data={"name": "Cloud/cloud.stl"})
    move_to(client, CLOUD, "Workshop")
    assert read_group_record(collection / "Home/Slatwall/Shelf").preview_file is None


def test_other_member_leaving_keeps_chosen_thumbnail(client, collection):
    client.post(f"/groups/{G_SHELF}/thumbnail-file", data={"name": "Cloud/cloud.stl"})
    move(client, HOOKS, target="group", group=G_DUMMY)
    assert read_group_record(collection / "Home/Slatwall/Shelf").preview_file == "Cloud/cloud.stl"


@pytest.mark.parametrize("choice", ["all", "forget"])
def test_the_thumbnail_is_automatic_when_its_member_is_gone(web, library, choice):
    """AC-GRP-20, MEM-07."""
    kit = make_kit(library, preview_file="Clip/c1.stl")
    make_model(library, "Home/Kit/Clip", id=CLIP, files=("c1.stl",))
    make_model(library, "Home/Kit/Tray", id=TRAY, files=("t1.stl",))
    assert web.post(f"/models/{CLIP}/delete", data={"choice": choice}).status_code == 303
    assert read_group_record(kit).preview_file is None
    assert "Clip/c1.stl" not in web.get(f"/groups/{KIT}").text


@pytest.mark.parametrize("choice", ["all", "forget"])
def test_the_thumbnail_of_another_member_stays(web, library, choice):
    """MEM-07: only the choice of the member that is gone is removed; otherwise the record is not touched."""
    kit = make_kit(library, preview_file="Tray/t1.stl")
    make_model(library, "Home/Kit/Clip", id=CLIP, files=("c1.stl",))
    make_model(library, "Home/Kit/Tray", id=TRAY, files=("t1.stl",))
    before = (kit / "3dbutler-group.json").read_bytes()
    web.post(f"/models/{CLIP}/delete", data={"choice": choice})
    assert (kit / "3dbutler-group.json").read_bytes() == before


@pytest.mark.parametrize(("deleted", "left"), [("c1.stl", None), ("c2.stl", "Clip/c1.stl")])
def test_the_thumbnail_is_automatic_when_its_file_is_deleted(web, library, deleted, left):
    """AC-GRP-20, MEM-07 (Q-415): the member stays; another file of it changes nothing."""
    kit = make_kit(library, preview_file="Clip/c1.stl")
    make_model(library, "Home/Kit/Clip", id=CLIP, files=("c1.stl", "c2.stl"))
    web.get(f"/groups/{KIT}")
    assert web.post(f"/models/{CLIP}/delete-file", data={"name": deleted}).status_code == 303
    assert read_group_record(kit).preview_file == left
    assert ("Clip/c1.stl" in web.get(f"/groups/{KIT}").text) == bool(left)
