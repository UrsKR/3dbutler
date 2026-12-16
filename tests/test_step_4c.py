"""Step 4c: one "Import folder" action (SPEC-004 ADD-40, ADD-46 c, ADD-48; AC-21, AC-22) and the "Import"
menu in the overview's top bar (SPEC-005 OVR-17)."""

import pytest
from conftest import STL_BYTES
from fastapi.testclient import TestClient

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"


@pytest.fixture
def client(config_dir, library):
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url=BASE)


def folder(base, rel, *files):
    directory = base / rel
    directory.mkdir(parents=True, exist_ok=True)
    for name in files:
        (directory / name).write_bytes(STL_BYTES)
    return directory


def test_folder_with_model_files_gives_single_preview(client, tmp_path):
    """AC-21: one model, editable title."""
    clip = folder(tmp_path / "src", "Clip", "clip.stl")
    folder(clip, "Variant", "v.stl")  # its sub-folders are not imported (ADD-43)
    page = client.get("/models/import-folder", params={"path": str(clip)}).text
    assert 'id="title"' in page and 'value="Clip"' in page
    assert 'name="selected"' not in page


def test_folder_with_model_folders_below_gives_list(client, tmp_path):
    """AC-21: the list of ADD-21."""
    downloads = tmp_path / "Downloads"
    folder(downloads, "a", "a.stl")
    folder(downloads, "b", "b.stl")
    page = client.get("/models/import-folder", params={"path": str(downloads)}).text
    assert 'name="selected" value="a" checked' in page and 'name="selected" value="b" checked' in page
    assert 'id="title"' not in page
    assert 'action="/models/bulk-import"' in page  # the list is imported as in step 4b


def test_folder_without_any_model_file_is_refused(client, tmp_path):
    """AC-22 (ADD-46 c)."""
    empty = tmp_path / "Docs"
    (empty / "sub").mkdir(parents=True)
    (empty / "readme.txt").write_text("x")
    page = client.get("/models/import-folder", params={"path": str(empty)})
    assert page.status_code == 400
    assert "no model file" in page.text


def test_list_refusals_shown_on_the_import_page(client, library):
    """ADD-25 / ADD-46 b on the one page."""
    page = client.get("/models/import-folder", params={"path": str(library.parent)})
    assert page.status_code == 400 and "contains the library" in page.text


def test_old_bulk_address_forwards(client, tmp_path):
    """ADD-48: no separate bulk import page any more."""
    response = client.get("/models/bulk-import", params={"path": str(tmp_path)}, follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"].startswith("/models/import-folder?path=")


def test_update_list_keeps_the_list(client, tmp_path):
    """Q-119 B on the merged page: the category for all."""
    downloads = tmp_path / "Downloads"
    folder(downloads, "Home/a", "a.stl")
    page = client.get("/models/import-folder", params={"path": str(downloads), "category": "Imports"}).text
    assert 'name="selected" value="Home/a"' in page and "<td>Imports</td>" in page


def test_import_menu_on_the_overview(client):
    """OVR-17: one "Import" button with two entries."""
    page = client.get("/").text
    assert '<summary class="button primary">Import</summary>' in page
    menu = page[page.index('<summary class="button primary">Import</summary>'):]
    menu = menu[:menu.index("</details>")]
    assert 'href="/models/new"' in menu and ">New model<" in menu
    assert 'href="/models/import-folder"' in menu and ">Import folder<" in menu
    assert "Bulk import" not in page
