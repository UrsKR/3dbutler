"""SPEC-005 (OVR-04, 05, 06, 09, 13) and SPEC-017 (CAT-07, CAT-10 to CAT-12) on the in-memory index."""

import pytest
from conftest import make_model

from threedbutler.library import Library, LibraryNotFound


@pytest.fixture
def lib(library):
    make_model(library, "Home/Study/Cable Clip", keywords=["desk", "cable"],
               created_at="2026-01-03T00:00:00+00:00", updated_at="2026-02-01T00:00:00+00:00")
    make_model(library, "Home/Study/Pen Holder", keywords=["Desk"],
               created_at="2026-01-01T00:00:00+00:00", updated_at="2026-03-01T00:00:00+00:00")
    make_model(library, "Home/Kitchen/Lid holder",
               created_at="2026-01-02T00:00:00+00:00", updated_at="2026-01-02T00:00:00+00:00")
    make_model(library, "Replacements/Kitchen/Hinge")
    make_model(library, "Replacements/Spare Knob", keywords=["Kitchen"])
    make_model(library, "NFC Project", description="Tag reader with an ESP32",
               original_title="Badge Scanner", creator_name="Maker Joe")
    return Library(library)


def titles(models):
    return sorted(m.record.title for m in models)


def test_all_models(lib):
    """OVR-01."""
    assert len(lib.search()) == 6


def test_text_search_on_title(lib):
    """OVR-04 AC-2, case-insensitive."""
    assert titles(lib.search(text="clip")) == ["Cable Clip"]
    assert titles(lib.search(text="CLIP")) == ["Cable Clip"]


@pytest.mark.parametrize("text", ["esp32", "maker joe"])
def test_text_search_on_description_creator(lib, text):
    assert titles(lib.search(text=text)) == ["NFC Project"]


def test_original_title_is_not_searched(lib):
    """OVR-04, Q-104: a value left in a sidecar does not make a model match."""
    assert lib.search(text="badge scanner") == []


def test_text_search_on_keywords_and_categories(lib):
    """OVR-04, CAT-07, CAT-12: search finds keyword and subcategory of the same name."""
    assert titles(lib.search(text="cable")) == ["Cable Clip"]
    assert titles(lib.search(text="study")) == ["Cable Clip", "Pen Holder"]
    assert titles(lib.search(text="kitchen")) == ["Hinge", "Lid holder", "Spare Knob"]


def test_keyword_filter_requires_all(lib):
    """OVR-05 AC-3, case-insensitive."""
    assert titles(lib.search(keywords=["desk"])) == ["Cable Clip", "Pen Holder"]
    assert titles(lib.search(keywords=["DESK", "cable"])) == ["Cable Clip"]


def test_keyword_filter_does_not_match_categories(lib):
    """CAT-12: keyword 'Kitchen' and subcategory 'Kitchen' are different filters."""
    assert titles(lib.search(keywords=["Kitchen"])) == ["Spare Knob"]


def test_category_filter_includes_subcategories(lib):
    """OVR-13, CAT-07 AC-4."""
    assert titles(lib.search(category="Home")) == ["Cable Clip", "Lid holder", "Pen Holder"]
    assert titles(lib.search(category=" home ")) == ["Cable Clip", "Lid holder", "Pen Holder"]


def test_subcategory_belongs_to_category(lib):
    """CAT-10 / Q-045."""
    assert titles(lib.search(category="Home", subcategory="Kitchen")) == ["Lid holder"]
    assert titles(lib.search(category="Replacements", subcategory="Kitchen")) == ["Hinge"]


def test_filters_combine(lib):
    assert titles(lib.search(text="holder", category="Home", subcategory="Study")) == ["Pen Holder"]


def test_sort_by_title_is_default_and_case_insensitive(lib):
    """OVR-06."""
    assert [m.record.title for m in lib.search()] == [
        "Cable Clip", "Hinge", "Lid holder", "NFC Project", "Pen Holder", "Spare Knob"]


def test_sort_by_date_added_and_modified(lib):
    """OVR-06: newest first."""
    added = [m.record.title for m in lib.search(category="Home", sort="added")]
    assert added == ["Cable Clip", "Lid holder", "Pen Holder"]
    modified = [m.record.title for m in lib.search(category="Home", sort="modified")]
    assert modified == ["Pen Holder", "Cable Clip", "Lid holder"]


def test_category_tree_with_counts(lib):
    """OVR-13, CAT-10."""
    tree = lib.category_tree()
    assert [(c.name, c.count, [(s.name, s.count) for s in c.subcategories]) for c in tree.categories] == [
        ("Home", 3, [("Kitchen", 1), ("Study", 2)]),
        ("Replacements", 2, [("Kitchen", 1)]),
    ]
    assert tree.uncategorized == 1


def test_keyword_counts_keep_first_spelling(lib):
    """OVR-05 (filter list); KEY-02 spelling rule."""
    assert lib.keyword_counts() == [("cable", 1), ("desk", 2), ("Kitchen", 1)]


def test_model_keywords_include_category_marked(lib):
    """CAT-11."""
    model = lib.search(text="cable clip")[0]
    assert lib.model_keywords(model) == [
        ("Home", "category"), ("Study", "subcategory"), ("desk", "keyword"), ("cable", "keyword")]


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
