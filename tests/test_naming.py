"""LIB-05, CAT-09, NFR-10: naming of directories."""

import pytest

from threedbutler.naming import names_equal, sanitize_name, unique_dir_name


@pytest.mark.parametrize(
    "title",
    ["Lid holder", "Oral B Zahnbürste", "Toys & Gaming", "Wingspan + 2 Expansions", "Don't Panic"],
)
def test_natural_names_are_kept(title):
    """LIB-05 / Q-032: the title as typed, no slugs."""
    assert sanitize_name(title) == title


def test_invalid_characters_are_replaced():
    """LIB-05 AC-3: no characters that are invalid on any platform."""
    assert sanitize_name("Box: 10/15") == "Box- 10-15"
    assert sanitize_name('a\\b*c?d"e<f>g|h') == "a-b-c-d-e-f-g-h"


def test_control_characters_are_replaced():
    assert sanitize_name("tab\there") == "tab-here"


def test_leading_and_trailing_spaces_and_dots_are_removed():
    assert sanitize_name(" Deck Boxes ") == "Deck Boxes"
    assert sanitize_name("name.") == "name"
    assert sanitize_name("..hidden") == "hidden"


@pytest.mark.parametrize("reserved", ["CON", "nul", "Com1", "LPT9", "aux"])
def test_windows_reserved_names_get_suffix(reserved):
    assert sanitize_name(reserved) == reserved + "_"


def test_names_containing_reserved_words_are_kept():
    assert sanitize_name("Console") == "Console"


@pytest.mark.parametrize("title", ["", "   ", "...", " . "])
def test_empty_names_are_rejected(title):
    with pytest.raises(ValueError):
        sanitize_name(title)


def test_unique_dir_name_without_collision(tmp_path):
    assert unique_dir_name(tmp_path, "Cable Clip") == "Cable Clip"


def test_unique_dir_name_appends_number(tmp_path):
    """LIB-05 AC-2."""
    (tmp_path / "Cable Clip").mkdir()
    assert unique_dir_name(tmp_path, "Cable Clip") == "Cable Clip (2)"
    (tmp_path / "Cable Clip (2)").mkdir()
    assert unique_dir_name(tmp_path, "Cable Clip") == "Cable Clip (3)"


def test_unique_dir_name_ignores_case(tmp_path):
    """Case-insensitive file systems (macOS, Windows) must not collide."""
    (tmp_path / "cable clip").mkdir()
    assert unique_dir_name(tmp_path, "Cable Clip") == "Cable Clip (2)"


def test_unique_dir_name_on_missing_parent(tmp_path):
    assert unique_dir_name(tmp_path / "new", "X") == "X"


def test_names_equal_ignores_case_and_outer_spaces():
    """CAT-09."""
    assert names_equal(" Kitchen ", "kitchen")
    assert not names_equal("Kitchen", "Kitchens")
