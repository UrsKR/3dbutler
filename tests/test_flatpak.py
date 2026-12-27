"""The Flatpak for Linux (specs/areas/distribution.md, APP-01, APP-03)."""

import re
import xml.etree.ElementTree as ET
from pathlib import Path

from project_files import METAINFO, ROOT, briefcase_app, flatpak_config, job, pyproject

ICON_SIZES = (16, 32, 64, 128, 256, 512)  # the PNG sizes Briefcase wants for a Flatpak
DESKTOP = "/app/share/applications/io.github.urskr.threedbutler-app.desktop"
KRB5_URL = "https://kerberos.org/dist/krb5/1.22/krb5-1.22.5.tar.gz"
KRB5_MIRROR = "https://web.mit.edu/kerberos/dist/krb5/1.22/krb5-1.22.5.tar.gz"  # same checksum, 2026-12-20
KRB5_SHA256 = "b46a99a5e56ea8f027e9315dd0a149f37b72257d56c61d415d6293d43674f43d"


# --- the Flatpak (APP-01) -----------------------------------------------------------------------------------

def test_flatpak_runtime():
    config = flatpak_config()
    assert config["flatpak_runtime"] == "org.freedesktop.Platform"
    assert config["flatpak_sdk"] == "org.freedesktop.Sdk"
    assert config["flatpak_runtime_version"] == "25.08"


# --- what it may use (APP-01) -------------------------------------------------------------------------------

def test_flatpak_permissions():
    """The whole system's files; no sound or session bus; the network stays, so the browser outside the sandbox
    reaches the server inside it."""
    finish = flatpak_config()["finish_arg"]
    assert finish["filesystem=host"] is True
    for removed in ("socket=pulseaudio", "socket=session-bus"):
        assert finish[removed] is False, removed
    assert finish.get("share=network", True) is True


def test_flatpak_opens_the_browser_without_a_display():
    """Python's webbrowser only looks for graphical browsers with DISPLAY or WAYLAND_DISPLAY, which the
    sandbox lacks; BROWSER is honoured without them."""
    assert flatpak_config()["finish_arg"]["env=BROWSER=xdg-open"] is True


def test_flatpak_may_show_a_window():
    """WIN-01: display (Wayland, X11 as fall-back), IPC and GPU; no sound, no session bus."""
    finish = flatpak_config()["finish_arg"]
    for given in ("socket=wayland", "socket=fallback-x11", "share=ipc", "device=dri"):
        assert finish[given] is True, given
    for removed in ("socket=x11", "socket=pulseaudio", "socket=session-bus"):
        assert finish[removed] is False, removed
    assert finish["filesystem=host"] is True
    assert finish.get("share=network", True) is True


# --- the software centre and the applications menu (APP-03) -------------------------------------------------

def test_icons_for_the_flatpak():
    """The workflow copies the hicolor icons to the names Briefcase wants; every size exists."""
    for size in ICON_SIZES:
        assert (ROOT / "src" / "threedbutler" / "icons" / "hicolor" / f"{size}x{size}" / "apps" / "3dbutler.png").is_file()
    icon = briefcase_app()["linux"]["icon"]
    steps = job("linux")
    assert icon in steps  # the copies are made where the configuration looks for them
    assert steps.index(icon) < steps.index("package linux flatpak")


def test_metainfo_for_the_software_centre():
    """Name and version shown by the software centre (AppStream metadata)."""

    project = pyproject()
    component = ET.parse(METAINFO).getroot()
    assert component.get("type") == "desktop-application"
    assert component.findtext("id") == "io.github.urskr.threedbutler-app"
    assert component.findtext("name") == "3D Butler"
    assert component.findtext("project_license") == project["project"]["license"]
    assert component.find("launchable").text == "io.github.urskr.threedbutler-app.desktop"
    # Flatpak's appstreamcli compose needs a valid main category ("no-valid-category", v0.8.1); Briefcase's
    # desktop entry has none, so the metainfo names those of the Linux launcher
    assert [c.text for c in component.iter("category")] == ["Graphics", "Viewer", "Engineering"]  # Q-189
    versions = [release.get("version") for release in component.iter("release")]
    assert versions[0] == project["project"]["version"]  # the newest release first


def test_metainfo_installed_by_the_flatpak_build():
    extra = flatpak_config()["modules_extra_content"]
    assert "src/app/threedbutler_app/io.github.urskr.threedbutler-app.metainfo.xml" in extra
    assert "/app/share/metainfo/io.github.urskr.threedbutler-app.metainfo.xml" in extra
    assert "appstreamcli validate" in job("linux")


def test_flatpak_menu_entry_has_the_launcher_categories():
    """Briefcase's menu entry has no categories; the module that installs the metainfo (built after Briefcase's
    resources) adds those of the Linux launcher, replacing any Briefcase may add later."""
    from threedbutler import launchers

    source = Path(launchers.__file__).read_text(encoding="utf-8")
    (categories,) = re.findall(r"Categories=([^\\]*)\\n", source)
    assert categories == "Graphics;Viewer;Engineering;"
    metainfo = flatpak_config()["modules_extra_content"].split("- name: metainfo", 1)[1].split("\n  - name:", 1)[0]
    assert f"sed -i '/^Categories=/d' {DESKTOP}" in metainfo
    assert f"sed -i '$a Categories={categories}' {DESKTOP}" in metainfo


def test_menu_text_does_not_repeat_the_name():
    """Briefcase writes the project's description as the menu entry's explanation, shown below the name."""
    description = pyproject()["project"]["description"]
    assert description == "A locally run manager for 3D printing models"
    assert briefcase_app().get("description") is None  # no other text


# --- Kerberos, which Qt needs -------------------------------------------------------------------------------

def test_flatpak_builds_kerberos():
    modules = flatpak_config()["modules_extra_content"]
    module = modules.split("- name: krb5", 1)[1].split("\n  - name:", 1)[0]
    assert f"url: {KRB5_URL}" in module
    assert f"sha256: {KRB5_SHA256}" in module
    assert f"- {KRB5_MIRROR}" in module.split("mirror-urls:", 1)[1]  # the first download timed out
    assert "subdir: src" in module  # the archive's configure script is in src
    assert "- name: metainfo" in modules  # the software centre data stays
