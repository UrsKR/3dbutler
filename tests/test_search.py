"""Search, keyword filter and sorting on the index (OVR-01, OVR-04 to OVR-06, OVR-11)."""

import pytest
from conftest import make_model

from threedbutler.library import Library, LibraryNotFound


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
    """OVR-04, Q-104: a value left in a sidecar does not make a model match."""
    assert lib.search(text="badge scanner") == []


def test_text_search_on_keywords_and_categories(lib):
    """OVR-04, DEP-02, DEP-05, CAT-12: search finds keyword and subcategory of the same name."""
    assert titles(lib.search(text="cable")) == ["Cable Clip"]
    assert titles(lib.search(text="study")) == ["Cable Clip", "Pen Holder"]
    assert titles(lib.search(text="kitchen")) == ["Hinge", "Lid rack", "Spare Knob"]


def test_keyword_filter_requires_all(lib):
    """OVR-05 AC-OVR-06, case-insensitive."""
    assert titles(lib.search(keywords=["desk"])) == ["Cable Clip", "Pen Holder"]
    assert titles(lib.search(keywords=["DESK", "cable"])) == ["Cable Clip"]


def test_filters_combine(lib):
    assert titles(lib.search(text="holder", category="Home", subcategory="Study")) == ["Pen Holder"]


def test_sort_by_title_is_default_and_case_insensitive(lib):
    """OVR-06."""
    assert [m.record.title for m in lib.search()] == [
        "Cable Clip", "Hinge", "Lid rack", "Node Panel", "Pen Holder", "Spare Knob"]


def test_sort_by_date_added_and_modified(lib):
    """OVR-06: newest first."""
    added = [m.record.title for m in lib.search(category="Home", sort="added")]
    assert added == ["Cable Clip", "Lid rack", "Pen Holder"]
    modified = [m.record.title for m in lib.search(category="Home", sort="modified")]
    assert modified == ["Pen Holder", "Cable Clip", "Lid rack"]


def test_get_by_id(lib):
    model = lib.search(text="hinge")[0]
    assert lib.get(model.record.id) is model
    assert lib.get("unknown") is None


def test_refresh_picks_up_changes(lib, library):
    """OVR-11, LIB-06."""
    make_model(library, "Home/New One")
    assert len(lib.search()) == 6
    lib.refresh()
    assert len(lib.search()) == 7


def test_missing_root(tmp_path):
    """LIB-11."""
    with pytest.raises(LibraryNotFound):
        Library(tmp_path / "missing")
