"""Step 9a: OBJ files (SPEC-020 OBJ-01, OBJ-02, OBJ-04 to OBJ-06; AC-1, AC-4 to AC-6).

The 3D view itself (AC-2, AC-3) is checked in a real browser: tests/ui/test_ui_9a.py.
"""

import re
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

from conftest import put

from threedbutler.library import ProblemKind, scan_library

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "src" / "threedbutler" / "web" / "static"


# --- discovery and problems (AC-TYP-03, AC-SRT-21) ---------------------------------------------------------------


def test_loose_obj_in_root_offers_create(library):
    """AC-SRT-21."""
    put(library, "Shelf.obj")
    problem = next(p for p in scan_library(library).problems if p.kind is ProblemKind.LOOSE_FILES)
    assert problem.fix == "create-models"


def test_problem_text_names_obj():
    from threedbutler.library import ProblemKind as Kind
    assert Kind.ONLY_OTHER_FILES.value.startswith("Folder with only other files, no FCStd, 3MF, STL, OBJ")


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
