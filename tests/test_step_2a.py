"""Step 2a: fixes from earlier reviews (OTH-06; P-05 / SPEC-004 AC-16).

P-02 (OVR-04, AC-2a) is browser behaviour and tested in tests/ui/test_ui_2a.py.
"""

import pytest
from conftest import STL_BYTES, make_model, snapshot
from fastapi.testclient import TestClient

from threedbutler import importer
from threedbutler.folder_import import import_folder
from threedbutler.importer import UploadedFile, import_model
from threedbutler.library import Library
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"


# --- OTH-06: "other files" in the file type filter -----------------------------------------

@pytest.fixture
def lib(library):
    make_model(library, "Home/A", files=("a.stl", "info.pdf"))
    make_model(library, "Home/B", files=("b.3mf",))
    make_model(library, "C", files=("c.FCStd", "Printables.webloc"))
    return Library(library)


def titles(models):
    return sorted(m.record.title for m in models)


def test_other_files_filter(lib):
    """OTH-06: models with at least one other file; link files are other files (SPEC-018)."""
    assert titles(lib.search(file_types=["other"])) == ["A", "C"]


def test_other_files_combines_with_or(lib):
    """OTH-06 with OVR-08 (Q-058): one of the selected types."""
    assert titles(lib.search(file_types=["other", "3mf"])) == ["A", "B", "C"]


def test_other_files_count_is_offered_last(lib):
    counts = lib.file_type_counts()
    assert counts[-1] == ("other", "Other files", 2)
    assert [key for key, _, _ in counts] == ["fcstd", "3mf", "stl", "obj", "scad", "f3d", "f3z", "step",
                                                "gcode", "image", "other"]


def test_type_keys_for_display_unchanged(lib):
    """The file types shown per model stay the supported types only."""
    assert lib.search(text="A")[0].type_keys == ["stl"]


def test_other_files_filter_in_overview(config_dir, library):
    make_model(library, "Home/A", files=("a.stl", "info.pdf"))
    make_model(library, "Home/B", files=("b.3mf",))
    save_settings(config_dir, Settings(library, 8765))
    client = TestClient(create_app(config_dir), base_url=BASE)
    page = client.get("/")
    assert "ft=other" in page.text and "Other files" in page.text
    filtered = client.get("/", params={"ft": "other"})
    assert 'id="model-count">1 model<' in filtered.text


def test_other_files_filter_hidden_without_other_files(config_dir, library):
    """As for the other types, an entry with 0 models is not offered."""
    make_model(library, "Home/B", files=("b.3mf",))
    save_settings(config_dir, Settings(library, 8765))
    assert "ft=other" not in TestClient(create_app(config_dir), base_url=BASE).get("/").text


# --- P-05, SPEC-004 AC-16: Ctrl+C during an import ----------------------------------------

def interrupt_on_second_copy(monkeypatch):
    real_copy = importer.shutil.copyfileobj
    calls = []

    def copy(*args, **kwargs):
        calls.append(1)
        if len(calls) == 2:
            raise KeyboardInterrupt
        return real_copy(*args, **kwargs)

    monkeypatch.setattr(importer.shutil, "copyfileobj", copy)


def test_interrupted_import_dialog_leaves_nothing(library, monkeypatch, tmp_path):
    """AC-16 for the import dialog, including a new category directory."""
    first, second = tmp_path / "a.stl", tmp_path / "b.stl"
    first.write_bytes(STL_BYTES)
    second.write_bytes(STL_BYTES)
    before = snapshot(library)
    interrupt_on_second_copy(monkeypatch)
    with first.open("rb") as a, second.open("rb") as b, pytest.raises(KeyboardInterrupt):
        import_model(library, "Clip", [UploadedFile("a.stl", a), UploadedFile("b.stl", b)],
                     category="Home", subcategory="Desk")
    assert snapshot(library) == before


def test_interrupted_folder_import_leaves_nothing(library, monkeypatch, tmp_path):
    """AC-16 for folder import; the source stays unchanged."""
    source = tmp_path / "src" / "Home" / "Kitchen" / "Lid rack"
    source.mkdir(parents=True)
    (source / "a.stl").write_bytes(STL_BYTES)
    (source / "b.stl").write_bytes(STL_BYTES)
    before, source_before = snapshot(library), snapshot(source)
    interrupt_on_second_copy(monkeypatch)
    with pytest.raises(KeyboardInterrupt):
        import_folder(library, source)
    assert snapshot(library) == before
    assert snapshot(source) == source_before
