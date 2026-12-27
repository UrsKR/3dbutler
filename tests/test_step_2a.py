"""Step 2a: fixes from earlier reviews (OTH-06; P-05 / SPEC-004 AC-16).

P-02 (OVR-04, AC-2a) is browser behaviour and tested in tests/ui/test_ui_2a.py.
"""

import pytest
from conftest import STL_BYTES, snapshot

from threedbutler import importer
from threedbutler.folder_import import import_folder
from threedbutler.importer import UploadedFile, import_model

# --- P-05, AC-ADD-15: Ctrl+C during an import ----------------------------------------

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
