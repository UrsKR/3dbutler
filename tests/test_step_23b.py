"""Step 23b: the review of "Add model" (SPEC-061 DLG-20 to DLG-25)."""

import json
import re

import pytest
from conftest import STL_BYTES, make_model
from fastapi.testclient import TestClient

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e42"
GROUP_FILE = "3dbutler-group.json"
DIALOG = {"X-Dialog": "1"}
STL = {"files": ("clip.stl", STL_BYTES)}


def make_group(root, rel, id):
    directory = root / rel
    directory.mkdir(parents=True)
    data = {"schema_version": 1, "id": id, "title": directory.name,
            "created_at": "2026-01-01T00:00:00+00:00", "updated_at": "2026-01-01T00:00:00+00:00"}
    (directory / GROUP_FILE).write_text(json.dumps(data), encoding="utf-8")


@pytest.fixture
def web(config_dir, library):
    make_group(library, "Home/Shelf", id=SHELF)
    make_model(library, "Home/Shelf/Hook")
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir), base_url="http://127.0.0.1:8765", follow_redirects=False)


def more(page: str) -> str:
    return re.search(r"<details[^>]*>\s*<summary>More details</summary>.*?</details>", page, re.DOTALL).group()


def test_order_and_more_details(web):
    """DLG-21, DLG-22, AC-22."""
    page = web.get("/models/new").text
    assert page.index('name="files"') < page.index('name="title"') < page.index('name="category"')
    details = more(page)
    assert all(f'name="{name}"' in details for name in ("keywords", "source_urls", "description"))
    assert " open" not in details.split(">")[0]
    assert 'name="group"' not in page


@pytest.mark.parametrize("name", ["keywords", "source_urls", "description"])
def test_more_details_open_when_something_is_in_it(web, name):
    """DLG-22: nothing that was entered is hidden after a refusal."""
    response = web.post("/models", data={"title": "Clip", name: "something"}, files={"files": ("a.txt", b"x")})
    assert response.status_code == 400
    assert " open" in more(response.text).split(">")[0]


def test_from_a_group(web, library):
    """DLG-23, AC-23."""
    page = web.get(f"/models/new?group={SHELF}").text
    assert f'<input type="hidden" name="group" value="{SHELF}">' in page and "Shelf (Home)" in page
    assert "<select" not in page  # fixed (user, 2026-12-25)
    assert 'name="category"' not in page
    assert f'href="/models/import-folder?group={SHELF}" data-dialog>Add folder</a>' in page
    assert f'href="/groups/{SHELF}" data-cancel' in page  # opened as a page
    response = web.post("/models", data={"title": "Bin", "group": SHELF}, files=STL, headers=DIALOG)
    assert response.status_code == 204 and response.headers["x-location"].startswith("/models/")
    assert (library / "Home/Shelf/Bin/clip.stl").is_file()


def test_the_group_stays_after_a_refusal(web):
    response = web.post("/models", data={"title": "Bin", "group": SHELF}, files={"files": ("a.txt", b"x")})
    assert response.status_code == 400
    assert f'name="group" value="{SHELF}"' in response.text and 'name="category"' not in response.text


def test_a_group_that_is_gone(web):
    """DLG-23: the category takes its place, so that the model can still be created."""
    assert 'name="category"' in web.get("/models/new?group=gone").text
    response = web.post("/models", data={"title": "Bin", "group": "gone"}, files=STL)
    assert response.status_code == 400
    assert "The chosen group no longer exists." in response.text
    assert 'name="category"' in response.text and 'name="group"' not in response.text


def test_opened_as_a_dialog(web):
    """DLG-20."""
    assert re.search(r'<a href="/models/new" data-dialog', web.get("/").text)
    assert re.search(rf'<a [^>]*href="/models/new\?group={SHELF}" data-dialog', web.get(f"/groups/{SHELF}").text)
