"""The workflow that builds the applications of a release (specs/areas/distribution.md, APP-01 to APP-10)."""

import re
import subprocess
import sys
import tomllib

import pytest
from project_files import ROOT, WORKFLOW, briefcase_app, job

import threedbutler

METAINFO_NAME = "io.github.urskr.threedbutler-app.metainfo.xml"
CHECK = ROOT / ".github" / "scripts" / "check_tag.py"
BUILDS = ("macos", "windows", "linux")
APP_ID = "io.github.urskr.threedbutler-app"
WORKFLOWS = sorted((ROOT / ".github" / "workflows").glob("*.yml"))


def check(tag: str):
    return subprocess.run([sys.executable, str(CHECK), tag], capture_output=True, text=True, check=False, timeout=60)


# --- what is built and attached (APP-01, APP-02) ------------------------------------------------------------

def test_release_workflow():
    workflow = WORKFLOW
    assert "release:\n    types: [published]" in workflow  # only for releases (APP-02)
    assert "macos-latest" in workflow
    assert "briefcase==0.4.8" in workflow  # pinned (ADR-0003)
    assert "package macOS app -p dmg --adhoc-sign" in workflow
    assert "smoke_test_app.py" in workflow  # APP-05 before attaching
    assert "gh release upload" in workflow
    assert workflow.index("smoke_test_app.py") < workflow.index("gh release upload")


def test_release_workflow_windows_job():
    """APP-01, APP-02, APP-05: built on Windows, checked, attached only for a release."""
    steps = job("windows")
    assert "runs-on: windows-latest" in steps
    assert "briefcase==0.4.8" in steps  # the same pinned version as on macOS (ADR-0003)
    assert "package windows app -p msi --adhoc-sign" in steps
    assert "smoke_test_app.py" in steps
    assert "build/threedbutler-app/windows/app/src/3D Butler.exe" in steps
    assert "--no-browser" in steps
    assert "if: github.event_name == 'release'" in steps
    assert "gh release upload" in steps and "dist/3D-Butler-*.msi" in steps
    assert steps.index("smoke_test_app.py") < steps.index("gh release upload")


def test_release_workflow_linux_job():
    """APP-01, APP-02, APP-05: built on Linux, installed, checked through flatpak run, attached only
    for a release."""
    steps = job("linux")
    assert "runs-on: ubuntu-latest" in steps
    assert "flatpak flatpak-builder" in steps
    assert "briefcase==0.4.8" in steps
    assert "package linux flatpak" in steps
    assert "flatpak install --user" in steps and "dist/*.flatpak" in steps
    assert "smoke_test_app.py" in steps
    assert "flatpak run" in steps and "io.github.urskr.threedbutler-app" in steps
    assert "--env=THREEDBUTLER_CONFIG_DIR" in steps and "--env=THREEDBUTLER_CACHE_DIR" in steps
    assert "TMPDIR" in steps  # the sandbox has its own /tmp
    assert "--no-browser" in steps
    assert "if: github.event_name == 'release'" in steps
    assert "gh release upload" in steps
    assert steps.index("smoke_test_app.py") < steps.index("gh release upload")


@pytest.mark.parametrize("system, suffix", [("macos", "dmg"), ("windows", "msi"), ("linux", "flatpak")])
def test_downloads_named_3d_butler(system, suffix):
    body = job(system)
    assert f'gh release upload "$TAG" dist/3D-Butler-*.{suffix}' in body
    rename = body.index("Name the file 3D-Butler-")
    assert rename < body.index("gh release upload")
    step = body[rename:body.index("\n      - ", rename)]
    assert "if:" not in step  # also in runs started by hand, so that they check the renaming


def test_linux_build_takes_the_metainfo_from_the_package():
    """The Flatpak module still reads Briefcase's copy of the sources; the release job puts the file there
    before Briefcase builds, and the AppStream check reads the package's file."""
    workflow = WORKFLOW
    copy = f"cp src/threedbutler/{METAINFO_NAME} src/threedbutler_app/"
    assert copy in workflow
    assert workflow.index(copy) < workflow.index("briefcase package linux flatpak")
    assert f"appstreamcli validate --no-net src/threedbutler/{METAINFO_NAME}" in workflow


# --- the tag of the release (APP-10) ------------------------------------------------------------------------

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


# --- the locked versions (APP-09) ---------------------------------------------------------------------------

@pytest.mark.parametrize("name", BUILDS)
def test_the_applications_are_built_with_the_locked_versions(name):
    """AC-DIS-03, Q-478."""
    steps = job(name)
    export = ("uv export --locked --no-dev --no-emit-project --no-hashes --output-file build/constraints.txt")
    assert export in steps and steps.index(export) < steps.index("briefcase package")
    arguments = briefcase_app()["requirement_installer_args"]
    # "./": only then does Briefcase make the path absolute, as the sandbox of the Flatpak build needs it
    assert arguments[arguments.index("--constraint") + 1] == "./build/constraints.txt"


def test_release_builds_the_locked_proxy_tools_wheel():
    """ADR-0004: Briefcase installs wheels only; the release workflow builds proxy_tools at the locked version."""
    lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
    (locked,) = [p["version"] for p in lock["package"] if p["name"] == "proxy-tools"]
    workflow = WORKFLOW
    assert workflow.count(f'"proxy_tools=={locked}" -w build/wheels') == 3  # macOS, Windows, Linux
    app = briefcase_app()
    assert app["requirement_installer_args"][:2] == ["--find-links", "./build/wheels"]


# --- the check before attaching (APP-05) --------------------------------------------------------------------

@pytest.mark.parametrize("name", BUILDS)
def test_the_window_is_checked_before_attaching(name):
    """AC-DIS-04."""
    steps = job(name)
    assert steps.index("smoke_test_app.py --window --") < steps.index("gh release upload")


def test_release_checks_the_window_on_windows():
    """APP-05: the built application shows its window before the installer is attached."""
    steps = job("windows")
    (line,) = [entry for entry in steps.splitlines() if "smoke_test_app.py --window" in entry]
    following = steps[steps.index(line):].split("\n      - ", 1)[0]
    assert '"build/threedbutler-app/windows/app/src/3D Butler.exe"' in following
    assert "--no-browser" not in following
    assert steps.index("smoke_test_app.py --window") < steps.index("gh release upload")


def test_release_checks_the_window_on_linux():
    """APP-05: the installed Flatpak shows its window on a virtual display before it is attached."""
    steps = job("linux")
    assert "xvfb" in steps.split("Install Flatpak", 1)[1].split("\n      - ", 1)[0]
    (line,) = [entry for entry in steps.splitlines() if "smoke_test_app.py --window" in entry]
    step = steps[steps.rindex("\n      - ", 0, steps.index(line)):].split("\n      - ", 2)[1]
    assert "xvfb-run" in step
    assert "flatpak run" in step and "io.github.urskr.threedbutler-app" in step
    assert "--no-browser" not in step
    assert "TMPDIR" in step
    assert steps.index("smoke_test_app.py --window") < steps.index("gh release upload")


def test_release_reports_missing_libraries():
    """The report that found Kerberos missing stays: a later Qt may need more."""
    steps = job("linux")
    assert "Report missing libraries" in steps
    assert steps.index("Report missing libraries") < steps.index("smoke_test_app.py --window")


# --- the menu entry and the branch of the Flatpak (APP-03, APP-08) ------------------------------------------

def test_release_checks_the_installed_menu_entry():
    """APP-03: the menu entry of the installed Flatpak, as the desktop's menu reads it, carries the categories
    and is a valid menu entry; checked before the bundle is attached."""
    steps = job("linux")
    assert "desktop-file-utils" in steps.split("Install Flatpak", 1)[1].split("\n      - ", 1)[0]
    step = steps.split("- name: Check the menu entry", 1)[1].split("\n      - ", 1)[0]
    assert ".local/share/flatpak/exports/share/applications/io.github.urskr.threedbutler-app.desktop" in step
    assert "grep -qx 'Categories=Graphics;Viewer;Engineering;'" in step
    assert "desktop-file-validate" in step
    assert steps.index("flatpak install --user") < steps.index("Check the menu entry") < steps.index("gh release upload")


def test_flatpak_is_bundled_from_one_fixed_branch():
    """Briefcase uses the version as the branch; the workflow moves its build to the branch `stable` and bundles
    it from there, replacing Briefcase's file, before the bundle is installed and checked."""
    steps = job("linux")
    step = steps.split("- name: Bundle the application on the branch stable", 1)[1].split("\n      - ", 1)[0]
    assert "working-directory: build/threedbutler-app/linux/flatpak" in step
    assert f"--src-ref=app/{APP_ID}/x86_64/$VERSION repo app/{APP_ID}/x86_64/stable" in step
    assert "flatpak build-commit-from" in step
    assert "flatpak build-bundle --runtime-repo=https://flathub.org/repo/flathub.flatpakrepo repo" in step
    assert f"{APP_ID} stable" in step
    assert steps.index("package linux flatpak") < steps.index("Bundle the application on the branch stable")
    assert steps.index("Bundle the application on the branch stable") < steps.index("flatpak install --user")


def test_release_checks_the_installed_branch():
    steps = job("linux")
    step = steps.split("- name: Check the menu entry", 1)[1].split("\n      - ", 1)[0]
    assert f"flatpak info --user {APP_ID}//stable" in step


# --- the names that GitHub shows ----------------------------------------------------------------------------

@pytest.mark.parametrize("workflow", WORKFLOWS, ids=lambda p: p.name)
def test_no_step_numbers_in_names(workflow):
    """The names are public; the steps of the roadmap, such as "(8d)", are internal planning."""
    names = re.findall(r"^\s*(?:- )?name:\s*(.+)$", workflow.read_text(encoding="utf-8"), re.MULTILINE)
    assert names
    for name in names:
        assert not re.search(r"\b\d+[a-z]?\b\)|\(\s*\d+[a-z]\s*\)|\bstep \d", name, re.IGNORECASE), name
