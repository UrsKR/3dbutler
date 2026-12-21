"""Step 5d: editing groups (SPEC-014 GRP-16, GRP-17, GRP-18, GRP-24, GRP-26 deletion part; AC-13 to AC-17), and
choosing the group thumbnail (GRP-14, DET-09 for groups)."""

import html
import json
import re

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler.groups import read_group_record
from threedbutler.library import Library
from threedbutler.renaming import plan_rename
from threedbutler.settings import Settings, save_settings
from threedbutler.sidecar import read_sidecar
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
GROUP_FILE = "3dbutler-group.json"
G_DUMMY = "9a1e0c6e-0000-4000-8000-00000000d013"
G_SHELF = "9a1e0c6e-0000-4000-8000-0000000005e1"
CORE = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
GYM = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e72"
CLOUD = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e73"


def make_group(root, rel, id, **fields):
    directory = root / rel
    directory.mkdir(parents=True, exist_ok=True)
    data = {"schema_version": 1, "id": id, "title": directory.name, "created_at": "2026-01-01T00:00:00+00:00",
            "updated_at": "2026-01-01T00:00:00+00:00", **fields}
    (directory / GROUP_FILE).write_text(json.dumps(data), encoding="utf-8")
    return directory


@pytest.fixture
def collection(library):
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
def client(config_dir, collection):
    save_settings(config_dir, Settings(collection))
    return TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url=BASE)


def hidden(page, name):
    marker = f'name="{name}" value="'
    start = page.index(marker) + len(marker)
    return page[start:page.index('"', start)]


def edit_group(client, group_id, **changes):
    """Save the group's edit page with changes; confirms a rename preview. Returns the last response."""
    page = client.get(f"/groups/{group_id}/edit").text
    data = {"title": re.search(r'id="title" name="title" value="([^"]*)"', page).group(1),
            "description": re.search(r'<textarea id="description"[^>]*>([^<]*)</textarea>', page).group(1),
            "fingerprint": hidden(page, "fingerprint"), **changes}
    response = client.post(f"/groups/{group_id}/edit", data=data, follow_redirects=False)
    if response.status_code == 200 and 'name="rename_signature"' in response.text:
        data["rename_signature"] = hidden(response.text, "rename_signature")
        response = client.post(f"/groups/{group_id}/edit", data=data, follow_redirects=False)
    return response


def cards(page):
    return re.findall(r'<span class="title">([^<]*)</span>', page)


# --- the edit page (GRP-16) ----------------------------------------------------------------------

def test_group_page_links_to_edit_and_move(client):
    page = client.get(f"/groups/{G_DUMMY}").text
    assert f'href="/groups/{G_DUMMY}/edit"' in page
    assert f'href="/groups/{G_DUMMY}/move"' in page


def test_edit_page_shows_title_description_and_own_files(client):
    """GRP-16: own files with part names, even with a single 3MF (no single-part setting for groups)."""
    page = client.get(f"/groups/{G_DUMMY}/edit").text
    assert 'value="Droid7"' in page and "Print the 3MF." in page
    assert 'aria-label="Part name for droid7_v2.3mf"' in page
    assert "frame.stl" not in page  # member files are edited on the members' pages
    assert "Renaming the group names files by part name only when all have one." in page
    assert 'data-noun="group"' in page
    assert 'id="creator_name"' not in page and 'id="new_keywords"' not in page


def test_edit_description(client, collection):
    response = edit_group(client, G_DUMMY, description="Print the 3MF first.")
    assert response.status_code == 303 and response.headers["location"] == f"/groups/{G_DUMMY}"
    record = read_group_record(collection / "Toys & Gaming/Miniatures/Droid7")
    assert record.description == "Print the 3MF first."
    assert "Print the 3MF first." in client.get(f"/groups/{G_DUMMY}").text


def test_edit_part_names_of_own_files(client, collection):
    """GRP-09, GRP-16: part names of the group's own files are stored in the group record."""
    response = edit_group(client, G_DUMMY, part_file="droid7_v2.3mf", part_name="body")
    assert response.status_code == 303
    record = read_group_record(collection / "Toys & Gaming/Miniatures/Droid7")
    assert record.file_info == {"droid7_v2.3mf": {"part_name": "body"}}


def test_empty_title_is_refused(client):
    response = edit_group(client, G_DUMMY, title="  ")
    assert response.status_code == 400 and "A group needs a title." in response.text


def test_concurrent_change_is_refused(client, collection):
    """MOD-09 for groups."""
    page = client.get(f"/groups/{G_DUMMY}/edit").text
    stamp = hidden(page, "fingerprint")
    edit_group(client, G_DUMMY, description="elsewhere")
    response = client.post(f"/groups/{G_DUMMY}/edit", data={"title": "Droid7", "description": "mine",
                                                            "fingerprint": stamp})
    assert response.status_code == 409 and "changed elsewhere" in response.text
    assert read_group_record(collection / "Toys & Gaming/Miniatures/Droid7").description == "elsewhere"


def test_title_change_renames_group_folder_and_own_files_only(client, collection):
    """AC-13, GRP-16: the group folder and its own files follow the title; members keep their names."""
    page = client.post(f"/groups/{G_DUMMY}/edit", data={
        "title": "Lucky Droid", "description": "Print the 3MF.",
        "fingerprint": hidden(client.get(f"/groups/{G_DUMMY}/edit").text, "fingerprint")}).text
    assert "Folder Droid7" in page and "Folder Lucky Droid" in page and "Lucky Droid.3mf" in page
    assert "frame.stl" not in page
    response = edit_group(client, G_DUMMY, title="Lucky Droid")
    assert response.status_code == 303
    group = collection / "Toys & Gaming/Miniatures/Lucky Droid"
    assert not (collection / "Toys & Gaming/Miniatures/Droid7").exists()
    assert (group / "Lucky Droid.3mf").is_file()
    assert (group / "Core" / "frame.stl").is_file() and (group / "Gear Set" / "gear setup.stl").is_file()
    assert read_group_record(group).title == "Lucky Droid"
    assert read_group_record(group).file_info == {"Lucky Droid.3mf": {"part_name": "droid7_v2"}}  # PRT-10
    assert "Lucky Droid" in client.get(f"/groups/{G_DUMMY}").text
    member = client.get(f"/models/{CORE}")
    assert member.status_code == 200 and "Lucky Droid" in member.text
    assert cards(client.get("/").text) == ["Hook", "Lucky Droid", "Shelf"]


def test_title_change_of_group_without_own_files(client, collection):
    """AC-13: "Shelf" -> "Slatwall Shelf"; no member folder or file is renamed."""
    assert edit_group(client, G_SHELF, title="Slatwall Shelf").status_code == 303
    group = collection / "Home/Slatwall/Slatwall Shelf"
    assert (group / "Cloud" / "Cloud 80 x 80.stl").is_file() and (group / "Hooks" / "hooks.stl").is_file()
    assert not (collection / "Home/Slatwall/Shelf").exists()


def test_rename_plan_of_a_group_is_never_single_part(collection):
    """GRP-16: a group's own single STL gets a part name like in a multi-part model (PRT-10)."""
    from threedbutler.groups import read_group_record as read

    directory = collection / "Toys & Gaming/Miniatures/Droid7"
    plan = plan_rename(directory, read(directory), "Lucky")
    assert [(f.old, f.new, f.part_after) for f in plan.files] == [("droid7_v2.3mf", "Lucky.3mf", "droid7_v2")]


def test_title_change_conflict_with_member_folder(client, collection):
    """D-4: an own file would get the name of an existing entry in the group folder."""
    (collection / "Toys & Gaming/Miniatures/Droid7/Core.3mf").mkdir()  # a folder in the way, not a member
    response = edit_group(client, G_DUMMY, title="Core")
    assert response.status_code == 400 and "cannot be renamed" in response.text


def test_tidy_own_files(client, collection):
    """GRP-16, TDY-01: offered once every own CAD and printable file has a part name (a group is never
    single-part); tidied with the group's title."""
    assert f'href="/groups/{G_DUMMY}/tidy"' not in client.get(f"/groups/{G_DUMMY}/edit").text
    edit_group(client, G_DUMMY, part_file="droid7_v2.3mf", part_name="body")
    assert f'href="/groups/{G_DUMMY}/tidy"' in client.get(f"/groups/{G_DUMMY}/edit").text
    page = client.get(f"/groups/{G_DUMMY}/tidy").text
    assert "Droid7 - body.3mf" in page and "frame.stl" not in page
    response = client.post(f"/groups/{G_DUMMY}/tidy", data={"signature": hidden(page, "signature")},
                           follow_redirects=False)
    assert response.status_code == 303
    group = collection / "Toys & Gaming/Miniatures/Droid7"
    assert (group / "Droid7 - body.3mf").is_file() and (group / "Core" / "frame.stl").is_file()


def test_delete_own_file(client, collection):
    response = client.post(f"/groups/{G_DUMMY}/delete-file", data={"name": "droid7_v2.3mf"},
                           follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == f"/groups/{G_DUMMY}/edit"
    assert not (collection / "Toys & Gaming/Miniatures/Droid7/droid7_v2.3mf").exists()
    assert "droid7_v2.3mf" not in client.get(f"/groups/{G_DUMMY}").text


def test_member_files_cannot_be_deleted_from_the_group(client, collection):
    response = client.post(f"/groups/{G_DUMMY}/delete-file", data={"name": "Core/frame.stl"})
    assert response.status_code == 400
    assert (collection / "Toys & Gaming/Miniatures/Droid7/Core/frame.stl").is_file()


def test_add_own_files(client, collection):
    response = client.post(f"/groups/{G_SHELF}/files", files={"files": ("Assembly.pdf", b"pdf")},
                           follow_redirects=False)
    assert response.status_code == 303
    assert (collection / "Home/Slatwall/Shelf/Assembly.pdf").is_file()
    assert "Assembly.pdf" in client.get(f"/groups/{G_SHELF}").text


# --- choosing the thumbnail (GRP-14) ---------------------------------------------------------------

def test_choose_member_file_as_thumbnail(client, collection):
    page = client.get(f"/groups/{G_DUMMY}?preview=Core/frame.stl").text
    assert 'aria-label="Use Core/frame.stl as thumbnail"' in page
    response = client.post(f"/groups/{G_DUMMY}/thumbnail-file", data={"name": "Core/frame.stl"},
                           follow_redirects=False)
    assert response.status_code == 303
    assert read_group_record(collection / "Toys & Gaming/Miniatures/Droid7").preview_file == "Core/frame.stl"
    page = client.get(f"/groups/{G_DUMMY}").text
    assert 'data-name="Core/frame.stl"' in page  # the 3D view starts with it (GRP-14)
    assert "Choose the thumbnail automatically" in page
    client.post(f"/groups/{G_DUMMY}/thumbnail-file", data={"name": ""})
    assert read_group_record(collection / "Toys & Gaming/Miniatures/Droid7").preview_file is None


def test_thumbnail_must_be_a_previewable_file_of_the_group(client):
    for name in ("elsewhere.stl", "../Hook/hook.stl", "Core/missing.stl"):
        assert client.post(f"/groups/{G_DUMMY}/thumbnail-file", data={"name": name}).status_code == 400


# --- moving (GRP-17) ---------------------------------------------------------------------------------

def test_move_group_with_members(client, collection):
    """AC-13: the group folder with all members is at the new place; the pages keep their addresses."""
    page = client.get(f"/groups/{G_SHELF}/move").text
    assert "Move Shelf" in page and "2 members" in page
    response = client.post(f"/groups/{G_SHELF}/move", data={"category": "Workshop", "subcategory": "Wall"},
                           follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == f"/groups/{G_SHELF}"
    group = collection / "Workshop/Wall/Shelf"
    assert (group / GROUP_FILE).is_file() and (group / "Cloud" / "Cloud 80 x 80.stl").is_file()
    assert not (collection / "Home/Slatwall/Shelf").exists()
    assert (collection / "Home/Slatwall/Hook").is_dir()
    assert "Workshop" in client.get(f"/groups/{G_SHELF}").text
    member = client.get(f"/models/{CLOUD}").text
    assert "Workshop" in member and f'href="/groups/{G_SHELF}"' in member
    library = Library(collection)
    assert {m.record.title for m in library.get_group(G_SHELF).member_models} == {"Cloud", "Hooks"}


def test_move_refused_on_name_clash(client, collection):
    (collection / "Workshop/Shelf").mkdir(parents=True)
    response = client.post(f"/groups/{G_SHELF}/move", data={"category": "Workshop", "subcategory": ""})
    assert response.status_code == 400 and "already exists" in response.text
    assert (collection / "Home/Slatwall/Shelf" / GROUP_FILE).is_file()


def test_model_cannot_be_moved_into_a_group_folder(client, collection):
    """A group folder is no category (LIB-13 for groups)."""
    make_group(collection, "Home/Bins", "9a1e0c6e-0000-4000-8000-0000000000b1")
    make_model(collection, "Home/Bins/Small", files=("small.stl",))
    hook = Library(collection).search("Hook")[0].id
    response = client.post(f"/models/{hook}/move", data={"category": "Home", "subcategory": "Bins"})
    assert response.status_code == 400 and "group folder" in response.text
    assert (collection / "Home/Slatwall/Hook").is_dir()


# --- deleting (GRP-18, GRP-26) ------------------------------------------------------------------------

def test_delete_group_confirmation_names_members_and_files(client):
    page = client.get(f"/groups/{G_DUMMY}/delete").text
    assert "Delete Droid7" in page
    assert "2 members" in page and "3 files" in page
    assert f'href="/groups/{G_DUMMY}/delete"' in client.get(f"/groups/{G_DUMMY}/edit").text


def test_delete_group(client, collection):
    """AC-14: the group folder with all members is gone."""
    response = client.post(f"/groups/{G_DUMMY}/delete", data={"confirm": "yes"}, follow_redirects=False)
    assert response.status_code == 303 and "deleted=Droid7" in response.headers["location"]
    assert not (collection / "Toys & Gaming").exists()  # empty category folders go too (LIB-19)
    assert cards(client.get("/").text) == ["Hook", "Shelf"]
    assert client.get(f"/groups/{G_DUMMY}").status_code == 404
    assert client.get(f"/models/{CORE}").status_code == 404


def test_delete_group_needs_confirmation(client, collection):
    assert client.post(f"/groups/{G_DUMMY}/delete", data={}).status_code == 400
    assert (collection / "Toys & Gaming/Miniatures/Droid7" / GROUP_FILE).is_file()


def test_deleting_last_member_removes_empty_group(client, collection):
    """AC-16: Shelf with one member and no own files; deleting that member removes Shelf/."""
    hooks = next(m.id for m in Library(collection).get_group(G_SHELF).member_models if m.title == "Hooks")
    client.post(f"/models/{hooks}/delete", data={"choice": "all"})
    assert (collection / "Home/Slatwall/Shelf").is_dir()
    response = client.post(f"/models/{CLOUD}/delete", data={"choice": "all"}, follow_redirects=False)
    assert response.status_code == 303
    assert not (collection / "Home/Slatwall/Shelf").exists()
    assert (collection / "Home/Slatwall/Hook").is_dir()
    page = html.unescape(client.get(response.headers["location"]).text)
    assert "“Cloud” was deleted with its files." in page
    assert "The empty group “Shelf” was removed." in page
    assert cards(page) == ["Droid7", "Hook"]
    assert client.get(f"/groups/{G_SHELF}").status_code == 404


def test_deleting_all_members_keeps_group_with_own_files(client, collection):
    """AC-17: Droid7 keeps its 3MF and is reported as "Group without members"."""
    for member in (CORE, GYM):
        client.post(f"/models/{member}/delete", data={"choice": "all"})
    group = collection / "Toys & Gaming/Miniatures/Droid7"
    assert (group / "droid7_v2.3mf").is_file() and (group / GROUP_FILE).is_file()
    page = client.get("/").text
    assert "Group without members" in page and "Droid7" in cards(page)


def test_deleting_last_own_file_of_memberless_group_removes_it(client, collection):
    """GRP-26 (Q-128): nothing left after a deletion in the app."""
    for member in (CORE, GYM):
        client.post(f"/models/{member}/delete", data={"choice": "all"})
    response = client.post(f"/groups/{G_DUMMY}/delete-file", data={"name": "droid7_v2.3mf"},
                           follow_redirects=False)
    assert response.status_code == 303
    assert not (collection / "Toys & Gaming").exists()
    page = html.unescape(client.get(response.headers["location"]).text)
    assert "The empty group “Droid7” was removed." in page


# --- the chosen thumbnail follows renames (GRP-24) ----------------------------------------------------

def test_thumbnail_follows_member_rename(client, collection):
    """AC-15: the chosen file in Cloud/ is still the thumbnail after "Cloud" becomes "Cloud shelf"."""
    client.post(f"/groups/{G_SHELF}/thumbnail-file", data={"name": "Cloud/Cloud 80 x 80.stl"})
    page = client.get(f"/models/{CLOUD}/edit").text
    data = {"description": "", "source_urls": "", "creator_name": "", "license": "", "title": "Cloud shelf",
            "fingerprint": hidden(page, "fingerprint")}
    preview = client.post(f"/models/{CLOUD}/edit", data=data).text
    data["rename_signature"] = hidden(preview, "rename_signature")
    assert client.post(f"/models/{CLOUD}/edit", data=data, follow_redirects=False).status_code == 303
    group = collection / "Home/Slatwall/Shelf"
    assert (group / "Cloud shelf" / "Cloud shelf.stl").is_file()  # rule 1 of LIB-14
    assert read_group_record(group).preview_file == "Cloud shelf/Cloud shelf.stl"
    assert 'data-name="Cloud shelf/Cloud shelf.stl"' in client.get(f"/groups/{G_SHELF}").text


def test_thumbnail_follows_member_tidy(client, collection):
    """GRP-24 via tidying a member's files."""
    client.post(f"/groups/{G_DUMMY}/thumbnail-file", data={"name": "Gear Set/gear setup.stl"})
    page = client.get(f"/models/{GYM}/tidy").text
    client.post(f"/models/{GYM}/tidy", data={"signature": hidden(page, "signature")})
    group = collection / "Toys & Gaming/Miniatures/Droid7"
    assert (group / "Gear Set" / "Gear Set.stl").is_file()
    assert read_group_record(group).preview_file == "Gear Set/Gear Set.stl"


def test_other_member_rename_keeps_thumbnail(client, collection):
    client.post(f"/groups/{G_DUMMY}/thumbnail-file", data={"name": "Gear Set/gear setup.stl"})
    page = client.get(f"/models/{CORE}/tidy").text
    client.post(f"/models/{CORE}/tidy", data={"signature": hidden(page, "signature")})
    group = collection / "Toys & Gaming/Miniatures/Droid7"
    assert read_group_record(group).preview_file == "Gear Set/gear setup.stl"
    assert read_sidecar(group / "Core").title == "Core"



def test_rename_button_below_the_table(client):
    """SPEC-001 D-1 (user, 2026-12-21): groups get the button below the table too."""
    page = client.post(f"/groups/{G_DUMMY}/edit", data={
        "title": "Lucky Droid", "description": "Print the 3MF.",
        "fingerprint": hidden(client.get(f"/groups/{G_DUMMY}/edit").text, "fingerprint")}).text
    start = page.index('<section class="rename-preview"')
    section = page[start:page.index("</section>", start)]
    assert section.index("</table>") < section.index('<button type="submit" class="primary">Rename and save</button>')
    assert page.count(">Rename and save</button>") == 2
