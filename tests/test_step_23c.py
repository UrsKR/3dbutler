"""Step 23c: the review of "Add folder" (SPEC-061 DLG-30 to DLG-38)."""

import json
import re
from html import unescape

import pytest
from conftest import STL_BYTES, make_model
from fastapi.testclient import TestClient

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e44"
PAGE = "/models/import-folder"
DIALOG = {"X-Dialog": "1"}


@pytest.fixture
def web(config_dir, library):
    folder = library / "Home" / "Shelf"
    folder.mkdir(parents=True)
    data = {"schema_version": 1, "id": SHELF, "title": "Shelf", "created_at": "2026-01-01T00:00:00+00:00",
            "updated_at": "2026-01-01T00:00:00+00:00"}
    (folder / "3dbutler-group.json").write_text(json.dumps(data), encoding="utf-8")
    make_model(library, "Home/Shelf/Hook")
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir), base_url="http://127.0.0.1:8765", follow_redirects=False)


@pytest.fixture
def source(tmp_path):
    root = tmp_path / "Downloads"
    for rel in ("Kitchen/Lid rack/lid.stl", "Kitchen/Lid rack/notes.txt", "Kitchen/Pot/pot.stl",
                "Box/box.stl", "Box/Lid/lid.stl"):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_bytes(STL_BYTES)
    return root


def test_first_only_the_folder(web):
    """DLG-30, DLG-35."""
    page = web.get(PAGE).text
    assert 'name="path"' in page and ">Continue</button>" in page
    assert not re.search(r'name="(title|category|group)"', page)


def test_one_model(web, source):
    """DLG-31, DLG-33, DLG-38, AC-30."""
    page = web.get(PAGE, params={"path": str(source / "Kitchen" / "Lid rack")}).text
    assert 'name="title" value="Lid rack"' in page and 'name="category" value="Kitchen"' in page
    assert re.search(r"<details[^>]*>\s*<summary>2 files</summary>", page) and "<details open" not in page
    assert "Update preview" not in page and 'name="group"' not in page
    assert re.search(r'<button type="submit" class="primary">Add folder</button>', page)


def test_from_a_group(web, source, library):
    """AC-34."""
    page = web.get(PAGE, params={"path": str(source / "Kitchen" / "Pot"), "group": SHELF}).text
    assert "Shelf (Home)" in page and f'<input type="hidden" name="group" value="{SHELF}">' in page
    assert 'name="category"' not in page and "<select" not in page
    assert f'href="/groups/{SHELF}" data-cancel' in page
    response = web.post(PAGE, headers=DIALOG, data={
        "path": str(source / "Kitchen" / "Pot"), "previewed": str(source / "Kitchen" / "Pot"), "title": "Pot",
        "group": SHELF})
    assert response.status_code == 204 and re.fullmatch("/models/[0-9a-f-]+", response.headers["x-location"])
    assert (library / "Home/Shelf/Pot/pot.stl").is_file()


def test_a_group_that_is_gone(web, source):
    folder = str(source / "Kitchen" / "Pot")
    response = web.post(PAGE, data={"path": folder, "previewed": folder, "title": "Pot", "group": "gone"})
    assert response.status_code == 400 and "The chosen group no longer exists." in response.text
    assert 'name="category"' in response.text and 'name="group"' not in response.text


def test_a_list_leaves_the_dialog(web, source):
    """DLG-34, AC-33: only an answer to the dialog, and only if there is a list."""
    params = {"path": str(source)}
    response = web.get(PAGE, params=params, headers=DIALOG)
    assert response.status_code == 204
    page = web.get(response.headers["x-location"])
    assert page.status_code == 200 and "folders found" in page.text
    assert "folders found" in web.get(PAGE, params=params).text
    (source / "Empty").mkdir()
    refused = web.get(PAGE, params={"path": str(source / "Empty")}, headers=DIALOG)
    assert refused.status_code == 400 and "contains no model file" in refused.text
    refused = web.get(PAGE, params={"path": str(source), "group": SHELF}, headers=DIALOG)
    assert refused.status_code == 400 and f'name="group" value="{SHELF}"' in refused.text


def test_a_refused_path(web, tmp_path):
    """AC-35."""
    missing = str(tmp_path / "missing")
    response = web.get(PAGE, params={"path": missing}, headers=DIALOG)
    assert response.status_code == 400 and 'role="alert"' in response.text
    assert f'value="{missing}"' in unescape(response.text)


def target(web, **params):
    return web.get(f"{PAGE}/target", params=params).json()


def test_the_target_while_typing(web, library):
    """DLG-33, AC-31: the same as the import will use."""
    assert target(web, title="Lid holder", category="Home / Kitchen") == {
        "target": str(library / "Home/Kitchen/Lid holder"), "error": ""}
    assert target(web, title="Hook", category="home/shelf")["error"]  # a group is no category
    assert target(web, title="Box", category="Home", answer="several")["target"] == str(library / "Home/Box")
    assert target(web, title="Hook", group=SHELF)["target"] != str(library / "Home/Shelf/Hook")  # the name is taken
    assert target(web, title="Pot", group=SHELF)["target"] == str(library / "Home/Shelf/Pot")
    assert target(web, title=" ", category="Home") == {"target": "", "error": "Please enter a title."}
    assert target(web, title="Pot", group="gone")["error"]
    assert not (library / "Home/Kitchen").exists()


def test_opened_as_a_dialog(web):
    """DLG-27, DLG-30, DLG-37."""
    assert '<a href="/models/import-folder" data-dialog>Add folder</a>' in web.get("/").text
    assert f'href="/models/import-folder?group={SHELF}" data-dialog' in web.get(f"/groups/{SHELF}").text
    assert '<a href="/models/import-folder" data-dialog>Add folder</a>' in web.get("/models/new").text


@pytest.mark.parametrize("wrong", [{"title": " "}, {"category": "Home //Lids"}, {"category": "Home / Shelf"}])
def test_a_refusal_keeps_everything(web, source, library, wrong):
    """DLG-36: also the question and its answer, for an unclear folder."""
    values = {"title": "Crate", "category": "Home", **wrong}
    folder = str(source / "Box")
    response = web.post(PAGE, headers=DIALOG, data={"path": folder, "previewed": folder, "answer": "group", **values})
    page = unescape(response.text)
    assert response.status_code == 400 and 'role="alert"' in page
    assert 'name="answer" value="group" checked' in page
    assert f'name="category" value="{values["category"]}"' in page
    assert f'name="title" value="{values["title"]}"' in page.replace('value=""', 'value=" "')
    assert not (library / "Home/Crate").exists()
