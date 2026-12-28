"""The overview: its entries as grid and list (specs/areas/overview.md)."""

import html
import re
import time

import pytest
from conftest import client_for, make_group, make_model

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import VIEW_COOKIE


@pytest.fixture
def configured(config_dir, library):
    save_settings(config_dir, Settings(library, 8765))
    make_model(library, "Home/Study/Cable Clip", keywords=["desk", "cable"])
    make_model(library, "Home/Kitchen/Lid rack")
    make_model(library, "Node Panel")
    return client_for(config_dir)


@pytest.fixture
def study_client(config_dir, library):
    save_settings(config_dir, Settings(library, 8765))
    make_model(library, "Home/Study/A", files=("a.FCStd", "a.stl"), keywords=["desk"])
    make_model(library, "Home/B", files=("b.3mf",))
    make_model(library, "C", files=("c.FCStd",))
    return client_for(config_dir)


def cards(page):
    return page.text.count('class="model-card"')


def rows(page):
    return page.text.count('class="model-row"')


# --- the entries (OVR-01, OVR-02, OVR-12) -------------------------------------------------------------------

def test_overview_lists_cards_with_placeholder(configured):
    """OVR-01, OVR-02, OVR-09, OVR-12 AC-OVR-01."""
    page = configured.get("/")
    assert page.text.count('class="model-card"') == 3
    assert 'id="model-count">3 models<' in page.text
    assert "placeholder.svg" in page.text
    assert "Home / Study" in page.text
    assert "desk" in page.text


def test_many_models_without_thumbnails(client, library):
    """AC-OVR-04: all cards are in the page as sent, with the neutral picture and what the thumbnail is made from."""
    for number in range(200):
        make_model(library, f"Model {number:03}")
    page = client.get("/")
    assert cards(page) == 200
    pictures = re.findall(r'<img[^>]*placeholder\.svg[^>]*>', page.text)
    assert len(pictures) == 200 and all("data-thumb-source" in picture for picture in pictures)


def test_card_links_to_details(configured):
    """OVR-02, DET-01."""
    page = configured.get("/", params={"q": "lid"})
    link = re.search(r'href="(/models/[0-9a-f-]{36})"', page.text).group(1)
    details = configured.get(link)
    assert details.status_code == 200
    assert "Lid rack" in details.text
    assert "model.stl" in details.text


# --- grid and list (OVR-07) ---------------------------------------------------------------------------------

def test_grid_is_default(study_client):
    page = study_client.get("/")
    assert cards(page) == 3 and rows(page) == 0


def test_list_view_keeps_filters_and_is_remembered(study_client):
    """OVR-07 AC-OVR-02."""
    page = study_client.get("/", params={"q": "a", "view": "list"})
    assert rows(page) == 1 and cards(page) == 0
    assert page.cookies.get(VIEW_COOKIE) == "list" or study_client.cookies.get(VIEW_COOKIE) == "list"
    again = study_client.get("/")  # cookie sent by the client
    assert rows(again) == 3


def test_list_row_content(study_client):
    """OVR-07: title, location, keywords, file types, date modified."""
    page = study_client.get("/", params={"q": "a", "view": "list"})
    row = page.text[page.text.index('class="model-row"'):]
    row = row[:row.index("</tr>")]
    for expected in ("A", "Home / Study", "desk", "FCStd", "STL", "2026-01-01"):
        assert expected in row


def test_the_thumbnail_in_the_list_is_a_link(study_client):
    """OVR-07: the small thumbnail leads to the model and is kept out of the tab order."""
    page = study_client.get("/", params={"q": "a", "view": "list"})
    row = page.text[page.text.index('class="model-row"'):]
    cell = row[:row.index("</td>")]
    title_link = row[row.index('<a class="title" href="'):].split('"')[3]
    assert f'<a class="thumb-link" href="{title_link}" tabindex="-1" aria-hidden="true">' in cell
    assert 'class="thumbnail small' in cell


def test_view_toggle_links_keep_query(study_client):
    page = study_client.get("/", params={"q": "a"})
    assert "view=list" in page.text and "q=a" in page.text


def test_invalid_view_falls_back_to_grid(study_client):
    assert cards(study_client.get("/", params={"view": "bogus"})) == 3


@pytest.mark.skipif(not hasattr(time, "tzset"), reason="the time zone cannot be changed on Windows")
def test_the_list_has_the_local_day(client, library, monkeypatch):
    """AC-OVR-19."""
    make_model(library, "Hook", updated_at="2026-01-01T23:30:00+00:00")
    make_model(library, "Pot", updated_at="some day")
    monkeypatch.setenv("TZ", "Europe/Berlin")
    time.tzset()
    try:
        page = client.get("/?view=list").text
    finally:
        monkeypatch.undo()
        time.tzset()
    assert re.findall(r'class="date">([^<]*)<', page) == ["2026-01-02", "some day"]


# --- nothing to show (OVR-09, OVR-25) -----------------------------------------------------------------------

def test_an_empty_library(client, library):
    """AC-OVR-20."""
    page = html.unescape(client.get("/").text)
    assert "There are no models yet." in page and "“Add”" in page
    assert "No models match" not in page and "0 models" not in page
    assert "<h2>Keywords</h2>" not in page and "<h2>File types</h2>" not in page
    make_model(library, "Hook")
    client.post("/rescan")
    page = client.get("/?q=zzz").text
    assert "No models match." in page and "There are no models yet." not in page
    assert "<h2>Keywords</h2>" not in page and "<h2>File types</h2>" in page


def test_the_number_of_entries(client, library):
    """AC-OVR-10."""
    make_model(library, "Home/Hook")
    make_group(library, "Home/Shelf")
    make_model(library, "Home/Shelf/Cloud")
    make_model(library, "Garden/Pot")
    for query in ("cat=Home", "cat=Home&direct=1", "cat=Home&sort=added"):  # the category is only in the top bar (OVR-35)
        line = re.search(r'<p class="result-count">.*?</p>', client.get(f"/?{query}").text, re.DOTALL).group(0)
        assert " ".join(re.sub(r"<[^>]*>", "", line).split()) == "1 model and 1 group"
    page = client.get("/?cat=Home&q=zzz").text
    assert "No models match." in page and "1 model" not in page
