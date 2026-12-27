"""Step 5f: importing a folder into a group (DLG-23)."""

import html
import re

import pytest
from conftest import client_for, make_group, make_model

G_DUMMY = "9a1e0c6e-0000-4000-8000-00000000d013"
G_SHELF = "9a1e0c6e-0000-4000-8000-0000000005e1"
CORE = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
CLOUD = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e73"
HOOKS = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e74"
HOOK = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e75"
LID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e76"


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


# --- creating and importing into a group (DLG-23, MEM-05) ---------------------------------------------


@pytest.fixture
def source(tmp_path):
    folder = tmp_path / "downloads" / "Bins" / "Wall bin"
    folder.mkdir(parents=True)
    (folder / "bin.stl").write_bytes(b"solid")
    return folder


def test_import_folder_into_group(client, collection, source):
    """DLG-23: the preview shows the target in the group; the import creates the member."""
    page = text(client.get("/models/import-folder", params={"path": str(source), "group": G_SHELF}))
    assert "The folder will be called" not in page  # DLG-33: only if the name differs
    assert f'name="group" value="{G_SHELF}"' in page and "<select" not in page  # DLG-23: fixed
    assert 'name="category"' not in page
    response = client.post("/models/import-folder", data={
        "path": str(source), "previewed": str(source), "title": "Wall bin", "category": "",
        "group": G_SHELF}, follow_redirects=False)
    assert response.status_code == 303
    assert (collection / "Home/Slatwall/Shelf/Wall bin/bin.stl").is_file()
    assert "Group · 3 members" in client.get(f"/groups/{G_SHELF}").text


def test_proposed_categories_return_when_the_group_is_cleared(client, source):
    """DLG-23: with a group, the disabled category fields are not sent; without it, the proposal is back."""
    page = text(client.get("/models/import-folder", params={
        "path": str(source), "previewed": str(source), "title": "Wall bin", "group": ""}))
    assert 'id="category" name="category" value="Bins"' in page  # from the folder's path (DEP-12)


def test_import_page_carries_the_group_before_a_folder_is_chosen(client):
    page = client.get(f"/models/import-folder?group={G_SHELF}").text
    assert f'name="group" value="{G_SHELF}"' in page


def test_unclear_folder_only_as_one_model_into_a_group(client, tmp_path):
    """DLG-23, Q-115; since CLN-18 the user is asked, and "One model" is the only answer."""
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
