"""Step 1b on HTTP level: OVR-07, OVR-08, OVR-14, SET-07, SET-09 to SET-14."""

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import VIEW_COOKIE, create_app

BASE = "http://127.0.0.1:8765"


@pytest.fixture
def client(config_dir, library):
    save_settings(config_dir, Settings(library, 8765))
    make_model(library, "Home/Study/A", files=("a.FCStd", "a.stl"), keywords=["desk"])
    make_model(library, "Home/B", files=("b.3mf",))
    make_model(library, "C", files=("c.FCStd",))
    return TestClient(create_app(config_dir), base_url=BASE)


def cards(page):
    return page.text.count('class="model-card"')


def rows(page):
    return page.text.count('class="model-row"')


# --- OVR-07 grid / list ------------------------------------------------------------------

def test_grid_is_default(client):
    page = client.get("/")
    assert cards(page) == 3 and rows(page) == 0


def test_list_view_keeps_filters_and_is_remembered(client):
    """OVR-07 AC-5."""
    page = client.get("/", params={"q": "a", "view": "list"})
    assert rows(page) == 1 and cards(page) == 0
    assert page.cookies.get(VIEW_COOKIE) == "list" or client.cookies.get(VIEW_COOKIE) == "list"
    again = client.get("/")  # cookie sent by the client
    assert rows(again) == 3


def test_list_row_content(client):
    """OVR-07: title, location, keywords, file types, date modified."""
    page = client.get("/", params={"q": "a", "view": "list"})
    row = page.text[page.text.index('class="model-row"'):]
    row = row[:row.index("</tr>")]
    for expected in ("A", "Home / Study", "desk", "FCStd", "STL", "2026-01-01"):
        assert expected in row


def test_list_thumbnail_opens_the_model(client):
    """OVR-07 (2026-12-23): the small thumbnail is a link to the model, kept out of the tab order."""
    page = client.get("/", params={"q": "a", "view": "list"})
    row = page.text[page.text.index('class="model-row"'):]
    cell = row[:row.index("</td>")]
    title_link = row[row.index('<a class="title" href="'):].split('"')[3]
    assert f'<a class="thumb-link" href="{title_link}" tabindex="-1" aria-hidden="true">' in cell
    assert 'class="thumbnail small' in cell


def test_view_toggle_links_keep_query(client):
    page = client.get("/", params={"q": "a"})
    assert "view=list" in page.text and "q=a" in page.text


def test_invalid_view_falls_back_to_grid(client):
    assert cards(client.get("/", params={"view": "bogus"})) == 3


# --- OVR-08 file type filter -------------------------------------------------------------

def test_file_type_filter(client):
    """OVR-08 AC-6."""
    assert cards(client.get("/", params={"ft": "fcstd"})) == 2
    assert cards(client.get("/", params=[("ft", "stl"), ("ft", "3mf")])) == 2


def test_file_type_filter_offered_with_counts(client):
    page = client.get("/")
    assert "ft=fcstd" in page.text and "FCStd" in page.text


# --- OVR-14 without category / subcategory -----------------------------------------------

def test_without_category(client):
    """OVR-14 AC-8."""
    page = client.get("/")
    assert 'href="/?direct=1"' in page.text  # SPEC-048 DEP-03
    filtered = client.get("/", params={"direct": "1"})
    assert cards(filtered) == 1 and "C" in filtered.text


def test_without_subcategory(client):
    """OVR-14 AC-8."""
    page = client.get("/")
    assert "cat=Home&amp;direct=1" in page.text  # SPEC-048 DEP-03
    filtered = client.get("/", params={"cat": "Home", "direct": "1"})
    assert cards(filtered) == 1


# --- SET-09 to SET-14 path picker --------------------------------------------------------

def test_settings_page_has_choose_buttons(client):
    page = client.get("/settings")
    assert page.text.count('data-pick="directory"') == 1
    assert 'data-pick="application"' not in page.text  # Q-090: no slicer field
    assert '/static/picker.js' in page.text


def test_setup_page_has_choose_button(config_dir):
    page = TestClient(create_app(config_dir), base_url=BASE).get("/setup")
    assert 'data-pick="directory"' in page.text


def test_picker_api_lists_directories(client, tmp_path):
    """SET-14."""
    base = tmp_path / "pick"
    (base / "Visible").mkdir(parents=True)
    (base / ".hidden").mkdir()
    (base / "file.txt").write_text("x")
    data = client.get("/api/picker", params={"kind": "directory", "path": str(base)}).json()
    assert data["path"] == str(base)
    assert [e["name"] for e in data["entries"]] == ["Visible"]
    hidden = client.get("/api/picker", params={"kind": "directory", "path": str(base), "hidden": "1"}).json()
    assert [e["name"] for e in hidden["entries"]] == [".hidden", "Visible"]


def test_picker_api_rejects_unknown_kind(client):
    assert client.get("/api/picker", params={"kind": "files"}).status_code == 400
    assert client.get("/api/picker", params={"kind": "application"}).status_code == 400  # Q-090


def test_picker_api_is_local_only(config_dir):
    """ADR-0002: listing is protected like everything else."""
    foreign = TestClient(create_app(config_dir), base_url="http://evil.example")
    assert foreign.get("/api/picker", params={"kind": "directory"}).status_code == 400


def test_validate_api(client, tmp_path):
    """SET-07: immediate validation of typed or picked paths."""
    ok = client.get("/api/validate", params={"field": "library_root", "path": str(tmp_path)}).json()
    assert ok == {"error": None, "notice": None}
    (tmp_path / "file.txt").write_text("x")
    bad = client.get("/api/validate", params={"field": "library_root", "path": str(tmp_path / "file.txt")}).json()
    assert "not a directory" in bad["error"]
    assert client.get("/api/validate", params={"field": "slicer_path", "path": ""}).status_code == 400  # Q-090


def test_picker_script_is_served(client):
    assert client.get("/static/picker.js").status_code == 200
