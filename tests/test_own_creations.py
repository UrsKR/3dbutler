"""Own creations (specs/areas/details.md, OWN-01, OWN-03; specs/areas/overview.md, OWN-04, OWN-05)."""

import json
import re

import pytest
from conftest import client_for, make_group, make_model, save_field

from threedbutler.creators import OWN_CREATION, is_own_creation
from threedbutler.library import Library

TRAY = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
CLIP = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e72"
HOOK = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e73"
G_SHELF = "9a1e0c6e-0000-4000-8000-0000000005e1"
G_PLAIN = "9a1e0c6e-0000-4000-8000-0000000005e2"
ICON = 'class="own-icon"'


@pytest.fixture
def collection(library):
    """Two own creations, three other models, a group with one own member, a group without."""
    make_model(library, "Home/Desk Tray", id=TRAY, creator_name="own creation", keywords=["published"])
    make_model(library, "Home/Clip", id=CLIP, creator_name="Own-Creation")
    make_model(library, "Home/Hook", id=HOOK, creator_name="Maker Max")
    make_model(library, "Home/Lid rack")
    make_model(library, "Garden/Peg", creator_name="Own creations")
    make_group(library, "Home/Slatwall/Shelf", G_SHELF)
    make_model(library, "Home/Slatwall/Shelf/Cloud", creator_name="Own creation")
    make_model(library, "Home/Slatwall/Shelf/Plain", creator_name="Maker Max")
    make_group(library, "Home/Slatwall/Rack", G_PLAIN)
    make_model(library, "Home/Slatwall/Rack/One", creator_name="Maker Max")
    make_model(library, "Home/Slatwall/Rack/Two")
    return library


def titles(entries):
    return sorted(e.title for e in entries)


@pytest.fixture
def client(config_dir, collection):
    return client_for(config_dir, collection)


def cards(page):
    return sorted(re.findall(r'<span class="title">([^<]*)</span>', page))


def card(page, model_id):
    start = page.index(f'data-model-id="{model_id}"')
    return page[start:page.index("</article>", start)]


def row(page, model_id):
    start = page.index(f'data-model-id="{model_id}"')
    return page[start:page.index("</tr>", start)]


def details_creator(page):
    start = page.index("<dt>Creator</dt>")
    return page[start:page.index("</dd>", start)]


# --- what is an own creation (OWN-01) -----------------------------------------------------------------------

@pytest.mark.parametrize("value", ["Own creation", "own creation", "Own Creation", "own-creation", "OwnCreation",
                                   "  OWN CREATION  "])
def test_reserved_value(value):
    assert is_own_creation(value)


@pytest.mark.parametrize("value", [None, "", "Own creations", "Own creation by Max", "Own", "Maker Max"])
def test_other_values(value):
    assert not is_own_creation(value)


def test_spelling():
    """OWN-03: the spelling shown and suggested."""
    assert OWN_CREATION == "Own creation"


def test_index_marks_own_creations(collection):
    """OWN-01, OWN-05: a model by its creator; a group when at least one member is."""
    index = Library(collection)
    index.refresh()
    own = {e.title for e in index.cards if e.is_own_creation}
    assert own == {"Desk Tray", "Clip", "Shelf"}


# --- the filter (OWN-04) ------------------------------------------------------------------------------------

def test_search_own_creations(collection):
    """AC-OVR-03: only own creations, groups with an own member included."""
    index = Library(collection)
    index.refresh()
    assert titles(index.search(own=True)) == ["Clip", "Desk Tray", "Shelf"]
    assert len(index.search()) == 7  # without the filter, all cards: five models, two groups


def test_search_combines_with_keywords(collection):
    """AC-OVR-08: with the keyword "published"."""
    index = Library(collection)
    index.refresh()
    assert titles(index.search(own=True, keywords=["published"])) == ["Desk Tray"]


def test_own_creation_count(collection):
    """OWN-04: cards, a group counts once."""
    index = Library(collection)
    index.refresh()
    assert index.own_creation_count() == 3


def test_text_search_finds_own_creations(collection):
    """OVR-04, OWN-04: the search finds the reserved value like any other creator."""
    index = Library(collection)
    index.refresh()
    assert "Desk Tray" in titles(index.search(text="own creation"))


def test_overview_filter_entry(client):
    """OWN-04: a filter "Own creations" in the side bar, below the file types, with the number of cards."""
    page = client.get("/").text
    nav = page[page.index('<nav class="own-filter"'):]
    nav = nav[:nav.index("</nav>")]
    navs = [page.index(f'<nav class="{name}"') for name in ("categories", "keyword-filter", "own-filter", "filetype-filter")]
    assert navs == sorted(navs)  # OVR-19
    assert '<a class="chip" href="/?own=1">' in nav and "Own creations" in nav and '<span class="count">3</span>' in nav


def test_overview_filter_selected(client):
    """AC-OVR-03: only own creations; the count says so; selecting again removes the filter."""
    page = client.get("/?own=1").text
    assert cards(page) == ["Clip", "Desk Tray", "Shelf"]
    assert '<span id="model-count">2 models and 1 group</span>' in page
    nav = page[page.index('<nav class="own-filter"'):]
    assert '<a class="chip selected" href="/">' in nav[:nav.index("</nav>")]


def test_overview_filter_combines(client):
    """AC-OVR-08, OWN-04: with a keyword; links keep the filter, the search form too."""
    page = client.get("/?own=1&kw=published").text
    assert cards(page) == ["Desk Tray"]
    assert '<input type="hidden" name="own" value="1">' in page
    garden = re.search(r'<a href="([^"]*cat=Garden[^"]*)"', page).group(1)
    assert "own=1" in garden


def test_overview_filter_hidden_without_own_creations(config_dir, library):
    """OWN-04: no entry while the library has no own creation."""
    make_model(library, "Home/Hook", creator_name="Maker Max")
    page = client_for(config_dir, library).get("/").text
    assert 'class="own-filter"' not in page


# --- the hammer on the overview (OWN-05) --------------------------------------------------------------------

def test_cards_show_icon(client):
    """AC-OVR-03, OWN-05: grid view."""
    page = client.get("/?view=grid").text
    assert ICON in card(page, TRAY) and ICON in card(page, G_SHELF)
    assert ICON not in card(page, HOOK) and ICON not in card(page, G_PLAIN)
    assert 'aria-label="Own creation"' in card(page, TRAY) and "<title>Own creation</title>" in card(page, TRAY)


def test_list_rows_show_icon(client):
    """AC-OVR-03, OWN-05: list view."""
    page = client.get("/?view=list").text
    assert ICON in row(page, TRAY) and ICON in row(page, G_SHELF)
    assert ICON not in row(page, HOOK)


# --- the details page (OWN-01, OWN-03, INE-06) --------------------------------------------------------------

def test_the_page_of_an_own_creation(client):
    """AC-DET-33, OWN-03: "Own creation" in this spelling, with the icon."""
    creator = details_creator(client.get(f"/models/{TRAY}").text)
    assert ICON in creator and creator.rstrip().endswith("Own creation")
    assert "own creation" not in creator.replace("Own creation", "")  # not the stored spelling


def test_the_page_of_another_creator(client):
    creator = details_creator(client.get(f"/models/{HOOK}").text)
    assert ICON not in creator and "Maker Max" in creator


def test_details_page_suggests_own_creation(client):
    """AC-DET-17 (INE-06): a suggestion list; any other text stays possible."""
    assert '<datalist id="creator-list"><option value="Own creation"></datalist>' in client.get(f"/models/{HOOK}").text


def test_marking_and_unmarking(client, collection):
    """AC-DET-33: entering the value marks the model, replacing it removes the mark."""
    assert save_field(client, f"/models/{HOOK}", "creator_name", "own creation").status_code == 200
    sidecar = json.loads((collection / "Home" / "Hook" / "3dbutler.json").read_text(encoding="utf-8"))
    assert sidecar["creator_name"] == "own creation"
    assert ICON in details_creator(client.get(f"/models/{HOOK}").text)
    save_field(client, f"/models/{HOOK}", "creator_name", "Maker Max")
    assert ICON not in details_creator(client.get(f"/models/{HOOK}").text)
    assert ICON not in card(client.get("/?view=grid").text, HOOK)


def test_import_offers_no_mark(client):
    """OWN-01: an own creation is marked only by its creator, not when it is added."""
    page = client.get("/models/new").text
    assert "Own creation" not in page and "creator-list" not in page
