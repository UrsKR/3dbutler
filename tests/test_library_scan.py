"""SPEC-001 (reading part), SPEC-017 (CAT-01 to CAT-03, CAT-09, CAT-10), FIL-03, FIL-04."""


from conftest import NEEDS_SPACED_NAMES, make_model

from threedbutler.library import scan_library


def by_title(result):
    return {m.record.title: m for m in result.models}


def test_category_and_subcategory_from_location(library):
    """CAT-01 AC-CAT-01, LIB-02."""
    make_model(library, "Home/Kitchen/Lid rack")
    model = by_title(scan_library(library))["Lid rack"]
    assert (model.category, model.subcategory) == ("Home", "Kitchen")


def test_category_without_subcategory(library):
    """CAT-02 AC-CAT-01."""
    make_model(library, "Home/Battery stand")
    model = by_title(scan_library(library))["Battery stand"]
    assert (model.category, model.subcategory) == ("Home", None)


def test_model_without_category(library):
    """CAT-02 / Q-043."""
    make_model(library, "Node Panel")
    model = by_title(scan_library(library))["Node Panel"]
    assert (model.category, model.subcategory) == (None, None)


@NEEDS_SPACED_NAMES
def test_category_names_are_trimmed(library):
    """CAT-09: 'Deck Boxes ' (trailing space) is shown as 'Deck Boxes'."""
    make_model(library, "Toys & Gaming/Deck Boxes /Card Box v2")
    model = by_title(scan_library(library))["Card Box v2"]
    assert model.subcategory == "Deck Boxes"


def test_models_deeper_than_two_levels_are_listed(library):
    """CAT-01 (CAT-08 withdrawn): listed with the whole path, nothing reported."""
    make_model(library, "Toys & Gaming/Miniatures/Dark Lord/Parts/Cloud")
    result = scan_library(library)
    assert [m.path for m in result.models] == [("Toys & Gaming", "Miniatures", "Dark Lord", "Parts")]
    assert result.problems == []
