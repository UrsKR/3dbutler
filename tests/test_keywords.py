"""Steps 2d and 2e: keywords (SPEC-007 KEY-01 to KEY-07, KEY-04a; SPEC-017 CAT-11)."""

import json

import pytest
from conftest import make_model, snapshot
from fastapi.testclient import TestClient

from threedbutler.editing import fingerprint, update_model
from threedbutler.keywords import apply_spellings, keyword_list, rename_keyword
from threedbutler.library import Library
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
FIELDS = {"description": "", "source_urls": "", "original_title": "", "creator_name": "", "license": ""}


def keywords_of(directory):
    return json.loads((directory / "3dbutler.json").read_text(encoding="utf-8"))["keywords"]


# --- KEY-01 to KEY-04a: keywords of one model (2d) ---------------------------------------------

def test_apply_spellings_normalizes_and_uses_known_spelling():
    """KEY-02, KEY-03, KEY-04a AC-5."""
    assert apply_spellings(["DESK", " cable  clip ", "desk", ""], ["desk", "Gift"]) == ["desk", "cable clip"]
    assert apply_spellings(["gift"], ["Gift"]) == ["Gift"]


def test_update_model_saves_keywords(library):
    """KEY-01: any number of keywords."""
    model = make_model(library, "A", keywords=["old"])
    update_model(model, fingerprint(model), **FIELDS, keywords=[f"k{i}" for i in range(30)])
    assert len(keywords_of(model)) == 30


def test_update_model_without_keywords_keeps_them(library):
    model = make_model(library, "A", keywords=["old"])
    update_model(model, fingerprint(model), **FIELDS)
    assert keywords_of(model) == ["old"]


@pytest.fixture
def client(config_dir, library):
    save_settings(config_dir, Settings(library, None, 8765))
    make_model(library, "Home/Kitchen/Lid holder", id=ID, keywords=["gift"])
    make_model(library, "Home/Desk organizer", keywords=["desk", "gridfnity"])
    make_model(library, "Garden/Hook", keywords=["gridfnity", "gridfinity"])
    return TestClient(create_app(config_dir), base_url=BASE)


def edit_form(client, **changes):
    page = client.get(f"/models/{ID}/edit").text
    marker = 'name="fingerprint" value="'
    start = page.index(marker) + len(marker)
    return {**FIELDS, "fingerprint": page[start:page.index('"', start)], **changes}


def test_edit_page_shows_keyword_chips(client):
    """KEY-04, CAT-11 AC-4."""
    page = client.get(f"/models/{ID}/edit").text
    assert 'name="keywords" value="gift"' in page
    assert 'class="chip category"' in page and 'class="chip subcategory"' in page
    assert 'name="keywords" value="Home"' not in page  # categories are not keywords


def test_edit_page_offers_suggestions(client):
    """KEY-04 AC-2: all keywords in use are offered for autocomplete."""
    page = client.get(f"/models/{ID}/edit").text
    datalist = page[page.index('<datalist id="keyword-list">'):page.index("</datalist>")]
    for keyword in ("desk", "gift", "gridfinity", "gridfnity"):
        assert f'<option value="{keyword}">' in datalist


def test_save_keywords_from_chips_and_input(client, library):
    """KEY-04: chips plus text left in the input (comma-separated); KEY-04a spelling."""
    data = edit_form(client, new_keywords="DESK, lamp")
    response = client.post(f"/models/{ID}/edit", data={**data, "keywords": ["gift", "Gift"]}, follow_redirects=False)
    assert response.status_code == 303
    assert keywords_of(library / "Home" / "Kitchen" / "Lid holder") == ["gift", "desk", "lamp"]


def test_remove_all_keywords(client, library):
    client.post(f"/models/{ID}/edit", data=edit_form(client))
    assert keywords_of(library / "Home" / "Kitchen" / "Lid holder") == []


def test_details_page_shows_marked_keywords(client):
    """CAT-11 on the details page."""
    page = client.get(f"/models/{ID}").text
    assert 'class="chip category"' in page and 'class="chip subcategory"' in page
    assert 'class="chip keyword"' in page


# --- KEY-05, CAT-11: Keywords page (2e) --------------------------------------------------------

def test_keyword_list(library):
    """KEY-05, CAT-11 AC-7, CAT-10."""
    make_model(library, "Home/Kitchen/A", keywords=["gift"])
    make_model(library, "Home/B", keywords=["Gift", "desk"])
    make_model(library, "Garden/Kitchen/C")
    entries = [(e.name, e.kind, e.count) for e in keyword_list(Library(library))]
    assert entries == [("desk", "keyword", 1), ("Garden", "category", 1), ("Garden / Kitchen", "subcategory", 1),
                       ("gift", "keyword", 2), ("Home", "category", 2), ("Home / Kitchen", "subcategory", 1)]


def test_keywords_page(client):
    page = client.get("/keywords")
    assert page.status_code == 200
    assert "Home / Kitchen" in page.text and 'href="/?cat=Home&amp;sub=Kitchen"' in page.text
    assert 'href="/?kw=gift"' in page.text
    assert page.text.count('name="old"') == 4  # rename forms for desk, gift, gridfinity, gridfnity only


def test_overview_links_to_keywords_page(client):
    assert 'href="/keywords"' in client.get("/").text


def test_overview_keyword_filter_has_no_categories(client):
    """CAT-11 decision: the overview's keyword filter lists ordinary keywords only."""
    nav = client.get("/").text
    nav = nav[nav.index('class="keyword-filter"'):]
    nav = nav[:nav.index("</nav>")]
    assert "kw=Home" not in nav and "kw=gift" in nav


# --- KEY-06, KEY-07: rename and merge (2e) ------------------------------------------------------

def test_rename_keyword(library):
    """KEY-06 AC-3."""
    dirs = [make_model(library, f"M{i}", keywords=["gridfnity", "other"]) for i in range(5)]
    untouched = make_model(library, "X", keywords=["other"])
    before = snapshot(untouched)
    changed = rename_keyword(Library(library), "GRIDFNITY", "gridfinity")
    assert sorted(changed) == sorted(dirs)
    assert all(keywords_of(d) == ["gridfinity", "other"] for d in dirs)
    assert snapshot(untouched) == before


def test_rename_spelling_only(library):
    model = make_model(library, "A", keywords=["desk"])
    assert rename_keyword(Library(library), "desk", "Desk") == [model]
    assert keywords_of(model) == ["Desk"]


def test_merge_keywords(library):
    """KEY-07 AC-6."""
    a = make_model(library, "A", keywords=["gridfnity", "x", "gridfinity"])
    b = make_model(library, "B", keywords=["gridfnity"])
    assert len(rename_keyword(Library(library), "gridfnity", "gridfinity")) == 2
    assert keywords_of(a) == ["gridfinity", "x"]
    assert keywords_of(b) == ["gridfinity"]


def test_rename_updates_timestamp_and_keeps_fields(library):
    model = make_model(library, "A", keywords=["a"], custom_field="kept")
    rename_keyword(Library(library), "a", "b")
    data = json.loads((model / "3dbutler.json").read_text(encoding="utf-8"))
    assert data["custom_field"] == "kept" and data["updated_at"] != "2026-01-01T00:00:00+00:00"


def test_rename_to_empty_is_refused(library):
    make_model(library, "A", keywords=["a"])
    with pytest.raises(ValueError):
        rename_keyword(Library(library), "a", "  ")


def test_rename_via_page(client, library):
    """KEY-06, KEY-07 AC-6 through the web page; the result is reported."""
    response = client.post("/keywords/rename", data={"old": "gridfnity", "new": "gridfinity"})
    assert response.status_code == 200
    assert "2 models" in response.text
    assert keywords_of(library / "Garden" / "Hook") == ["gridfinity"]
    assert 'href="/?kw=gridfnity"' not in response.text
    assert 'id="model-count">2 models<' in client.get("/", params={"kw": "gridfinity"}).text


def test_rename_via_page_refuses_empty(client):
    response = client.post("/keywords/rename", data={"old": "gift", "new": " "})
    assert response.status_code == 400


def test_rename_refuses_foreign_origin(client, library):
    before = snapshot(library)
    response = client.post("/keywords/rename", data={"old": "gift", "new": "x"}, headers={"Origin": "https://evil.example"})
    assert response.status_code == 403
    assert snapshot(library) == before
