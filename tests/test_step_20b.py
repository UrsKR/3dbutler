"""Step 20b: files in a model's sub-folders (SPEC-059 SUB-01 to SUB-09, AC-1 to AC-9)."""

import json
import os
import re

import pytest
from conftest import SIDECAR, STL_BYTES, make_model
from fastapi.testclient import TestClient

from threedbutler import library as library_module
from threedbutler.bulk_import import BulkJob, preview_bulk
from threedbutler.deleting import delete_file
from threedbutler.folder_import import import_folder, preview_folder
from threedbutler.group_import import import_group, preview_group
from threedbutler.ignoring import ignore_files
from threedbutler.library import Library, model_files, scan_library
from threedbutler.parts import shown_part_names
from threedbutler.preview import group_thumbnail_source, thumbnail_source
from threedbutler.renaming import apply_rename, plan_rename
from threedbutler.settings import Settings, save_settings
from threedbutler.sidecar import read_sidecar, write_sidecar
from threedbutler.splitting import propose_split
from threedbutler.tidying import plan_tidy, tidy_names
from threedbutler.web.app import create_app

ID = "7f0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e20"
OLD = "2026-01-01T00:00:00+00:00"


def put(folder, *names):
    for name in names:
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(STL_BYTES)


def model(library, rel, *names, **fields):
    directory = make_model(library, rel, files=(), **fields)
    put(directory, *names)
    return directory


def parts(directory):
    return {name: info.get("part_name") for name, info in read_sidecar(directory).file_info.items()}


def names(files):
    return [f.name for f in files]


def client(config_dir, library):
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir), base_url="http://127.0.0.1:8765")


# --- SUB-01: which files belong to a model --------------------------------------------------------------

def test_files_at_any_depth(library):
    directory = model(library, "Knight", "knight.stl", "Base/b.stl", "Base/Large/a.stl", "images/x.png",
                      ".hidden/h.stl", "Base/.DS_Store")
    assert names(model_files(directory)) == ["knight.stl", "Base/b.stl", "Base/Large/a.stl", "images/x.png"]
    assert names(Library(library).models[0].files) == names(model_files(directory))


def test_folders_with_their_own_record_are_left_out(library):
    directory = model(library, "Knight", "knight.stl")
    model(library, "Knight/Inner", "i.stl", "deep/d.stl")
    put(directory, "Set/s.stl")
    (directory / "Set" / "3dbutler-group.json").write_text(json.dumps({"id": "g", "title": "Set"}), encoding="utf-8")
    assert names(model_files(directory)) == ["knight.stl"]
    assert [q.path for q in scan_library(library).questions] == [directory]  # SPEC-050 U3


def test_ignored_files_in_sub_folders(library):
    directory = model(library, "Knight", "knight.stl", "Base/a.stl", "Base/b.stl")
    ignore_files(directory / "Base", ["b.stl"])
    assert names(model_files(directory)) == ["knight.stl", "Base/a.stl"]


def test_a_group_has_only_its_own_files(library):
    group = library / "Set"
    model(library, "Set/Part", "a.stl", "Large/b.stl")
    put(group, "all.3mf")
    (group / "3dbutler-group.json").write_text(json.dumps({"id": "g", "title": "Set"}), encoding="utf-8")
    entry = Library(library).groups[0]
    assert names(entry.files) == ["all.3mf"]
    assert names(entry.member_files) == ["Part/a.stl", "Part/Large/b.stl"]


# --- SUB-03, SUB-09: part names and existing libraries ----------------------------------------------------

def test_adoption_sets_the_part_names(library):
    """SUB-03, Q-330."""
    put(library / "Lamp", "lamp.stl", "images/a.png", "images/raw/b.png")
    report = Library(library).refresh(adopt=True)
    assert parts(library / "Lamp") == {"images/a.png": "images", "images/raw/b.png": "images / raw"}
    assert len(report.adopted) == 1 and report.gained == []


def test_existing_model_gains_the_files_of_a_sub_folder(library):
    """AC-8, AC-7."""
    directory = model(library, "Knight", "knight.stl", "Base/base.stl", updated_at=OLD,
                      file_info={"knight.stl": {"part_name": "body"}})
    index = Library(library)
    assert index.problems == [] and "Base/base.stl" not in parts(directory)  # reading writes nothing (LIB-12)
    report = index.refresh(adopt=True)
    assert report.gained == ["Knight"] and report.anything
    assert parts(directory) == {"knight.stl": "body", "Base/base.stl": "Base"}
    assert read_sidecar(directory).updated_at == OLD
    assert index.models[0].record.file_info["Base/base.stl"] == {"part_name": "Base"}
    before = (directory / SIDECAR).read_bytes()
    assert not index.refresh(adopt=True).anything and (directory / SIDECAR).read_bytes() == before


def test_only_model_files_count_as_gained(library):
    model(library, "Lamp", "lamp.stl", "images/a.png")
    index = Library(library)
    assert index.refresh(adopt=True).gained == []
    assert parts(library / "Lamp") == {"images/a.png": "images"}


def test_part_names_are_never_overwritten_and_other_entries_kept(library):
    directory = model(library, "Knight", "knight.stl", "Base/a.stl", "Base/b.stl",
                      file_info={"Base/a.stl": {"part_name": "round"}, "Base/b.stl": {"note": 1}})
    Library(library).refresh(adopt=True)
    info = read_sidecar(directory).file_info
    assert info["Base/a.stl"] == {"part_name": "round"} and info["Base/b.stl"] == {"note": 1, "part_name": "Base"}


def test_a_record_that_cannot_be_written_is_not_reported(library, monkeypatch):
    model(library, "Knight", "knight.stl", "Base/base.stl")
    index = Library(library)
    monkeypatch.setattr(library_module, "write_sidecar", lambda *a: (_ for _ in ()).throw(OSError(30, "Read-only")))
    assert index.refresh(adopt=True).gained == []


def test_changing_and_clearing_a_part_name(library, config_dir):
    """AC-2, SUB-03: a cleared name is not filled in again."""
    directory = model(library, "Knight", "knight.stl", "Base/a.stl", "Base/b.stl", id=ID)
    web = client(config_dir, library)
    web.post("/rescan", data={"next": "/"})
    page = web.get(f"/models/{ID}/edit").text
    stamp = re.search(r'name="fingerprint" value="([^"]+)"', page).group(1)
    data = {"fingerprint": stamp, "title": "Knight", "part_file": ["knight.stl", "Base/a.stl", "Base/b.stl"],
            "part_name": ["", "", "Print this"]}
    assert web.post(f"/models/{ID}/edit", data=data, follow_redirects=False).status_code == 303
    web.post("/rescan", data={"next": "/"})
    assert parts(directory) == {"Base/a.stl": "", "Base/b.stl": "Print this"}
    assert "Orphaned" not in web.get(f"/models/{ID}").text


def test_sub_folder_files_may_share_a_part_name(library, config_dir):
    """AC-3, SUB-04: but files directly in the folder may not (PRT-09)."""
    model(library, "Knight", "a.stl", "b.stl", "Base/a.stl", "Base/b.stl", id=ID)
    web = client(config_dir, library)
    files = ["a.stl", "b.stl", "Base/a.stl", "Base/b.stl"]

    def save(*typed):
        stamp = re.search(r'name="fingerprint" value="([^"]+)"', web.get(f"/models/{ID}/edit").text).group(1)
        return web.post(f"/models/{ID}/edit", follow_redirects=False, data={
            "fingerprint": stamp, "title": "Knight", "part_file": files, "part_name": list(typed)}).status_code

    assert save("Base", "arm", "Base", "Base") == 303
    assert save("arm", "arm", "Base", "Base") == 400


# --- SUB-05: when part names replace file names -------------------------------------------------------------

def test_part_names_replace_file_names_only_when_unique(library):
    info = {"STL/d.stl": {"part_name": "STL"}, "Supported/d.stl": {"part_name": "Supported"}}
    directory = model(library, "Dragon", "STL/d.stl", "Supported/d.stl", file_info=info)
    assert shown_part_names(model_files(directory), info) == {"STL/d.stl": "STL", "Supported/d.stl": "Supported"}
    put(directory, "Supported/e.stl")
    info["Supported/e.stl"] = {"part_name": "supported"}
    assert shown_part_names(model_files(directory), info) == {}


# --- SUB-06: renaming, tidying, single-part --------------------------------------------------------------------

def test_renaming_leaves_sub_folders(library):
    """AC-4."""
    directory = model(library, "Knight", "knight.stl", "Supported/knight.stl", preview_file="Supported/knight.stl",
                      file_info={"Supported/knight.stl": {"part_name": "Supported"}})
    record = read_sidecar(directory)
    target = apply_rename(plan_rename(directory, record, "Paladin"), record)
    assert names(model_files(target)) == ["Paladin.stl", "Supported/knight.stl"]
    assert parts(target) == {"Supported/knight.stl": "Supported"}
    assert read_sidecar(target).preview_file == "Supported/knight.stl"


def test_tidying_leaves_sub_folders(library):
    directory = model(library, "Knight", "part one.stl", "Supported/x.stl")
    record = read_sidecar(directory)
    assert tidy_names(directory, record) == {"part one.stl": "Knight.stl"}
    assert [f.old for f in plan_tidy(directory, record).files] == ["part one.stl"]


def test_parts_are_shown_though_every_type_occurs_once(library, config_dir):
    """AC-9."""
    model(library, "Box", "box.3mf", "Lid/lid.stl", id=ID, file_info={"Lid/lid.stl": {"part_name": "Lid"}})
    web = client(config_dir, library)
    page = web.get(f"/models/{ID}").text
    assert '<td><span title="Lid/lid.stl">lid.stl</span></td><td>Lid</td>' in page
    edit = web.get(f"/models/{ID}/edit").text
    assert 'value="Lid"' in edit and "files in sub-folders keep their names" in edit.lower()


# --- SUB-02, SUB-07: pages, filter, thumbnail --------------------------------------------------------------------

def test_page_shows_and_serves_the_files(library, config_dir):
    """AC-1, SUB-02."""
    directory = model(library, "Knight", "knight.stl", "Base/a b.stl", "docs/info.txt", id=ID)
    web = client(config_dir, library)
    page = web.get(f"/models/{ID}").text
    assert page.index("knight.stl</td>") < page.index("Base/a b.stl</td>")
    assert "?preview=Base/a%20b.stl" in page
    assert web.get(f"/models/{ID}/files/Base/a%20b.stl").content == STL_BYTES
    assert 'data-src="/models/' + ID + '/files/Base/a%20b.stl"' in web.get(f"/models/{ID}?preview=Base/a%20b.stl").text
    for bad in ("Base/none.stl", "../Knight/knight.stl", "Base/%2e%2e/knight.stl", "%2e%2e/Knight/knight.stl"):
        assert web.get(f"/models/{ID}/files/{bad}").status_code == 404
    web.post(f"/models/{ID}/thumbnail-file", data={"name": "Base/a b.stl"})
    assert read_sidecar(directory).preview_file == "Base/a b.stl"


def test_folder_is_left_out_of_the_name_while_the_part_repeats_it(library, config_dir):
    """AC-10, SUB-02."""
    directory = model(library, "Knight", "a.stl", "Base/Large/b.stl", id=ID,
                      file_info={"Base/Large/b.stl": {"part_name": "Base / Large"}})
    web = client(config_dir, library)
    short = '<span title="Base/Large/b.stl">b.stl</span></td><td>Base / Large</td>'
    label = '<span class="viewer-name" title="Base/Large/b.stl">'
    page = web.get(f"/models/{ID}?preview=Base/Large/b.stl").text
    assert short in page and label + "b.stl</span>" in page
    assert short in web.get(f"/models/{ID}?group=part").text
    assert "<td>Base/Large/b.stl<" in web.get(f"/models/{ID}/edit").text
    for part in ("Foot", ""):
        record = read_sidecar(directory)
        record.file_info["Base/Large/b.stl"]["part_name"] = part
        write_sidecar(directory, record)
        page = client(config_dir, library).get(f"/models/{ID}?preview=Base/Large/b.stl").text
        assert "<td>Base/Large/b.stl</td>" in page and label + "Base/Large/b.stl</span>" in page


def test_nested_folders_have_a_text_per_case(library, config_dir):
    """SPEC-004 D-16."""
    put(library / "Box", "box.stl")
    put(library / "Box" / "Lid", "lid.stl")
    model(library, "Box/Knight", "knight.stl")  # with a record, the folder is not asked about (SPEC-050)
    broken = library / "Broken"
    put(broken, "b.stl")
    (broken / "3dbutler.json").write_text("{", encoding="utf-8")
    model(library, "Broken/Inner", "i.stl")
    page = client(config_dir, library).get("/").text
    for text in ("Not adopted: has model files of its own and models in its sub-folders",
                 "Not adopted: inside a folder that has model files of its own",
                 "Not shown: a model inside another model"):
        assert f"<h3>{text} · 1</h3>" in page


def test_opening_a_file_in_a_sub_folder(library, config_dir):
    opened = []

    class Opener:
        def open(self, path):
            opened.append(path)

        reveal = open

    directory = model(library, "Knight", "knight.stl", "Base/a.stl", id=ID)
    save_settings(config_dir, Settings(library))
    web = TestClient(create_app(config_dir, opener=Opener()), base_url="http://127.0.0.1:8765")
    web.post(f"/models/{ID}/file-action", data={"action": "open", "name": "Base/a.stl"})
    assert opened == [directory / "Base" / "a.stl"]


def test_filter_and_thumbnail(library):
    """AC-5, SUB-07: files directly in the model folder come first, whatever their type."""
    directory = model(library, "Dragon", "dragon.stl", "A/plate.3mf", "A/a.png")
    index = Library(library)
    assert [m.title for m in index.search(file_types=["3mf"])] == ["Dragon"]
    record = read_sidecar(directory)
    assert thumbnail_source(record, model_files(directory)).name == "dragon.stl"
    (directory / "dragon.stl").unlink()
    assert thumbnail_source(record, model_files(directory)).name == "A/plate.3mf"


def test_group_thumbnail_follows_the_member_order(library):
    model(library, "Set/A", "z.stl", "Sub/a.stl")
    model(library, "Set/B", "b.stl")
    (library / "Set" / "3dbutler-group.json").write_text(json.dumps({"id": "g", "title": "Set"}), encoding="utf-8")
    assert group_thumbnail_source(Library(library).groups[0]).name == "A/z.stl"


def test_rescan_report_names_the_models(library, config_dir):
    model(library, "Knight", "knight.stl", "Base/base.stl", id=ID)
    page = client(config_dir, library).post("/rescan", data={"next": "/"}).text
    assert "1 model gained the files of its sub-folders: Knight." in page


# --- deleting (SPEC-029 TRS-01) --------------------------------------------------------------------------------

def test_deleting_a_file_in_a_sub_folder(library):
    directory = model(library, "Knight", "knight.stl", "Base/Deep/a.stl", "Base/b.stl",
                      file_info={"Base/Deep/a.stl": {"part_name": "Base / Deep"}})
    delete_file(directory, "Base/Deep/a.stl")
    assert not (directory / "Base" / "Deep").exists() and (directory / "Base" / "b.stl").is_file()  # LIB-19
    assert parts(directory) == {}


# --- splitting (SPEC-060) --------------------------------------------------------------------------------------------

def test_splitting_uses_only_the_files_directly_in_the_folder(library, config_dir):
    directory = model(library, "Knight", "knight.stl", "Base/base.stl", id=ID)
    assert "/split" not in client(config_dir, library).get(f"/models/{ID}").text
    put(directory, "orc.stl")
    page = client(config_dir, library).get(f"/models/{ID}/split").text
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
    """AC-6."""
    preview = preview_folder(library, source, category="Home")
    assert names(preview.files) == COPIED and preview.skipped_directories == []
    target = import_folder(library, source, category="Home")
    assert names(model_files(target)) == COPIED and parts(target) == PARTS
    assert not (target / ".git").exists() and not (target / "docs").exists()


def test_import_from_the_list(library, source):
    """AC-6."""
    preview = preview_bulk(library, source.parent)
    assert [c.files for c in preview.candidates] == [3]
    BulkJob(library, preview.candidates, "auto-adopted").run()
    assert names(model_files(library / "Lamp")) == COPIED and parts(library / "Lamp") == PARTS


def test_import_of_a_group(library, tmp_path):
    source = tmp_path / "Set"
    put(source, "all.3mf", "Core/core.stl", "Core/Large/core.stl", "Docs/a.txt")
    preview = preview_group(library, source)
    assert [m.files for m in preview.members] == [2] and preview.skipped_directories == ["Docs"]
    target = import_group(library, source, "Set", None, None, label="x")
    assert names(model_files(target / "Core")) == ["core.stl", "Large/core.stl"]
    assert parts(target / "Core") == {"Large/core.stl": "Large"}


def test_sub_folders_that_are_models_are_not_imported(library, source):
    make_model(source, "Shade")
    assert preview_folder(library, source).skipped_directories == ["Shade"]
    assert names(model_files(import_folder(library, source))) == COPIED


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
