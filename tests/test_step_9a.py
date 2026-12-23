"""Step 9a: OBJ files (SPEC-020 OBJ-01, OBJ-02, OBJ-04 to OBJ-06; AC-1, AC-4 to AC-6).

The 3D view itself (AC-2, AC-3) is checked in a real browser: tests/ui/test_ui_9a.py.
"""

import json
import re
import tomllib
import xml.etree.ElementTree as ET
from html import unescape
from pathlib import Path

import pytest
from conftest import STL_BYTES, make_model
from fastapi.testclient import TestClient
from meshes import obj

from threedbutler.filetypes import (
    FileCategory,
    classify,
    filter_types,
    format_name,
    is_model_file,
    model_types_text,
    type_key,
    type_label,
)
from threedbutler.library import Library, ProblemKind, list_files, scan_library
from threedbutler.preview import (
    group_thumbnail_source,
    is_previewable,
    preview_format,
    thumbnail_source,
)
from threedbutler.settings import Settings, save_settings
from threedbutler.sidecar import read_sidecar
from threedbutler.web.app import create_app

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "src" / "threedbutler" / "web" / "static"
BASE = "http://127.0.0.1:8765"
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"


def put(directory, *names):
    directory.mkdir(parents=True, exist_ok=True)
    for name in names:
        (directory / name).write_bytes(STL_BYTES)
    return directory


# --- registry (OBJ-01, FIL-08) -------------------------------------------------------------------------

@pytest.mark.parametrize("name", ["a.obj", "B.OBJ", "c.Obj"])
def test_obj_is_printable(name):
    assert classify(name) is FileCategory.PRINTABLE
    assert is_model_file(name)


def test_obj_names():
    assert format_name("a.obj") == "Wavefront OBJ"
    assert type_key("a.OBJ") == "obj"
    assert type_label("obj") == "OBJ"


def test_mtl_stays_other_file():
    assert classify("a.mtl") is FileCategory.OTHER


def test_filter_offers_obj_after_the_others():
    """OBJ-04: the display order of OVR-08."""
    assert filter_types()[:4] == [("fcstd", "FCStd"), ("3mf", "3MF"), ("stl", "STL"), ("obj", "OBJ")]


def test_model_types_text():
    """The texts naming the model file types follow the registry (OVR-08, FIX-01 as changed by SPEC-020)."""
    assert model_types_text().startswith("FCStd, 3MF, STL, OBJ")  # later types follow (SPEC-022, SPEC-023)


# --- discovery and problems (AC-1, AC-6) ---------------------------------------------------------------

def test_obj_only_folder_is_adopted(library):
    """AC-1."""
    shelf = put(library / "Home" / "Shelf", "shelf.obj")
    lib = Library(library)
    report = lib.refresh(adopt=True)
    assert len(report.adopted) == 1
    assert read_sidecar(shelf).title == "Shelf"
    assert [m.record.title for m in lib.models] == ["Shelf"]
    assert lib.problems == []


def test_loose_obj_in_root_offers_create(library):
    """AC-6."""
    put(library, "Shelf.obj")
    problem = next(p for p in scan_library(library).problems if p.kind is ProblemKind.LOOSE_FILES)
    assert problem.fix == "create-models"


def test_problem_text_names_obj():
    from threedbutler.library import ProblemKind as Kind
    assert Kind.ONLY_OTHER_FILES.value.startswith("Folder with only other files, no FCStd, 3MF, STL, OBJ")


# --- file type filter (AC-4) ---------------------------------------------------------------------------

def test_filter_by_obj(library):
    make_model(library, "A", files=("a.obj",))
    make_model(library, "B", files=("b.stl",))
    make_model(library, "C", files=("c.obj", "c.3mf"))
    lib = Library(library)
    assert sorted(m.record.title for m in lib.search(file_types=["obj"])) == ["A", "C"]
    assert ("obj", "OBJ", 2) in lib.file_type_counts()


# --- preview and thumbnail order (OBJ-02, OBJ-05, AC-5) -------------------------------------------------

def test_obj_is_previewable():
    assert is_previewable("a.obj") and is_previewable("A.OBJ")
    assert preview_format("a.Obj") == "obj"
    assert not is_previewable("a.mtl")


def source(library, files, **fields):
    directory = make_model(library, "Clip", id=ID, files=files, **fields)
    return thumbnail_source(read_sidecar(directory), list_files(directory))


def test_stl_before_obj(library):
    """AC-5."""
    assert source(library, ("a.obj", "b.stl")).name == "b.stl"


def test_3mf_before_obj(library):
    assert source(library, ("a.obj", "b.3mf")).name == "b.3mf"


def test_first_obj_alphabetically(library):
    assert source(library, ("b.obj", "A.obj", "c.FCStd")).name == "A.obj"


def test_chosen_obj_wins(library):
    assert source(library, ("a.obj", "b.stl"), preview_file="a.obj").name == "a.obj"


def test_group_order_with_obj(library):
    """GRP-14 with OBJ: the group's own files first, then 3MF, STL, OBJ."""
    group = put(library / "Home" / "Slatwall" / "Shelf", "own.obj")
    (group / "3dbutler-group.json").write_text(json.dumps({  # GRP-11 withdrawn (SPEC-048 Q-291): a record
        "schema_version": 1, "id": "9a1e0c6e-0000-4000-8000-000000000901", "title": "Shelf",
        "created_at": "2026-01-01T00:00:00+00:00", "updated_at": "2026-01-01T00:00:00+00:00"}), encoding="utf-8")
    put(group / "Left", "left.stl")
    put(group / "Right", "right.stl")
    lib = Library(library)
    lib.refresh(adopt=True)
    assert group_thumbnail_source(lib.groups[0]).name == "own.obj"
    put(group, "own.stl")
    lib.refresh(adopt=True)
    assert group_thumbnail_source(lib.groups[0]).name == "own.stl"


# --- the details page (OBJ-02) -------------------------------------------------------------------------

@pytest.fixture
def client(config_dir, library):
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url=BASE)


def test_details_page_shows_obj_in_the_viewer(client, library):
    directory = make_model(library, "Shelf", id=ID, files=())
    obj(directory / "shelf.obj")
    text = unescape(client.get(f"/models/{ID}").text)
    assert 'data-format="obj"' in text
    assert 'aria-label="Preview shelf.obj"' in text
    assert client.get(f"/models/{ID}/files/shelf.obj").status_code == 200


def test_texts_name_obj(client, library):
    make_model(library, "Lid", id=ID, files=("lid.FCStd",))
    text = unescape(client.get(f"/models/{ID}").text)
    assert "No 3D preview: this model has no STL, 3MF or OBJ file." in text


def test_automatic_thumbnail_text_names_obj(client, library):
    make_model(library, "Clip", id=ID, files=("a.stl", "b.obj"))
    text = unescape(client.get(f"/models/{ID}").text)
    assert "The thumbnail is chosen automatically: first 3MF, otherwise first STL, otherwise first OBJ" in text


# --- bundled loader and records (OBJ-06) -----------------------------------------------------------------

def test_obj_loader_bundled_from_the_same_three_release():
    loader = STATIC / "vendor" / "three" / "examples" / "jsm" / "loaders" / "OBJLoader.js"
    assert loader.is_file()
    assert "from 'three';" in loader.read_text(encoding="utf-8")  # no other dependency
    assert "const REVISION = '187';" in (STATIC / "vendor" / "three" / "build" / "three.core.js").read_text(
        encoding="utf-8")


def test_viewer_uses_the_obj_loader():
    viewer = (STATIC / "viewer.js").read_text(encoding="utf-8")
    assert 'import { OBJLoader } from "three/addons/loaders/OBJLoader.js";' in viewer
    assert re.search(r'format === "obj"', viewer)


def test_adr_names_the_obj_loader():
    adr = (ROOT / "docs" / "adr" / "ADR-0001-technology-stack.md").read_text(encoding="utf-8")
    assert re.search(r"\| 3D preview \| three\.js with its STL, 3MF and OBJ loaders", adr)


def test_version_and_release_notes():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert tuple(map(int, project["project"]["version"].split("."))) >= (0, 9, 0)
    metainfo = ROOT / "src" / "threedbutler" / "io.github.urskr.threedbutler-app.metainfo.xml"
    assert "0.9.0" in [r.get("version") for r in ET.parse(metainfo).getroot().iter("release")]
