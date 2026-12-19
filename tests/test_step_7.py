"""Step 7: own creations (SPEC-031 OWN-01 to OWN-09, AC-1 to AC-9)."""

import json
import re

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler.creators import OWN_CREATION, is_own_creation
from threedbutler.library import Library
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
GROUP_FILE = "3dbutler-group.json"
TRAY = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
CLIP = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e72"
HOOK = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e73"
G_SHELF = "9a1e0c6e-0000-4000-8000-0000000005e1"
G_PLAIN = "9a1e0c6e-0000-4000-8000-0000000005e2"
ICON = 'class="own-icon"'


def make_group(root, rel, id):
    directory = root / rel
    directory.mkdir(parents=True, exist_ok=True)
    data = {"schema_version": 1, "id": id, "title": directory.name, "created_at": "2026-01-01T00:00:00+00:00",
            "updated_at": "2026-01-01T00:00:00+00:00"}
    (directory / GROUP_FILE).write_text(json.dumps(data), encoding="utf-8")
    return directory


# --- recognising the reserved value (OWN-01, AC-2) --------------------------------------------------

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


# --- the index (OWN-01, OWN-04, OWN-09) ------------------------------------------------------------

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


def test_index_marks_own_creations(collection):
    """OWN-01, OWN-09: a model by its creator; a group when at least one member is (Q-150)."""
    index = Library(collection)
    index.refresh()
    own = {e.title for e in index.cards if e.is_own_creation}
    assert own == {"Desk Tray", "Clip", "Shelf"}


def test_search_own_creations(collection):
    """AC-4, AC-5: only own creations, groups with an own member included."""
    index = Library(collection)
    index.refresh()
    assert titles(index.search(own=True)) == ["Clip", "Desk Tray", "Shelf"]
    assert len(index.search()) == 7  # without the filter, all cards: five models, two groups


def test_search_combines_with_keywords(collection):
    """AC-6: with the keyword "published"."""
    index = Library(collection)
    index.refresh()
    assert titles(index.search(own=True, keywords=["published"])) == ["Desk Tray"]


def test_own_creation_count(collection):
    """OWN-04: cards, a group counts once (Q-130)."""
    index = Library(collection)
    index.refresh()
    assert index.own_creation_count() == 3


def test_text_search_finds_own_creations(collection):
    """AC-8, OWN-07: no exception for the reserved value."""
    index = Library(collection)
    index.refresh()
    assert "Desk Tray" in titles(index.search(text="own creation"))


# --- the web pages ---------------------------------------------------------------------------------

@pytest.fixture
def client(config_dir, collection):
    save_settings(config_dir, Settings(collection))
    return TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url=BASE)


def cards(page):
    return sorted(re.findall(r'<span class="title">([^<]*)</span>', page))


def card(page, model_id):
    start = page.index(f'data-model-id="{model_id}"')
    return page[start:page.index("</article>", start)]


def row(page, model_id):
    start = page.index(f'data-model-id="{model_id}"')
    return page[start:page.index("</tr>", start)]


def test_overview_filter_entry(client):
    """OWN-04: a filter "Own creations" in the side bar, below the file types, with the number of cards."""
    page = client.get("/").text
    nav = page[page.index('<nav class="own-filter"'):]
    nav = nav[:nav.index("</nav>")]
    assert page.index('<nav class="filetype-filter"') < page.index('<nav class="own-filter"') \
        < page.index('<nav class="keyword-filter"')
    assert '<a class="chip" href="/?own=1">' in nav and "Own creations" in nav and '<span class="count">3</span>' in nav


def test_overview_filter_selected(client):
    """AC-4, AC-5: only own creations; the count says so; selecting again removes the filter."""
    page = client.get("/?own=1").text
    assert cards(page) == ["Clip", "Desk Tray", "Shelf"]
    assert '<span id="model-count">2 models and 1 group</span>' in page
    nav = page[page.index('<nav class="own-filter"'):]
    assert '<a class="chip selected" href="/">' in nav[:nav.index("</nav>")]


def test_overview_filter_combines(client):
    """AC-6, OWN-04: with a keyword; links keep the filter, the search form too."""
    page = client.get("/?own=1&kw=published").text
    assert cards(page) == ["Desk Tray"]
    assert '<input type="hidden" name="own" value="1">' in page
    garden = re.search(r'<a href="([^"]*cat=Garden[^"]*)"', page).group(1)
    assert "own=1" in garden


def test_overview_filter_hidden_without_own_creations(config_dir, library):
    """OWN-04: no entry while the library has no own creation."""
    make_model(library, "Home/Hook", creator_name="Maker Max")
    save_settings(config_dir, Settings(library))
    page = TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url=BASE).get("/").text
    assert 'class="own-filter"' not in page


def test_cards_show_icon(client):
    """AC-7, AC-5, OWN-05: grid view."""
    page = client.get("/?view=grid").text
    assert ICON in card(page, TRAY) and ICON in card(page, G_SHELF)
    assert ICON not in card(page, HOOK) and ICON not in card(page, G_PLAIN)
    assert 'aria-label="Own creation"' in card(page, TRAY) and "<title>Own creation</title>" in card(page, TRAY)


def test_list_rows_show_icon(client):
    """AC-7, OWN-05: list view."""
    page = client.get("/?view=list").text
    assert ICON in row(page, TRAY) and ICON in row(page, G_SHELF)
    assert ICON not in row(page, HOOK)


def details_creator(page):
    start = page.index("<dt>Creator</dt>")
    return page[start:page.index("</dd>", start)]


def test_details_page(client):
    """AC-1, OWN-03: "Own creation" in this spelling, with the icon."""
    creator = details_creator(client.get(f"/models/{TRAY}").text)
    assert ICON in creator and creator.rstrip().endswith("Own creation")
    assert "own creation" not in creator.replace("Own creation", "")  # not the stored spelling


def test_details_page_other_creator(client):
    creator = details_creator(client.get(f"/models/{HOOK}").text)
    assert ICON not in creator and "Maker Max" in creator


def test_edit_page_suggests_own_creation(client):
    """AC-3, OWN-02: a suggestion list; any other text stays possible."""
    page = client.get(f"/models/{HOOK}/edit").text
    assert '<input id="creator_name" name="creator_name" value="Maker Max" list="creator-list" autocomplete="off">' \
        in page
    assert '<datalist id="creator-list"><option value="Own creation"></datalist>' in page


def edit_form(client, model_id, **changes):
    page = client.get(f"/models/{model_id}/edit").text
    values = dict(re.findall(r'<input id="(title|creator_name|license)" name="\1" value="([^"]*)"', page))
    marker = 'name="fingerprint" value="'
    start = page.index(marker) + len(marker)
    return {**values, "fingerprint": page[start:page.index('"', start)], **changes}


def test_marking_and_unmarking(client, collection):
    """AC-1, AC-9: entering the value marks the model, replacing it removes the mark."""
    response = client.post(f"/models/{HOOK}/edit", data=edit_form(client, HOOK, creator_name="own creation"),
                           follow_redirects=False)
    assert response.status_code == 303
    sidecar = json.loads((collection / "Home" / "Hook" / "3dbutler.json").read_text(encoding="utf-8"))
    assert sidecar["creator_name"] == "own creation"
    assert ICON in details_creator(client.get(f"/models/{HOOK}").text)
    client.post(f"/models/{HOOK}/edit", data=edit_form(client, HOOK, creator_name="Maker Max"))
    assert ICON not in details_creator(client.get(f"/models/{HOOK}").text)
    assert ICON not in card(client.get("/?view=grid").text, HOOK)


def test_import_offers_no_mark(client):
    """OWN-08: the import dialog has no own-creation control."""
    page = client.get("/models/new").text
    assert "Own creation" not in page and "creator-list" not in page
