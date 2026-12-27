"""Distribution and test systems (specs/areas/distribution.md): the corrections of Q-478 to Q-483."""

import re
import subprocess
import sys
import tomllib
from pathlib import Path

import platformdirs
import pytest

import threedbutler

ROOT = Path(__file__).parent.parent
CHECK = ROOT / ".github" / "scripts" / "check_tag.py"
WORKFLOW = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))


def job(name: str) -> str:
    match = re.search(rf"\n  {name}:\n(.*?)(?=\n  \w[\w-]*:\n|\Z)", WORKFLOW, re.DOTALL)
    assert match, f"the release workflow has a job {name!r}"
    return match.group(1)


BUILDS = ("macos", "windows", "linux")


@pytest.mark.parametrize("name", BUILDS)
def test_the_applications_are_built_with_the_locked_versions(name):
    """AC-DIS-03, Q-478."""
    steps = job(name)
    export = ("uv export --locked --no-dev --no-emit-project --no-hashes --output-file build/constraints.txt")
    assert export in steps and steps.index(export) < steps.index("briefcase package")
    arguments = PROJECT["tool"]["briefcase"]["app"]["threedbutler-app"]["requirement_installer_args"]
    assert arguments[arguments.index("--constraint") + 1] == "build/constraints.txt"


# --- the tag of the release (APP-10, Q-479) -----------------------------------------------------

def check(tag: str):
    return subprocess.run([sys.executable, str(CHECK), tag], capture_output=True, text=True, check=False, timeout=60)


def test_a_tag_that_fits_the_version():
    assert check(f"v{threedbutler.__version__}").returncode == 0


@pytest.mark.parametrize("tag", ["v0.0.1", threedbutler.__version__, f"v{threedbutler.__version__}.1", ""])
def test_a_tag_that_does_not_fit(tag):
    """AC-DIS-02."""
    result = check(tag)
    assert result.returncode == 1
    assert f'"{tag}"' in result.stdout and f"v{threedbutler.__version__}" in result.stdout


def test_nothing_is_built_if_the_tag_does_not_fit():
    """AC-DIS-02; a trial build (AC-DIS-01) has no tag, but must not be skipped."""
    first = job("version")
    assert "check_tag.py" in first and "if: github.event_name == 'release'" in first
    assert "\n    if:" not in first  # only the step: with a skipped job, those that need it are skipped, too
    for name in BUILDS:
        assert "\n    needs: version\n" in "\n" + job(name)


# --- the window (APP-05, Q-481) ------------------------------------------------------------------

@pytest.mark.parametrize("name", BUILDS)
def test_the_window_is_checked_before_attaching(name):
    """AC-DIS-04."""
    steps = job(name)
    assert steps.index("smoke_test_app.py --window --") < steps.index("gh release upload")


# --- the Python version (XPT-09, Q-482) ------------------------------------------------------------

def test_the_required_python_version_is_the_tested_one():
    tested = (ROOT / ".python-version").read_text(encoding="utf-8").strip()
    assert PROJECT["project"]["requires-python"] == f">={tested}"
    assert PROJECT["tool"]["ruff"]["target-version"] == "py" + tested.replace(".", "")
    assert set(re.findall(r"--python (\S+)", WORKFLOW)) == {tested}


# --- the README (APP-06, Q-483) -------------------------------------------------------------------

def test_the_readme_says_where_the_log_is():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    section = readme.split("## Troubleshooting", 1)[1].split("\n## ", 1)[0]
    for place in ("~/Library/Application Support/3DButler", "%LOCALAPPDATA%\\3DButler", "~/.config/3DButler",
                  "~/.var/app/io.github.urskr.threedbutler-app/config/3DButler"):
        assert place in section
    assert "3dbutler.log" in section and "configuration directory" not in section


def test_the_readme_names_the_place_of_this_system(monkeypatch):
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    place = platformdirs.user_config_dir("3DButler", appauthor=False)
    shown = {"darwin": "~/Library/Application Support/3DButler", "win32": "~/AppData/Local/3DButler"}
    assert Path(place) == Path(shown.get(sys.platform, "~/.config/3DButler")).expanduser()
