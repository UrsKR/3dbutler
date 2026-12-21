"""The current version (Q-219: a new version when the application changed since the last release)."""

import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

import threedbutler

ROOT = Path(__file__).resolve().parent.parent


def test_version_after_1_0_0():
    """1.0.0 is released (user, 2026-12-21); the rename button below the table (SPEC-001 D-1) changes the
    application, so 1.0.1 (not yet released)."""
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert project["project"]["version"] == "1.0.1" == threedbutler.__version__
    metainfo = ROOT / "src" / "threedbutler_app" / "io.github.urskr.threedbutler-app.metainfo.xml"
    assert next(ET.parse(metainfo).getroot().iter("release")).get("version") == "1.0.1"
