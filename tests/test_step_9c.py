"""Step 9c: version and release notes."""

import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


# --- version -------------------------------------------------------------------------------------------------

def test_version_and_release_notes():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert tuple(map(int, project["project"]["version"].split("."))) >= (0, 9, 2)
    metainfo = ROOT / "src" / "threedbutler" / "io.github.urskr.threedbutler-app.metainfo.xml"
    assert "0.9.2" in [r.get("version") for r in ET.parse(metainfo).getroot().iter("release")]
