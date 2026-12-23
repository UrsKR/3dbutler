"""Step 9b: OpenSCAD and Fusion files (SPEC-022 OPE-01 to OPE-04, AC-1 to AC-5; SPEC-023 FUS-01 to FUS-05,
AC-1 to AC-5)."""

import re
import tomllib
import xml.etree.ElementTree as ET
from html import unescape
from pathlib import Path

import pytest
from conftest import STL_BYTES, make_model
from fastapi.testclient import TestClient
from meshes import f3d, fcstd, png_image

from threedbutler.filetypes import (
    FileCategory,
    classify,
    filter_types,
    format_name,
    model_types_text,
    type_key,
)
from threedbutler.library import Library, ProblemKind, list_files, scan_library
from threedbutler.preview import fusion_picture, is_previewable, picture_source, stored_picture
from threedbutler.renaming import plan_rename
from threedbutler.settings import Settings, save_settings
from threedbutler.sidecar import read_sidecar
from threedbutler.web.app import create_app

ROOT = Path(__file__).resolve().parent.parent
BASE = "http://127.0.0.1:8765"
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
PICTURE = png_image()


def put(directory, *names):
    directory.mkdir(parents=True, exist_ok=True)
    for name in names:
        (directory / name).write_bytes(STL_BYTES)
    return directory


# --- registry (OPE-01, FUS-01, FUS-05) --------------------------------------------------------------------

@pytest.mark.parametrize(("name", "label", "key"), [
    ("box.scad", "OpenSCAD source", "scad"),
    ("Box.SCAD", "OpenSCAD source", "scad"),
    ("box.f3d", "Autodesk Fusion archive", "f3d"),
    ("box.F3D", "Autodesk Fusion archive", "f3d"),
    ("box.f3z", "Autodesk Fusion archive with references", "f3z"),
])
def test_cad_types(name, label, key):
    assert classify(name) is FileCategory.CAD
    assert format_name(name) == label
    assert type_key(name) == key
    assert not is_previewable(name)


def test_filter_order():
    """OPE-04, FUS-03: added after the earlier types."""
    assert filter_types()[:7] == [("fcstd", "FCStd"), ("3mf", "3MF"), ("stl", "STL"), ("obj", "OBJ"),
                                  ("scad", "SCAD"), ("f3d", "F3D"), ("f3z", "F3Z")]
    # step 14 (SPEC-021, SPEC-025) adds STEP and G-code after them
    assert model_types_text() == "FCStd, 3MF, STL, OBJ, SCAD, F3D, F3Z, STEP or G-code"


def test_filter_by_new_types(library):
    make_model(library, "A", files=("a.scad",))
    make_model(library, "B", files=("b.f3d", "b.stl"))
    make_model(library, "C", files=("c.f3z",))
    lib = Library(library)
    assert [m.record.title for m in lib.search(file_types=["scad"])] == ["A"]
    assert [m.record.title for m in lib.search(file_types=["f3d"])] == ["B"]
    assert [m.record.title for m in lib.search(file_types=["f3z"])] == ["C"]


# --- discovery (OPE AC-1, FUS AC-1, FUS AC-5) ---------------------------------------------------------------

@pytest.mark.parametrize("name", ["box.scad", "box.f3d", "box.f3z"])
def test_folder_with_only_a_new_cad_file_is_adopted(library, name):
    box = put(library / "Home" / "Box", name)
    lib = Library(library)
    assert len(lib.refresh(adopt=True).adopted) == 1
    assert read_sidecar(box).title == "Box"
    assert lib.problems == []


def test_loose_scad_in_root_offers_create(library):
    put(library, "Clamp.scad")
    problem = next(p for p in scan_library(library).problems if p.kind is ProblemKind.LOOSE_FILES)
    assert problem.fix == "create-models"


@pytest.mark.parametrize("name", ["box.scad", "box.f3d"])
def test_rename_warns_for_cad_files(library, name):
    """OPE AC-5 (LIB-14a), FUS-01."""
    model = make_model(library, "Box", files=(name,))
    assert plan_rename(model, read_sidecar(model), "Big Box").cad_affected


# --- the Fusion picture (FUS-04, AC-4) ----------------------------------------------------------------------

def test_fusion_picture_is_read(tmp_path):
    assert fusion_picture(f3d(tmp_path / "a.f3d", PICTURE)) == PICTURE
    assert fusion_picture(f3d(tmp_path / "b.f3d", PICTURE, folder="Other name")) == PICTURE
    assert fusion_picture(f3d(tmp_path / "c.f3d")) is None


@pytest.mark.parametrize("content", [b"not a zip file", b""])
def test_broken_fusion_files_have_no_picture(tmp_path, content):
    path = tmp_path / "a.f3d"
    path.write_bytes(content)
    assert fusion_picture(path) is None


def test_fusion_picture_must_be_a_small_png(tmp_path):
    assert fusion_picture(f3d(tmp_path / "a.f3d", b"GIF89a")) is None
    assert fusion_picture(f3d(tmp_path / "b.f3d", PICTURE + b"\0" * (2 * 1024 * 1024))) is None


def test_stored_picture_by_type(tmp_path):
    assert stored_picture(fcstd(tmp_path / "a.FCStd", PICTURE)) == PICTURE
    assert stored_picture(f3d(tmp_path / "b.f3d", PICTURE)) == PICTURE
    assert stored_picture(f3d(tmp_path / "c.f3z", PICTURE)) is None  # FUS-05: no picture for F3Z


def model_dir(library, *names):
    directory = make_model(library, "Box", id=ID, files=())
    for name in names:
        if name.lower().endswith(".fcstd"):
            fcstd(directory / name, PICTURE)
        elif name.lower().endswith((".f3d", ".f3z")):
            f3d(directory / name, PICTURE)
        else:
            (directory / name).write_bytes(STL_BYTES)
    return directory


def test_source_fusion_alone(library):
    directory = model_dir(library, "box.f3d")
    assert picture_source(directory, list_files(directory)).name == "box.f3d"


def test_source_fcstd_before_fusion(library):
    directory = model_dir(library, "z.FCStd", "a.f3d")
    assert picture_source(directory, list_files(directory)).name == "z.FCStd"


def test_source_never_with_printable_files(library):
    directory = model_dir(library, "box.f3d", "box.stl")
    assert picture_source(directory, list_files(directory)) is None


def test_source_never_f3z(library):
    directory = model_dir(library, "box.f3z")
    assert picture_source(directory, list_files(directory)) is None


@pytest.fixture
def client(config_dir, library):
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url=BASE)


def card(page):
    return re.search(rf'data-model-id="{ID}".*?</article>', page, re.DOTALL).group(0)


def test_overview_card_shows_fusion_picture(client, library):
    """AC-4."""
    model_dir(library, "box.f3d")
    url = re.search(rf'src="(/models/{ID}/picture/box\.f3d\?v=[0-9a-f]{{32}})"', client.get("/").text).group(1)
    response = client.get(url)
    assert response.status_code == 200 and response.content == PICTURE
    assert response.headers["content-type"] == "image/png"


def test_details_page_shows_fusion_picture(client, library):
    model_dir(library, "box.f3d")
    view = unescape(client.get(f"/models/{ID}").text)
    assert f'src="/models/{ID}/picture/box.f3d?v=' in view
    assert "Picture saved by Fusion" in view and "Picture saved by FreeCAD" not in view


def test_printable_file_wins_over_fusion_picture(client, library):
    model_dir(library, "box.f3d", "box.stl")
    assert f"/models/{ID}/picture/" not in card(client.get("/").text)


def test_picture_address_is_guarded(client, library):
    model_dir(library, "box.f3d", "box.f3z", "box.scad")
    assert client.get(f"/models/{ID}/picture/box.f3z").status_code == 404
    assert client.get(f"/models/{ID}/picture/box.scad").status_code == 404
    assert client.get(f"/models/{ID}/picture/missing.f3d").status_code == 404
    assert client.get(f"/models/{ID}/picture/box.f3d").status_code == 200


# --- placeholder and opening (OPE-02, OPE-03, FUS-02; OPE AC-2, AC-3, FUS AC-2, AC-5) -----------------------

@pytest.mark.parametrize("name", ["box.scad", "box.f3z"])
def test_placeholder(client, library, name):
    model_dir(library, name)
    page = card(client.get("/").text)
    assert "placeholder" in page and "data-thumb-source" not in page and "/picture/" not in page
    view = unescape(client.get(f"/models/{ID}").text)
    assert "No 3D preview: this model has no STL, 3MF or OBJ file." in view


class FakeOpener:
    def __init__(self):
        self.calls = []

    def open(self, path):
        self.calls.append(("open", path))

    def reveal(self, path):
        self.calls.append(("reveal", path))


@pytest.mark.parametrize("name", ["box.scad", "box.f3d", "box.f3z"])
def test_open_in_default_application(config_dir, library, name):
    opener = FakeOpener()
    save_settings(config_dir, Settings(library))
    client = TestClient(create_app(config_dir, cache_dir=config_dir / "cache", opener=opener), base_url=BASE)
    directory = model_dir(library, name)
    assert f'aria-label="Open {name}"' in client.get(f"/models/{ID}").text
    client.post(f"/models/{ID}/file-action", data={"action": "open", "name": name}, follow_redirects=False)
    assert opener.calls == [("open", directory / name)]


# --- version -------------------------------------------------------------------------------------------------

def test_version_and_release_notes():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert tuple(map(int, project["project"]["version"].split("."))) >= (0, 9, 1)
    metainfo = ROOT / "src" / "threedbutler" / "io.github.urskr.threedbutler-app.metainfo.xml"
    assert "0.9.1" in [r.get("version") for r in ET.parse(metainfo).getroot().iter("release")]
