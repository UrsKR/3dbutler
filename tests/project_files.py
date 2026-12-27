"""The files of the project that tests of the distribution read (specs/areas/distribution.md)."""

import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
METAINFO = ROOT / "src" / "threedbutler" / "io.github.urskr.threedbutler-app.metainfo.xml"
WORKFLOW = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")


def pyproject() -> dict:
    return tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))


def briefcase_app() -> dict:
    """What Briefcase, which builds the applications, is told about 3D Butler."""
    return pyproject()["tool"]["briefcase"]["app"]["threedbutler-app"]


def flatpak_config() -> dict:
    return briefcase_app()["linux"]["flatpak"]


def job(name: str) -> str:
    """One job of the workflow that builds the applications."""
    match = re.search(rf"\n  {name}:\n(.*?)(?=\n  \w[\w-]*:\n|\Z)", WORKFLOW, re.DOTALL)
    assert match, f"the release workflow has a job {name!r}"
    return match.group(1)
