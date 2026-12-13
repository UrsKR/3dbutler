"""SPEC-004 import dialog (ADD-06, ADD-10 to ADD-13), LIB-05, CAT-02, CAT-09."""

import io
import json
import plistlib

import pytest
from conftest import STL_BYTES, snapshot

from threedbutler.importer import ImportRejected, UploadedFile, import_model
from threedbutler.library import LibraryNotFound, scan_library


def upload(name, data=STL_BYTES):
    return UploadedFile(name, io.BytesIO(data))


def sidecar(directory):
    return json.loads((directory / "3dbutler.json").read_text(encoding="utf-8"))


def test_import_copies_files_and_creates_sidecar(library, tmp_path):
    """ADD-10, ADD-11 AC-4: the source file stays unchanged."""
    source = tmp_path / "Downloads"
    source.mkdir()
    (source / "clip.stl").write_bytes(STL_BYTES)
    before = snapshot(source)
    with (source / "clip.stl").open("rb") as stream:
        model_dir = import_model(library, "Cable Clip", [UploadedFile("clip.stl", stream)])
    assert model_dir == library / "Cable Clip"
    assert (model_dir / "clip.stl").read_bytes() == STL_BYTES
    assert sidecar(model_dir)["title"] == "Cable Clip"
    assert snapshot(source) == before


def test_import_into_category_and_subcategory(library):
    """ADD-11, CAT-03: location defines the category, sidecar does not store it."""
    model_dir = import_model(library, "Cable Clip", [upload("clip.stl")], category="Home", subcategory="Study")
    assert model_dir == library / "Home" / "Study" / "Cable Clip"
    assert "category" not in sidecar(model_dir)
    model = scan_library(library).models[0]
    assert (model.category, model.subcategory) == ("Home", "Study")


def test_existing_category_is_reused_case_insensitively(library):
    """CAT-09: 'home ' finds the existing 'Home'."""
    (library / "Home").mkdir()
    model_dir = import_model(library, "Clip", [upload("clip.stl")], category="home ")
    assert model_dir == library / "Home" / "Clip"


def test_subcategory_requires_category(library):
    """CAT-02."""
    with pytest.raises(ValueError):
        import_model(library, "Clip", [upload("clip.stl")], subcategory="Study")


def test_name_collision(library):
    """LIB-05 AC-2."""
    import_model(library, "Cable Clip", [upload("clip.stl")])
    second = import_model(library, "Cable Clip", [upload("clip.stl")])
    assert second.name == "Cable Clip (2)"


def test_title_with_invalid_characters(library):
    """LIB-05 AC-3: directory sanitized, title kept as typed."""
    model_dir = import_model(library, "Box: 10/15", [upload("box.stl")])
    assert model_dir.name == "Box- 10-15"
    assert sidecar(model_dir)["title"] == "Box: 10/15"


def test_at_least_one_model_file_required(library):
    """ADD-13 AC-5: nothing is created."""
    with pytest.raises(ImportRejected):
        import_model(library, "Readme only", [upload("readme.pdf", b"%PDF")])
    assert list(library.iterdir()) == []


def test_other_files_are_accepted_with_a_model_file(library):
    """ADD-13."""
    model_dir = import_model(library, "Clip", [upload("clip.stl"), upload("info.pdf", b"%PDF")])
    assert sorted(p.name for p in model_dir.iterdir()) == ["3dbutler.json", "clip.stl", "info.pdf"]


def test_link_files_become_source_links(library):
    """ADD-06: the link file stays, its URL is added (once)."""
    url = "https://www.printables.com/model/1-clip"
    webloc = plistlib.dumps({"URL": url})
    model_dir = import_model(
        library, "Clip", [upload("clip.stl"), upload("Clip | Printables.com.webloc", webloc)],
        source_urls=[url, "https://makerworld.com/x"])
    assert sidecar(model_dir)["source_urls"] == [url, "https://makerworld.com/x"]
    assert any(p.suffix == ".webloc" for p in model_dir.iterdir())


def test_keywords_and_description_are_stored(library):
    """ADD-12; keyword normalisation KEY-02/KEY-03."""
    model_dir = import_model(library, "Clip", [upload("clip.stl")],
                             keywords=[" desk ", "Desk", "cable  tidy"], description="Notes")
    data = sidecar(model_dir)
    assert data["keywords"] == ["desk", "cable tidy"]
    assert data["description"] == "Notes"


def test_uploaded_names_cannot_escape_the_model_directory(library):
    """Security: path components in uploaded names are dropped."""
    model_dir = import_model(library, "Clip", [upload("../../evil.stl"), upload("..\\..\\evil2.stl")])
    assert sorted(p.name for p in model_dir.iterdir()) == ["3dbutler.json", "evil.stl", "evil2.stl"]
    assert sorted(p.name for p in library.iterdir()) == ["Clip"]


def test_hidden_files_are_skipped(library):
    """LIB-18."""
    model_dir = import_model(library, "Clip", [upload("clip.stl"), upload(".DS_Store", b"x")])
    assert not (model_dir / ".DS_Store").exists()


def test_duplicate_file_names_in_selection(library):
    model_dir = import_model(library, "Clip", [upload("clip.stl"), upload("clip.stl", b"other")])
    assert sorted(p.name for p in model_dir.iterdir()) == ["3dbutler.json", "clip (2).stl", "clip.stl"]


def test_failure_during_copy_leaves_nothing_behind(library):
    """LIB-16-like rollback: no half-imported model."""

    class Broken(io.RawIOBase):
        def readable(self):
            return True

        def readinto(self, buffer):
            raise OSError("read error")

    with pytest.raises(OSError):
        import_model(library, "Clip", [upload("clip.stl"), UploadedFile("b.stl", Broken())],
                     category="Home")
    assert list(library.iterdir()) == []


def test_empty_title_is_rejected(library):
    """MOD-02."""
    with pytest.raises(ValueError):
        import_model(library, "  ", [upload("clip.stl")])


def test_missing_library_root(tmp_path):
    """LIB-11."""
    with pytest.raises(LibraryNotFound):
        import_model(tmp_path / "missing", "Clip", [upload("clip.stl")])
