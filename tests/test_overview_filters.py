"""Step 1b: file type filter (OVR-08) and "Without category / subcategory" (OVR-14) on the index."""

import pytest
from conftest import make_model

from threedbutler.library import Library


@pytest.fixture
def lib(library):
    make_model(library, "Home/Study/A", files=("a.FCStd", "a.stl"))
    make_model(library, "Home/B", files=("b.3mf",))
    make_model(library, "C", files=("c.FCStd",))
    make_model(library, "Home/Kitchen/D", files=("d.stl", "notes.pdf"))
    return Library(library)


def titles(models):
    return sorted(m.record.title for m in models)


def test_file_type_filter_single(lib):
    """OVR-08 AC-6."""
    assert titles(lib.search(file_types=["fcstd"])) == ["A", "C"]


def test_file_type_filter_matches_any_selected(lib):
    """OVR-08 AC-6 / Q-058: one of the selected types is enough."""
    assert titles(lib.search(file_types=["stl", "3mf"])) == ["A", "B", "D"]


def test_file_type_filter_ignores_case_and_unknown(lib):
    assert titles(lib.search(file_types=["FCStd"])) == ["A", "C"]
    assert titles(lib.search(file_types=["pdf"])) == []  # single other extensions are not filter keys


def test_file_type_counts(lib):
    """OVR-08: available types with the number of models having each; OTH-06: other files last."""
    assert lib.file_type_counts() == [("fcstd", "FCStd", 2), ("3mf", "3MF", 1), ("stl", "STL", 2),
                                      ("obj", "OBJ", 0), ("scad", "SCAD", 0), ("f3d", "F3D", 0),
                                      ("f3z", "F3Z", 0), ("step", "STEP", 0), ("gcode", "G-code", 0),
                                      ("image", "Image files", 0), ("other", "Other files", 1)]


def test_without_category(lib):
    """OVR-14 AC-8."""
    assert titles(lib.search(without_category=True)) == ["C"]


def test_without_subcategory(lib):
    """OVR-14 AC-8."""
    assert titles(lib.search(category="Home", without_subcategory=True)) == ["B"]


def test_filters_combine(lib):
    assert titles(lib.search(without_category=True, file_types=["stl"])) == []
    assert titles(lib.search(category="Home", file_types=["stl"])) == ["A", "D"]


def test_category_tree_counts_models_without_subcategory(lib):
    """OVR-14: count for the "Uncategorized" entry within a level (SPEC-048 DEP-03)."""
    home = lib.category_tree().categories[0]
    assert (home.name, home.count, home.direct) == ("Home", 3, 1)
