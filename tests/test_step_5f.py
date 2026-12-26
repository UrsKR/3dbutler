"""Step 5f: managing group membership (SPEC-035 MEM-01 to MEM-07, AC-1 to AC-7; Q-132 to Q-134)."""

import html
import json
import re

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler.groups import read_group_record
from threedbutler.library import Library
from threedbutler.settings import Settings, save_settings
from threedbutler.sidecar import read_sidecar
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
GROUP_FILE = "3dbutler-group.json"
G_DUMMY = "9a1e0c6e-0000-4000-8000-00000000d013"
G_SHELF = "9a1e0c6e-0000-4000-8000-0000000005e1"
CORE = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
CLOUD = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e73"
HOOKS = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e74"
HOOK = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e75"
LID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e76"


def make_group(root, rel, id, **fields):
    directory = root / rel
    directory.mkdir(parents=True, exist_ok=True)
    data = {"schema_version": 1, "id": id, "title": directory.name, "created_at": "2026-01-01T00:00:00+00:00",
            "updated_at": "2026-01-01T00:00:00+00:00", **fields}
    (directory / GROUP_FILE).write_text(json.dumps(data), encoding="utf-8")
    return directory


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
    save_settings(config_dir, Settings(collection))
    return TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url=BASE)


def cards(page):
    return re.findall(r'<span class="title">([^<]*)</span>', page)


def text(response):
    return html.unescape(response.text)


def contents(directory):
    return {str(p.relative_to(directory)): p.read_bytes() for p in sorted(directory.rglob("*")) if p.is_file()}


def move(client, model_id, **data):
    """The group targets (SPEC-048 DEP-17: the grouping page)."""
    return client.post(f"/models/{model_id}/group", data=data, follow_redirects=False)


def move_to(client, model_id, path):
    """A category (SPEC-048 DEP-16: in place on the details page); the answer names the page to show."""
    return client.post(f"/models/{model_id}/category", data={"new_path": path})


# --- the move page (Q-133) -----------------------------------------------------------------------------

def test_move_page_offers_groups_and_new_group(client):
    page = text(client.get(f"/models/{HOOK}/group"))
    assert 'value="new-group">' in page and 'name="group_title"' in page
    assert f'<option value="{G_SHELF}">Shelf (Home / Slatwall)</option>' in page
    assert f'<option value="{G_DUMMY}">Droid7 (Toys & Gaming / Miniatures)</option>' in page
    assert 'value="Hook"' in page  # the new group's title is proposed from the model's (MEM-01)
    assert "Move into a category" not in page and "Move into existing group" in page  # SPEC-048 DEP-17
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
    """MEM-06; SPEC-048 DEP-18: a group cannot become a member, and only changes its category in place."""
    assert client.get(f"/groups/{G_SHELF}/move").status_code == 404
    assert client.post(f"/groups/{G_SHELF}/move", data={"target": "group", "group": G_DUMMY}).status_code == 404
    assert (Library(client.app.state.library_root).get_group(G_SHELF).directory.name == "Shelf")


# --- starting a group from a model (MEM-01) ------------------------------------------------------------

def test_start_group_from_model(client, collection):
    """AC-1."""
    before = contents(collection / "Home/Kitchen/Lid rack")
    response = move(client, LID, target="new-group", group_title="Kitchen helpers")
    assert response.status_code == 303
    group_dir = collection / "Home/Kitchen/Kitchen helpers"
    record = read_group_record(group_dir)
    assert response.headers["location"] == f"/groups/{record.id}"
    assert record.title == "Kitchen helpers"
    assert contents(group_dir / "Lid rack") == before
    assert not (collection / "Home/Kitchen/Lid rack").exists()
    page = client.get("/").text
    assert "Kitchen helpers" in cards(page) and "Lid rack" not in cards(page)
    assert "Group · 1 member" in client.get(f"/groups/{record.id}").text
    assert f'href="/groups/{record.id}"' in client.get(f"/models/{LID}").text


def test_start_group_with_the_model_title(client, collection):
    """AC-2: group folder and member folder of the same name."""
    before = contents(collection / "Home/Kitchen/Lid rack")
    assert move(client, LID, target="new-group", group_title="Lid rack").status_code == 303
    group_dir = collection / "Home/Kitchen/Lid rack"
    assert (group_dir / GROUP_FILE).is_file()
    assert contents(group_dir / "Lid rack") == before
    assert read_sidecar(group_dir / "Lid rack").title == "Lid rack"


def test_start_group_needs_a_title(client, collection):
    response = move(client, LID, target="new-group", group_title="  ")
    assert response.status_code == 400 and "A group needs a title." in text(response)
    assert (collection / "Home/Kitchen/Lid rack/3dbutler.json").is_file()


def test_start_group_refused_on_name_clash(client, collection):
    (collection / "Home/Kitchen/kitchen helpers").mkdir()
    response = move(client, LID, target="new-group", group_title="Kitchen helpers")
    assert response.status_code == 400 and "already exists" in text(response)
    assert (collection / "Home/Kitchen/Lid rack/3dbutler.json").is_file()
    assert not (collection / "Home/Kitchen/kitchen helpers" / GROUP_FILE).exists()


def test_member_starts_a_group_next_to_its_group(client, collection):
    """MEM-01 (Q-135): the new group is created next to the current group; the model leaves Shelf."""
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


def test_member_new_group_name_clash_with_own_group(client, collection):
    response = move(client, CLOUD, target="new-group", group_title="Shelf")
    assert response.status_code == 400 and "already exists" in text(response)
    assert (collection / "Home/Slatwall/Shelf/Cloud/3dbutler.json").is_file()


# --- moving into, out of and between groups (MEM-02, MEM-03, MEM-06) ----------------------------------

def test_move_into_group(client, collection):
    """AC-3."""
    response = move(client, HOOK, target="group", group=G_SHELF)
    assert response.status_code == 303 and response.headers["location"] == f"/models/{HOOK}"
    assert (collection / "Home/Slatwall/Shelf/Hook/hook.stl").is_file()
    assert not (collection / "Home/Slatwall/Hook").exists()
    assert "Group · 3 members" in client.get(f"/groups/{G_SHELF}").text
    assert f'href="/groups/{G_SHELF}"' in client.get(f"/models/{HOOK}").text
    assert "Hook" not in cards(client.get("/").text)


def test_move_into_group_refused_on_name_clash(client, collection):
    """AC-6."""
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
    """AC-4, first part."""
    response = move_to(client, CLOUD, "Workshop")
    assert response.json()["url"] == f"/models/{CLOUD}"
    assert (collection / "Workshop/Cloud/cloud.stl").is_file()
    page = client.get(f"/models/{CLOUD}").text
    assert f"/groups/{G_SHELF}" not in page and "Workshop" in page
    assert "Group · 1 member" in client.get(f"/groups/{G_SHELF}").text
    assert "Cloud" in cards(client.get("/").text)


def test_last_member_leaving_removes_empty_group(client, collection):
    """AC-4, second part: the group is removed and the page says so."""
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


def test_leaving_clears_chosen_thumbnail(client, collection):
    """AC-7 (MEM-07)."""
    client.post(f"/groups/{G_SHELF}/thumbnail-file", data={"name": "Cloud/cloud.stl"})
    move_to(client, CLOUD, "Workshop")
    assert read_group_record(collection / "Home/Slatwall/Shelf").preview_file is None


def test_other_member_leaving_keeps_chosen_thumbnail(client, collection):
    client.post(f"/groups/{G_SHELF}/thumbnail-file", data={"name": "Cloud/cloud.stl"})
    move(client, HOOKS, target="group", group=G_DUMMY)
    assert read_group_record(collection / "Home/Slatwall/Shelf").preview_file == "Cloud/cloud.stl"


def test_grouping_page_needs_a_target(client, collection):
    """SPEC-048 DEP-17: the grouping page no longer moves to a category."""
    assert move(client, HOOK, category="Workshop", subcategory="Wall").status_code == 400
    assert (collection / "Home/Slatwall/Hook").is_dir()


# --- creating and importing into a group (MEM-04, MEM-05) ---------------------------------------------

def test_group_page_links_to_new_model_and_import(client):
    """AC-5, MEM-05."""
    page = client.get(f"/groups/{G_SHELF}").text
    assert (f'href="/models/new?group={G_SHELF}" data-dialog aria-label="Add model to this group" '
            'title="Add model to this group"><svg') in page  # icons like "Add files" (2026-12-17)
    assert (f'href="/models/import-folder?group={G_SHELF}" data-dialog aria-label="Add folder to this group" '
            'title="Add folder to this group"><svg') in page


def test_new_model_page_with_group_chosen(client):
    page = text(client.get(f"/models/new?group={G_SHELF}"))
    assert f'name="group" value="{G_SHELF}"' in page and "Shelf (Home / Slatwall)" in page
    assert 'name="category"' not in page and "No group" not in page  # SPEC-061 DLG-23: in place of the category


def test_new_model_page_without_group_has_category_fields_enabled(client):
    page = client.get("/models/new").text
    assert not re.search(r'<input id="category"[^>]* disabled', page)
    assert 'name="group"' not in page  # SPEC-061 DLG-23: only from a group's page


def test_new_model_in_group(client, collection):
    """AC-5: the model is created in the group folder; category fields are ignored."""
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


@pytest.fixture
def source(tmp_path):
    folder = tmp_path / "downloads" / "Bins" / "Wall bin"
    folder.mkdir(parents=True)
    (folder / "bin.stl").write_bytes(b"solid")
    return folder


def test_import_folder_into_group(client, collection, source):
    """MEM-04: the preview shows the target in the group; the import creates the member."""
    page = text(client.get("/models/import-folder", params={"path": str(source), "group": G_SHELF}))
    assert "The folder will be called" not in page  # SPEC-061 DLG-33: only if the name differs
    assert f'name="group" value="{G_SHELF}"' in page and "<select" not in page  # SPEC-061 DLG-35: fixed
    assert 'name="category"' not in page
    response = client.post("/models/import-folder", data={
        "path": str(source), "previewed": str(source), "title": "Wall bin", "category": "", "subcategory": "",
        "group": G_SHELF}, follow_redirects=False)
    assert response.status_code == 303
    assert (collection / "Home/Slatwall/Shelf/Wall bin/bin.stl").is_file()
    assert "Group · 3 members" in client.get(f"/groups/{G_SHELF}").text


def test_proposed_categories_return_when_the_group_is_cleared(client, source):
    """MEM-04: with a group, the disabled category fields are not sent; without it, the proposal is back."""
    page = text(client.get("/models/import-folder", params={
        "path": str(source), "previewed": str(source), "title": "Wall bin", "group": ""}))
    assert 'id="category" name="category" value="Bins"' in page  # from the folder's path (ADD-42, SPEC-048 DEP-12)


def test_import_page_carries_the_group_before_a_folder_is_chosen(client):
    page = client.get(f"/models/import-folder?group={G_SHELF}").text
    assert f'name="group" value="{G_SHELF}"' in page


def test_unclear_folder_only_as_one_model_into_a_group(client, tmp_path):
    """MEM-04, Q-115; since SPEC-050 CLN-18 the user is asked, and "One model" is the only answer."""
    folder = tmp_path / "downloads" / "Set"
    (folder / "Part").mkdir(parents=True)
    (folder / "set.stl").write_bytes(b"solid")
    (folder / "Part" / "part.stl").write_bytes(b"solid")
    response = client.get("/models/import-folder", params={"path": str(folder), "group": G_SHELF})
    assert response.status_code == 200 and re.findall(r'name="answer" value="(\w+)"', response.text) == ["one"]


def test_list_folder_cannot_be_imported_into_a_group(client, tmp_path):
    folder = tmp_path / "downloads"
    (folder / "A").mkdir(parents=True)
    (folder / "A" / "a.stl").write_bytes(b"solid")
    response = client.get("/models/import-folder", params={"path": str(folder), "group": G_SHELF})
    assert response.status_code == 400 and "cannot be imported into a group" in text(response)


def test_member_move_page_says_how_to_leave_the_group(config_dir, library):
    """MEM-03 with a single group in the library: the way out of the group is named on the page."""
    make_group(library, "Toys/Minis/Droid7", G_DUMMY)
    make_model(library, "Toys/Minis/Droid7/Core", id=CORE, files=("frame.stl",))
    save_settings(config_dir, Settings(library))
    client = TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url=BASE)
    page = text(client.get(f"/models/{CORE}/group"))
    assert "Member of the group “Droid7”. To take it out of the group, change its category on its page." in page
    assert 'value="category"' not in page  # SPEC-048 DEP-17
    assert 'value="group" disabled' in page and "There is no other group yet." in page  # MEM-08
    assert 'value="new-group" checked' in page
    response = client.post(f"/models/{CORE}/category", data={"new_path": "Toys"})  # Q-302: leaves the group
    assert response.status_code == 200
    assert (library / "Toys/Core/frame.stl").is_file()
