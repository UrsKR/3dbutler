"""Search, filters and sorting on the overview (specs/areas/overview.md, OVR-04 to OVR-08, OVR-19 to OVR-24)."""

import html
import json
import re

import pytest
from conftest import client_for, make_model

from threedbutler.library import Library
from threedbutler.settings import Settings, save_settings


@pytest.fixture
def lib(library):
    make_model(library, "Home/Study/Cable Clip", keywords=["desk", "cable"],
               created_at="2026-01-03T00:00:00+00:00", updated_at="2026-02-01T00:00:00+00:00")
    make_model(library, "Home/Study/Pen Holder", keywords=["Desk"],
               created_at="2026-01-01T00:00:00+00:00", updated_at="2026-03-01T00:00:00+00:00")
    make_model(library, "Home/Kitchen/Lid rack",
               created_at="2026-01-02T00:00:00+00:00", updated_at="2026-01-02T00:00:00+00:00")
    make_model(library, "Replacements/Kitchen/Hinge")
    make_model(library, "Replacements/Spare Knob", keywords=["Kitchen"])
    make_model(library, "Node Panel", description="Tag reader with an ESP32",
               original_title="Badge Scanner", creator_name="Maker Joe")
    return Library(library)


def titles(models):
    return sorted(m.record.title for m in models)


@pytest.fixture
def configured(config_dir, library):
    save_settings(config_dir, Settings(library, 8765))
    make_model(library, "Home/Study/Cable Clip", keywords=["desk", "cable"])
    make_model(library, "Home/Kitchen/Lid rack")
    make_model(library, "Node Panel")
    return client_for(config_dir)


@pytest.fixture
def typed_lib(library):
    make_model(library, "Home/Study/A", files=("a.FCStd", "a.stl"))
    make_model(library, "Home/B", files=("b.3mf",))
    make_model(library, "C", files=("c.FCStd",))
    make_model(library, "Home/Kitchen/D", files=("d.stl", "notes.pdf"))
    return Library(library)


@pytest.fixture
def study_client(config_dir, library):
    save_settings(config_dir, Settings(library, 8765))
    make_model(library, "Home/Study/A", files=("a.FCStd", "a.stl"), keywords=["desk"])
    make_model(library, "Home/B", files=("b.3mf",))
    make_model(library, "C", files=("c.FCStd",))
    return client_for(config_dir)


def cards(page):
    return page.text.count('class="model-card"')


def side_bar(page):
    """The entries of the side bar below the categories: text -> address."""
    part = page.split('aria-label="Categories"')[1].split("</nav>", 1)[1].split("</aside>")[0]
    return {re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", text)).strip(): html.unescape(address)
            for address, text in re.findall(r'<a[^>]*href="([^"]*)"[^>]*>(.*?)</a>', part, re.DOTALL)}


# --- the search (OVR-04) ------------------------------------------------------------------------------------

def test_all_models(lib):
    """OVR-01."""
    assert len(lib.search()) == 6


def test_text_search_on_title(lib):
    """OVR-04 AC-OVR-05, case-insensitive."""
    assert titles(lib.search(text="clip")) == ["Cable Clip"]
    assert titles(lib.search(text="CLIP")) == ["Cable Clip"]


@pytest.mark.parametrize("text", ["esp32", "maker joe"])
def test_text_search_on_description_creator(lib, text):
    assert titles(lib.search(text=text)) == ["Node Panel"]


def test_original_title_is_not_searched(lib):
    """OVR-04: a value left in a sidecar does not make a model match."""
    assert lib.search(text="badge scanner") == []


def test_text_search_on_keywords_and_categories(lib):
    """OVR-04, DEP-02, DEP-05, CAT-12: search finds keyword and subcategory of the same name."""
    assert titles(lib.search(text="cable")) == ["Cable Clip"]
    assert titles(lib.search(text="study")) == ["Cable Clip", "Pen Holder"]
    assert titles(lib.search(text="kitchen")) == ["Hinge", "Lid rack", "Spare Knob"]


def test_overview_search(configured):
    """OVR-04."""
    page = configured.get("/", params={"q": "clip"})
    assert page.text.count('class="model-card"') == 1
    assert 'id="model-count">1 model<' in page.text


def test_htmx_request_returns_only_results(configured):
    """OVR-04: live update while typing replaces only the result list."""
    partial = configured.get("/", params={"q": "clip"}, headers={"HX-Request": "true"})
    assert "<html" not in partial.text
    assert 'id="results"' in partial.text
    assert partial.text.count('class="model-card"') == 1


def test_only_a_search_gets_the_bare_results(client, library):
    """AC-OVR-15: the browser neither keeps them as the page nor asks for them when going back."""
    make_model(library, "Hook")
    part = client.get("/?q=hook", headers={"HX-Request": "true"})
    assert "<html" not in part.text and part.headers["cache-control"] == "no-store"
    back = client.get("/?q=hook", headers={"HX-Request": "true", "HX-History-Restore-Request": "true"})
    assert "<html" in back.text
    assert "HX-Request" in client.get("/?q=hook").headers["vary"]


# --- keywords and categories (OVR-05, OVR-21) ---------------------------------------------------------------

def test_keyword_filter_requires_all(lib):
    """OVR-05 AC-OVR-06, case-insensitive."""
    assert titles(lib.search(keywords=["desk"])) == ["Cable Clip", "Pen Holder"]
    assert titles(lib.search(keywords=["DESK", "cable"])) == ["Cable Clip"]


def test_text_and_category_combine(lib):
    assert titles(lib.search(text="holder", path=["Home", "Study"])) == ["Pen Holder"]


def test_keyword_filter(configured):
    """OVR-05."""
    page = configured.get("/", params=[("kw", "desk"), ("kw", "cable")])
    assert page.text.count('class="model-card"') == 1


# --- file types (OVR-08) ------------------------------------------------------------------------------------

def test_file_type_filter_single(typed_lib):
    """OVR-08 AC-OVR-07."""
    assert titles(typed_lib.search(file_types=["fcstd"])) == ["A", "C"]


def test_file_type_filter_matches_any_selected(typed_lib):
    """OVR-08 AC-OVR-07: one of the selected types is enough."""
    assert titles(typed_lib.search(file_types=["stl", "3mf"])) == ["A", "B", "D"]


def test_file_type_filter_ignores_case_and_unknown(typed_lib):
    assert titles(typed_lib.search(file_types=["FCStd"])) == ["A", "C"]
    assert titles(typed_lib.search(file_types=["pdf"])) == []  # single other extensions are not filter keys


def test_file_type_counts(typed_lib):
    """OVR-08: available types with the number of models having each; FIL-02: other files last."""
    assert typed_lib.file_type_counts() == [("fcstd", "FCStd", 2), ("3mf", "3MF", 1), ("stl", "STL", 2),
                                      ("obj", "OBJ", 0), ("scad", "SCAD", 0), ("f3d", "F3D", 0),
                                      ("f3z", "F3Z", 0), ("step", "STEP", 0), ("gcode", "G-code", 0),
                                      ("image", "Image files", 0), ("archive", "Archives", 0),
                                      ("other", "Other files", 1)]


def test_category_and_file_type_combine(typed_lib):
    assert titles(typed_lib.search(direct=True, file_types=["stl"])) == []
    assert titles(typed_lib.search(path=["Home"], file_types=["stl"])) == ["A", "D"]


def test_file_type_filter_in_the_address(study_client):
    """OVR-08 AC-OVR-07."""
    assert cards(study_client.get("/", params={"ft": "fcstd"})) == 2
    assert cards(study_client.get("/", params=[("ft", "stl"), ("ft", "3mf")])) == 2


def test_file_type_filter_offered_with_counts(study_client):
    page = study_client.get("/")
    assert "ft=fcstd" in page.text and "FCStd" in page.text


# --- what is selected (OVR-22 to OVR-24) --------------------------------------------------------------------

@pytest.mark.parametrize(("query", "entry"), [("kw=gift", "gift 0"), ("ft=obj", "OBJ 0"), ("own=1", "Own creations 0")])
def test_what_is_selected_stays_in_the_side_bar(client, library, query, entry):
    """AC-OVR-17."""
    make_model(library, "Home/Hook", keywords=["wall"])
    page = client.get(f"/?{query}&cat=Home").text
    assert side_bar(page)[entry] == "/?cat=Home"  # a click takes it back
    assert entry not in side_bar(client.get("/").text)
    assert '<option value="gift">' not in page  # but it is not suggested for other models


def test_a_selected_keyword_is_listed_once(client, library):
    make_model(library, "Hook", keywords=["Gift"])
    entries = [name for name in side_bar(client.get("/?kw=GIFT&kw=gift").text) if name.casefold().startswith("gift")]
    assert entries == ["Gift 1"]


def test_links_and_forms_keep_the_new_models(client, library):
    """AC-OVR-18."""
    make_model(library, "Home/Hook", keywords=["wall"])
    (library / "Home/New").mkdir()
    (library / "Home/New/new.stl").write_bytes(b"solid x\nendsolid x\n")
    client.post("/rescan")
    page = client.get("/?adopted=last").text
    assert '<input type="hidden" name="adopted" value="last">' in page  # for search and sorting
    for address in [*side_bar(page).values(), *re.findall(r'href="(/\?[^"]*view=[^"]*)"', page)]:
        assert address == "/keywords" or "adopted=last" in address
    assert ">Hook<" not in client.get("/?adopted=last&sort=added&view=list&cat=Home").text


# --- the order (OVR-06) -------------------------------------------------------------------------------------

def test_sort_by_title_is_default_and_case_insensitive(lib):
    """AC-OVR-09, OVR-06."""
    assert [m.record.title for m in lib.search()] == [
        "Cable Clip", "Hinge", "Lid rack", "Node Panel", "Pen Holder", "Spare Knob"]


def test_sort_by_date_added_and_modified(lib):
    """AC-OVR-09, OVR-06: newest first."""
    added = [m.record.title for m in lib.search(path=["Home"], sort="added")]
    assert added == ["Cable Clip", "Lid rack", "Pen Holder"]
    modified = [m.record.title for m in lib.search(path=["Home"], sort="modified")]
    assert modified == ["Pen Holder", "Cable Clip", "Lid rack"]


# --- the way back to the results (OVR-27, OVR-33) -----------------------------------------------------------

def test_what_the_trail_names(config_dir, lib):
    """AC-OVR-22: the filters in their order, keywords in the spelling of the library, and the address."""
    client = client_for(config_dir, lib.root)

    def recorded(query):
        nav = re.search(r'<nav class="trail"[^>]*>', client.get(query).text).group(0)
        found = {name: html.unescape(value) for name, value in re.findall(r'data-(\w+)="([^"]*)"', nav)}
        return found["address"], [(p["kind"], p["name"]) for p in json.loads(found["parts"])], found["category"]

    assert recorded("/?adopted=last&ft=stl&own=1&kw=CABLE&kw=%22gone%22&cat=Home/Study&sort=added&deleted=Lid") == (
        "/?cat=Home%2FStudy&kw=CABLE&kw=%22gone%22&ft=stl&sort=added&own=1&adopted=last",
        [("keyword", "cable"), ("keyword", '"gone"'), ("creator", "Own creations"), ("type", "STL"), ("adopted", "New models")],
        "Home / Study")
    assert recorded("/?cat=Home&direct=1") == ("/?cat=Home&direct=1", [], "Home / Uncategorized")
    assert recorded("/") == ("/", [], "")
    others = recorded("/?ft=image&ft=other&ft=unknown")[1]  # FIL-02; the last one only in an address typed by hand
    assert others == [("type", "Image files"), ("type", "Other files"), ("type", "unknown")]
