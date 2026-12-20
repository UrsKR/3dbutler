"""Step 10c: the own window on Linux with Qt, in the Flatpak and for the command install (SPEC-039 decisions
for 10c; WIN-01, WIN-11; Q-220 to Q-223)."""

import re
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def project() -> dict:
    return tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))


def flatpak_config() -> dict:
    return project()["tool"]["briefcase"]["app"]["threedbutler-app"]["linux"]["flatpak"]


def linux_job() -> str:
    workflow = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    match = re.search(r"\n  linux:\n(.*?)(?=\n  \w[\w-]*:\n|\Z)", workflow, re.DOTALL)
    assert match
    return match.group(1)


def test_qt_is_a_dependency_on_linux_only():
    """Q-220, Q-222: Qt on Linux, for the command install and the Flatpak; macOS and Windows unchanged."""
    dependencies = project()["project"]["dependencies"]
    assert "pywebview[qt]>=6.2.1 ; sys_platform == 'linux'" in dependencies
    assert "pywebview>=6.2.1" in [d.split("#")[0].strip() for d in dependencies]


def test_qt_is_locked_for_linux():
    lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
    names = {package["name"] for package in lock["package"]}
    assert {"pyqt6", "pyqt6-webengine", "qtpy"} <= names


def test_flatpak_may_show_a_window():
    """Q-221: display (Wayland, X11 as fall-back), IPC and GPU; no sound, no session bus; files and
    network as in 8f."""
    finish = flatpak_config()["finish_arg"]
    for given in ("socket=wayland", "socket=fallback-x11", "share=ipc", "device=dri"):
        assert finish[given] is True, given
    for removed in ("socket=x11", "socket=pulseaudio", "socket=session-bus"):
        assert finish[removed] is False, removed
    assert finish["filesystem=host"] is True
    assert finish.get("share=network", True) is True


def test_release_checks_the_window_on_linux():
    """Q-217 as on Windows: the installed Flatpak shows its window on a virtual display before it is attached."""
    job = linux_job()
    assert "xvfb" in job.split("Install Flatpak", 1)[1].split("\n      - ", 1)[0]
    (line,) = [entry for entry in job.splitlines() if "smoke_test_app.py --window" in entry]
    step = job[job.rindex("\n      - ", 0, job.index(line)):].split("\n      - ", 2)[1]
    assert "xvfb-run" in step
    assert "flatpak run" in step and "io.github.urskr.threedbutler-app" in step
    assert "--no-browser" not in step
    assert "TMPDIR" in step
    assert job.index("smoke_test_app.py --window") < job.index("gh release upload")


def test_readme_linux_window():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    download = readme.split("## Downloading the application (Linux)", 1)[1].split("\n## ", 1)[0]
    assert "its own window" in download
    assert "Closing the window stops 3D Butler" in download
    install = readme.split("## Installing", 1)[1].split("\n## ", 1)[0]
    assert "Qt" in install
    assert "libxcb-cursor0" in install and "libnss3" in install


def test_version_and_release_notes():
    """Q-219: a new version, because the dependencies on Linux changed."""
    assert tuple(int(part) for part in project()["project"]["version"].split(".")) >= (0, 10, 2)
    metainfo = ROOT / "src" / "threedbutler_app" / "io.github.urskr.threedbutler-app.metainfo.xml"
    assert "0.10.2" in [release.get("version") for release in ET.parse(metainfo).getroot().iter("release")]


# --- Q-224: Kerberos, which Qt needs and the Flatpak runtime lacks (second release run, 2026-12-20) --------

KRB5_URL = "https://kerberos.org/dist/krb5/1.22/krb5-1.22.5.tar.gz"
KRB5_MIRROR = "https://web.mit.edu/kerberos/dist/krb5/1.22/krb5-1.22.5.tar.gz"  # same checksum, 2026-12-20
KRB5_SHA256 = "b46a99a5e56ea8f027e9315dd0a149f37b72257d56c61d415d6293d43674f43d"


def test_flatpak_builds_kerberos():
    modules = flatpak_config()["modules_extra_content"]
    module = modules.split("- name: krb5", 1)[1].split("\n  - name:", 1)[0]
    assert f"url: {KRB5_URL}" in module
    assert f"sha256: {KRB5_SHA256}" in module
    assert f"- {KRB5_MIRROR}" in module.split("mirror-urls:", 1)[1]  # the first download timed out
    assert "subdir: src" in module  # the archive's configure script is in src
    assert "- name: metainfo" in modules  # the software centre data stays


def test_spec_records_the_kerberos_source():
    spec = (ROOT / "specs" / "SPEC-039-own-window.md").read_text(encoding="utf-8")
    assert "1.22.5" in spec and KRB5_SHA256 in spec


def test_release_reports_missing_libraries():
    """The report that found Kerberos missing stays: a later Qt may need more."""
    job = linux_job()
    assert "Report missing libraries" in job
    assert job.index("Report missing libraries") < job.index("smoke_test_app.py --window")


# --- Q-189 in the menu entry: the user's check on KDE found 3D Butler under "Lost & Found" (2026-12-20) ------

DESKTOP = "/app/share/applications/io.github.urskr.threedbutler-app.desktop"


def test_flatpak_menu_entry_has_the_launcher_categories():
    """Briefcase's menu entry has no categories; the module that installs the metainfo (built after Briefcase's
    resources) adds those of the Linux launcher (8c), replacing any Briefcase may add later."""
    from threedbutler import launchers

    source = Path(launchers.__file__).read_text(encoding="utf-8")
    (categories,) = re.findall(r"Categories=([^\\]*)\\n", source)
    assert categories == "Graphics;Viewer;Engineering;"
    metainfo = flatpak_config()["modules_extra_content"].split("- name: metainfo", 1)[1].split("\n  - name:", 1)[0]
    assert f"sed -i '/^Categories=/d' {DESKTOP}" in metainfo
    assert f"sed -i '$a Categories={categories}' {DESKTOP}" in metainfo


def test_version_with_the_menu_categories():
    """Q-219: 0.10.2 is released; the Flatpak changes, so a new version."""
    assert tuple(int(part) for part in project()["project"]["version"].split(".")) >= (0, 10, 3)
    metainfo = ROOT / "src" / "threedbutler_app" / "io.github.urskr.threedbutler-app.metainfo.xml"
    assert "0.10.3" in [release.get("version") for release in ET.parse(metainfo).getroot().iter("release")]


def test_release_checks_the_installed_menu_entry():
    """Q-226: the menu entry of the installed Flatpak, as the desktop's menu reads it, carries the categories
    and is a valid menu entry; checked before the bundle is attached."""
    job = linux_job()
    assert "desktop-file-utils" in job.split("Install Flatpak", 1)[1].split("\n      - ", 1)[0]
    step = job.split("- name: Check the menu entry", 1)[1].split("\n      - ", 1)[0]
    assert ".local/share/flatpak/exports/share/applications/io.github.urskr.threedbutler-app.desktop" in step
    assert "grep -qx 'Categories=Graphics;Viewer;Engineering;'" in step
    assert "desktop-file-validate" in step
    assert job.index("flatpak install --user") < job.index("Check the menu entry") < job.index("gh release upload")


# --- the user's check of 0.10.3 on KDE (2026-12-20) ------------------------------------------------------------

def test_menu_text_does_not_repeat_the_name():
    """Briefcase writes the project's description as the menu entry's explanation, shown below the name."""
    description = project()["project"]["description"]
    assert description == "A locally run manager for 3D printing models"
    assert project()["tool"]["briefcase"]["app"]["threedbutler-app"].get("description") is None  # no other text


def test_version_with_the_shorter_menu_text():
    """Q-219: 0.10.3 is released; the menu entry changes, so a new version: 1.0.0, the first proper release (user, 2026-12-20)."""
    assert project()["project"]["version"] == "1.0.0"
    metainfo = ROOT / "src" / "threedbutler_app" / "io.github.urskr.threedbutler-app.metainfo.xml"
    assert next(ET.parse(metainfo).getroot().iter("release")).get("version") == "1.0.0"


# --- Q-227: one Flatpak branch, so that a new version replaces the old one ----------------------------------

APP_ID = "io.github.urskr.threedbutler-app"


def test_flatpak_is_bundled_from_one_fixed_branch():
    """Briefcase uses the version as the branch; the workflow moves its build to the branch `stable` and bundles
    it from there, replacing Briefcase's file, before the bundle is installed and checked."""
    job = linux_job()
    step = job.split("- name: Bundle the application on the branch stable", 1)[1].split("\n      - ", 1)[0]
    assert "working-directory: build/threedbutler-app/linux/flatpak" in step
    assert f"--src-ref=app/{APP_ID}/x86_64/$VERSION repo app/{APP_ID}/x86_64/stable" in step
    assert "flatpak build-commit-from" in step
    assert "flatpak build-bundle --runtime-repo=https://flathub.org/repo/flathub.flatpakrepo repo" in step
    assert f"{APP_ID} stable" in step
    assert job.index("package linux flatpak") < job.index("Bundle the application on the branch stable")
    assert job.index("Bundle the application on the branch stable") < job.index("flatpak install --user")


def test_release_checks_the_installed_branch():
    job = linux_job()
    step = job.split("- name: Check the menu entry", 1)[1].split("\n      - ", 1)[0]
    assert f"flatpak info --user {APP_ID}//stable" in step


def test_readme_tells_how_to_remove_earlier_versions():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    download = readme.split("## Downloading the application (Linux)", 1)[1].split("\n## ", 1)[0]
    assert "flatpak list --app --columns=application,branch,version" in download
    assert f"flatpak uninstall --user {APP_ID}//<version>" in download
