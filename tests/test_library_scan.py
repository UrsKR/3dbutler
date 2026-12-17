"""SPEC-001 (reading part), SPEC-017 (CAT-01 to CAT-03, CAT-09, CAT-10), FIL-03, FIL-04."""

import shutil

import pytest
from conftest import NEEDS_SPACED_NAMES, make_model, snapshot

from threedbutler.filetypes import FileCategory
from threedbutler.library import LibraryNotFound, ProblemKind, scan_library


def by_title(result):
    return {m.record.title: m for m in result.models}


def test_category_and_subcategory_from_location(library):
    """CAT-01 AC-1, LIB-02 AC-5."""
    make_model(library, "Home/Kitchen/Lid holder")
    model = by_title(scan_library(library))["Lid holder"]
    assert (model.category, model.subcategory) == ("Home", "Kitchen")


def test_category_without_subcategory(library):
    """CAT-02 AC-2."""
    make_model(library, "Home/Battery holder")
    model = by_title(scan_library(library))["Battery holder"]
    assert (model.category, model.subcategory) == ("Home", None)


def test_model_without_category(library):
    """CAT-02 / Q-043."""
    make_model(library, "NFC Project")
    model = by_title(scan_library(library))["NFC Project"]
    assert (model.category, model.subcategory) == (None, None)


def test_plain_directories_are_not_models(library):
    """LIB-04: a directory is a model directory iff it has a sidecar."""
    make_model(library, "Home/Kitchen/Lid holder")
    (library / "Home" / "Kitchen" / "loose.stl").write_bytes(b"x")
    assert [m.record.title for m in scan_library(library).models] == ["Lid holder"]


@NEEDS_SPACED_NAMES
def test_category_names_are_trimmed(library):
    """CAT-09: 'Deck Boxes ' (trailing space) is shown as 'Deck Boxes'."""
    make_model(library, "Toys & Gaming/Deck Boxes /Uno Box v2")
    model = by_title(scan_library(library))["Uno Box v2"]
    assert model.subcategory == "Deck Boxes"


def test_models_deeper_than_two_levels_need_sorting(library):
    """CAT-08 / LIB-02: not listed, reported. Five levels: at four, the folder above would be a group
    (SPEC-014 GRP-11)."""
    make_model(library, "Toys & Gaming/Miniatures/Demon Lord/Parts/Cloud")
    result = scan_library(library)
    assert result.models == []
    assert [(p.kind, p.path.name) for p in result.problems] == [(ProblemKind.NEEDS_SORTING, "Cloud")]


def test_nested_model_is_reported(library):
    """LIB-13: the outer model is listed, the inner one reported."""
    make_model(library, "Home/Skadis/Shelf")
    make_model(library, "Home/Skadis/Shelf/Variant")
    result = scan_library(library)
    assert [m.record.title for m in result.models] == ["Shelf"]
    assert [(p.kind, p.path.name) for p in result.problems] == [(ProblemKind.NESTED, "Variant")]


def test_invalid_sidecar_is_reported_and_others_still_load(library):
    make_model(library, "Home/Good")
    bad = library / "Home" / "Bad"
    bad.mkdir()
    (bad / "3dbutler.json").write_text("{broken", encoding="utf-8")
    result = scan_library(library)
    assert [m.record.title for m in result.models] == ["Good"]
    assert [(p.kind, p.path.name) for p in result.problems] == [(ProblemKind.INVALID_SIDECAR, "Bad")]


def test_duplicate_id_is_reported(library):
    """A copied model directory must not shadow the original silently."""
    make_model(library, "Home/A", id="11111111-1111-1111-1111-111111111111")
    make_model(library, "Home/B", id="11111111-1111-1111-1111-111111111111")
    result = scan_library(library)
    assert len(result.models) == 1
    assert [p.kind for p in result.problems] == [ProblemKind.DUPLICATE_ID]


def test_files_are_listed_directly_from_the_directory(library):
    """FIL-03, FIL-04, LIB-18: direct files only, without sidecar and hidden files."""
    directory = make_model(library, "Home/Clip", files=("clip.FCStd", "clip.stl", "info.pdf"))
    (directory / ".DS_Store").write_bytes(b"x")
    (directory / "sub").mkdir()
    (directory / "sub" / "ignored.stl").write_bytes(b"x")
    model = by_title(scan_library(library))["Clip"]
    assert [(f.name, f.category) for f in model.files] == [
        ("clip.FCStd", FileCategory.CAD),
        ("clip.stl", FileCategory.PRINTABLE),
        ("info.pdf", FileCategory.OTHER),
    ]
    assert model.files[1].size > 0
    assert model.files[1].modified is not None


def test_hidden_directories_are_skipped(library):
    make_model(library, ".Trash/Old")
    assert scan_library(library).models == []


def test_missing_root_raises(tmp_path):
    """LIB-11."""
    with pytest.raises(LibraryNotFound):
        scan_library(tmp_path / "does-not-exist")


def test_scanning_changes_nothing(library):
    """LIB-12 AC-11."""
    make_model(library, "Home/Kitchen/Lid holder", files=("a.stl", "b.3mf"))
    make_model(library, "NFC Project")
    before = snapshot(library)
    scan_library(library)
    scan_library(library)
    assert snapshot(library) == before


def test_moved_directory_keeps_identity(library):
    """LIB-10 AC-9."""
    make_model(library, "Home/Kitchen/Lid holder", keywords=["pots"])
    model_id = scan_library(library).models[0].record.id
    (library / "Home" / "Storage").mkdir()
    shutil.move(library / "Home" / "Kitchen" / "Lid holder", library / "Home" / "Storage" / "Lid holder")
    model = scan_library(library).models[0]
    assert model.record.id == model_id
    assert (model.category, model.subcategory) == ("Home", "Storage")
    assert model.record.keywords == ["pots"]


def test_umlauts_and_special_characters(library):
    """NFR-10."""
    make_model(library, "Home/Bathroom/Oral B Zahnbürste")
    make_model(library, "Toys & Gaming/Board Games/Wingspan + 2 Expansions")
    titles = {m.record.title for m in scan_library(library).models}
    assert titles == {"Oral B Zahnbürste", "Wingspan + 2 Expansions"}
