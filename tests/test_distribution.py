"""The package, the README and the version (specs/areas/distribution.md)."""

import re
import shutil
import subprocess
import sys
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from project_files import METAINFO, ROOT, WORKFLOW, pyproject

import threedbutler
from threedbutler.settings import CONFIG_DIR_ENV, default_config_dir

METAINFO_NAME = "io.github.urskr.threedbutler-app.metainfo.xml"
KRB5_SHA256 = "b46a99a5e56ea8f027e9315dd0a149f37b72257d56c61d415d6293d43674f43d"


# --- the version (NEW-06) -----------------------------------------------------------------------------------

def test_the_version_is_the_newest_in_the_list():
    """The project, the package and the list of changes name the same version (NEW-06)."""
    project = pyproject()
    assert project["project"]["version"] == "1.4.13" == threedbutler.__version__
    releases = [release.get("version") for release in ET.parse(METAINFO).getroot().iter("release")]
    assert releases[:3] == ["1.4.13", "1.4.12", "1.4.11"]


# --- the Python version (XPT-09) ----------------------------------------------------------------------------

def test_the_required_python_version_is_the_tested_one():
    tested = (ROOT / ".python-version").read_text(encoding="utf-8").strip()
    assert pyproject()["project"]["requires-python"] == f">={tested}"
    assert pyproject()["tool"]["ruff"]["target-version"] == "py" + tested.replace(".", "")
    assert set(re.findall(r"--python (\S+)", WORKFLOW)) == {tested}


# --- the package (APP-01, NEW-07, XPT-08) -------------------------------------------------------------------

def test_metainfo_is_part_of_the_package():
    """NEW-07: every way of installing has it (an installation from source contains only src/threedbutler)."""
    assert (ROOT / "src" / "threedbutler" / METAINFO_NAME).is_file()
    assert not (ROOT / "src" / "threedbutler_app" / METAINFO_NAME).exists()
    project = pyproject()
    assert project["tool"]["hatch"]["build"]["targets"]["wheel"]["packages"] == ["src/threedbutler"]


@pytest.mark.skipif(shutil.which("git") is None or not (ROOT / ".git").exists(), reason="needs a git checkout")
def test_no_application_file_is_ignored_by_git():
    """AC-DIS-10 (XPT-08): a pattern `build/` in .gitignore once hid three.js, so that a fresh clone had no 3D view."""
    ignored = subprocess.run(
        ["git", "ls-files", "--others", "--ignored", "--exclude-standard", "src"],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout.splitlines()
    assert [p for p in ignored if "__pycache__" not in p and not p.endswith(".pyc")] == []


# --- what is installed with it (WIN-01, LCH-08) -------------------------------------------------------------

def test_pywebview_is_a_dependency():
    project = pyproject()
    assert any(d.startswith("pywebview") for d in project["project"]["dependencies"])


def test_qt_is_a_dependency_on_linux_only():
    """WIN-01: Qt on Linux, for the command install and the Flatpak, but not on macOS and Windows."""
    dependencies = pyproject()["project"]["dependencies"]
    assert "pywebview[qt]>=6.2.1 ; sys_platform == 'linux'" in dependencies
    assert "pywebview>=6.2.1" in [d.split("#")[0].strip() for d in dependencies]


def test_qt_is_locked_for_linux():
    lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
    names = {package["name"] for package in lock["package"]}
    assert {"pyqt6", "pyqt6-webengine", "qtpy"} <= names


def test_no_tray_dependencies():
    """LCH-08: pystray and Pillow are not needed; PyObjC only on macOS."""
    from importlib.metadata import requires
    names = {r.split(";")[0].split(">")[0].split("=")[0].split("<")[0].strip().lower(): r for r in requires("threedbutler")}
    assert "pystray" not in names and "pillow" not in names
    marker = names["pyobjc-framework-cocoa"].replace("'", '"')
    assert 'sys_platform == "darwin"' in marker


# --- the README (APP-06) ------------------------------------------------------------------------------------

def test_readme_windows_download():
    """APP-06: download, install, the system's warning, start."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    section = readme.split("### Windows", 1)[1].split("\n#", 1)[0]
    assert "3D-Butler-<version>.msi" in section
    assert "Windows protected your PC" in section
    assert "Start menu" in section


def test_readme_windows_window():
    """APP-06: the note on WebView2."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    section = readme.split("### Windows", 1)[1].split("\n#", 1)[0]
    assert "WebView2" in section


def test_readme_linux_download():
    """APP-06."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    section = readme.split("### Linux", 1)[1].split("\n#", 1)[0]
    assert "3D-Butler-<version>-x86_64.flatpak" in section
    assert "flatpak install --user" in section
    assert "applications menu" in section


def test_the_readme_says_where_the_log_is():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    section = readme.split("## Troubleshooting", 1)[1].split("\n## ", 1)[0]
    for place in ("~/Library/Application Support/3DButler", "%LOCALAPPDATA%\\3DButler", "~/.config/3DButler",
                  "~/.var/app/io.github.urskr.threedbutler-app/config/3DButler"):
        assert place in section
    assert "3dbutler.log" in section and "configuration directory" not in section


def test_the_readme_names_the_place_of_this_system(monkeypatch):
    """The places of the test above are the ones 3D Butler uses."""
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    monkeypatch.delenv(CONFIG_DIR_ENV, raising=False)
    shown = {"darwin": "~/Library/Application Support/3DButler", "win32": "~/AppData/Local/3DButler"}
    assert default_config_dir() == Path(shown.get(sys.platform, "~/.config/3DButler")).expanduser()


# --- records of decisions -----------------------------------------------------------------------------------

def test_adr_names_the_obj_loader():
    adr = (ROOT / "docs" / "adr" / "ADR-0001-technology-stack.md").read_text(encoding="utf-8")
    assert re.search(r"\| 3D preview \| three\.js with its STL, 3MF and OBJ loaders", adr)


def test_adr_records_the_decision():
    adr = (ROOT / "docs" / "adr" / "ADR-0004-own-window.md").read_text(encoding="utf-8")
    assert "pywebview" in adr and "SPEC-039" in adr


def test_spec_records_the_kerberos_source():
    spec = (ROOT / "specs" / "areas" / "distribution.md").read_text(encoding="utf-8")
    assert "1.22.5" in spec and KRB5_SHA256 in spec
