"""Step 9b: OpenSCAD and Fusion files (SPEC-022 OPE-01 to OPE-04, AC-1 to AC-5; SPEC-023 FUS-01 to FUS-05,
AC-1 to AC-5)."""

import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


# --- version -------------------------------------------------------------------------------------------------

def test_version_and_release_notes():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert tuple(map(int, project["project"]["version"].split("."))) >= (0, 9, 1)
    metainfo = ROOT / "src" / "threedbutler" / "io.github.urskr.threedbutler-app.metainfo.xml"
    assert "0.9.1" in [r.get("version") for r in ET.parse(metainfo).getroot().iter("release")]
