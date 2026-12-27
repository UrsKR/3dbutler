"""Step 20b: files in a model's sub-folders (SPEC-059 SUB-01 to SUB-09, AC-1 to AC-9)."""

import os

import pytest
from conftest import client_for, make_model, put, put_model

from threedbutler.bulk_import import BulkJob, preview_bulk
from threedbutler.folder_import import import_folder, preview_folder
from threedbutler.group_import import find_members, import_group
from threedbutler.library import model_files
from threedbutler.sidecar import read_sidecar
from threedbutler.splitting import propose_split

ID = "7f0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e20"


def parts_of(directory):
    return {name: info.get("part_name") for name, info in read_sidecar(directory).file_info.items()}


def names_of(files):
    return [f.name for f in files]


# --- SUB-02, OVR-08: pages, filter, thumbnail --------------------------------------------------------------------


def test_nested_folders_have_a_text_per_case(library, config_dir):
    """SPEC-004 D-16."""
    put(library / "Box", "box.stl")
    put(library / "Box" / "Lid", "lid.stl")
    put_model(library, "Box/Knight", "knight.stl")  # with a record, the folder is not asked about (SPEC-050)
    broken = library / "Broken"
    put(broken, "b.stl")
    (broken / "3dbutler.json").write_text("{", encoding="utf-8")
    put_model(library, "Broken/Inner", "i.stl")
    page = client_for(config_dir, library).get("/").text
    for text in ("Not adopted: has model files of its own and models in its sub-folders",
                 "Not adopted: inside a folder that has model files of its own",
                 "Not shown: a model inside another model"):
        assert f"<h3>{text} · 1</h3>" in page


def test_rescan_report_names_the_models(library, config_dir):
    put_model(library, "Knight", "knight.stl", "Base/base.stl", id=ID)
    page = client_for(config_dir, library).post("/rescan", data={"next": "/"}).text
    assert "1 model gained the files of its sub-folders: Knight." in page


# --- splitting (SPEC-060) --------------------------------------------------------------------------------------------

def test_splitting_uses_only_the_files_directly_in_the_folder(library, config_dir):
    directory = put_model(library, "Knight", "knight.stl", "Base/base.stl", id=ID)
    assert "/split" not in client_for(config_dir, library).get(f"/models/{ID}").text
    put(directory, "orc.stl")
    page = client_for(config_dir, library).get(f"/models/{ID}/split").text
    assert "base.stl" not in page and "Sub-folders stay where they are" in page
    assert [m.title for m in propose_split(directory).models] == ["knight", "orc"]


# --- SUB-08: importing -------------------------------------------------------------------------------------------------

@pytest.fixture
def source(tmp_path):
    folder = tmp_path / "source" / "Lamp"
    put(folder, "lamp.stl", "images/photo.jpg", "images/raw/photo.jpg", ".git/config", "docs/.DS_Store")
    return folder


COPIED = ["lamp.stl", "images/photo.jpg", "images/raw/photo.jpg"]
PARTS = {"images/photo.jpg": "images", "images/raw/photo.jpg": "images / raw"}


def test_import_of_one_folder(library, source):
    """AC-ADD-13."""
    preview = preview_folder(library, source, category="Home")
    assert names_of(preview.files) == COPIED and preview.skipped_directories == []
    target = import_folder(library, source, category="Home")
    assert names_of(model_files(target)) == COPIED and parts_of(target) == PARTS
    assert not (target / ".git").exists() and not (target / "docs").exists()


def test_import_from_the_list(library, source):
    """AC-ADD-13."""
    preview = preview_bulk(library, source.parent)
    assert [c.files for c in preview.candidates] == [3]
    BulkJob(library, preview.candidates, "auto-adopted").run()
    assert names_of(model_files(library / "Lamp")) == COPIED and parts_of(library / "Lamp") == PARTS


def test_import_of_a_group(library, tmp_path):
    source = tmp_path / "Set"
    put(source, "all.3mf", "Core/core.stl", "Core/Large/core.stl", "Docs/a.txt")
    members, skipped = find_members(source)
    assert [m.files for m in members] == [2] and skipped == ["Docs"]
    target = import_group(library, source, "Set", None, None, label="x")
    assert names_of(model_files(target / "Core")) == ["core.stl", "Large/core.stl"]
    assert parts_of(target / "Core") == {"Large/core.stl": "Large"}


def test_sub_folders_that_are_models_are_not_imported(library, source):
    make_model(source, "Shade")
    assert preview_folder(library, source).skipped_directories == ["Shade"]
    assert names_of(model_files(import_folder(library, source))) == COPIED


def test_many_files_do_not_exhaust_the_open_files(library, tmp_path):
    """The files are opened one after another."""
    resource = pytest.importorskip("resource")
    source = tmp_path / "Many"
    put(source, "a.stl", *(f"sub/{i}.stl" for i in range(120)))
    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    resource.setrlimit(resource.RLIMIT_NOFILE, (len(os.listdir("/dev/fd")) + 60, hard))
    try:
        target = import_folder(library, source)
    finally:
        resource.setrlimit(resource.RLIMIT_NOFILE, (soft, hard))
    assert len(model_files(target)) == 121


def test_a_failed_import_leaves_nothing(library, source, unreadable):
    unreadable(source / "images" / "raw" / "photo.jpg")
    with pytest.raises(OSError):
        import_folder(library, source, category="Home")
    assert list(library.iterdir()) == []
