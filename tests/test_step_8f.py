"""Step 8f: the downloadable Linux application as a Flatpak (SPEC-038 APP-01 to APP-06, Q-180, Q-181,
decisions for 8f)."""

import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).parent.parent
ICON_SIZES = (16, 32, 64, 128, 256, 512)  # the PNG sizes Briefcase wants for a Flatpak


def flatpak_config() -> dict:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    return project["tool"]["briefcase"]["app"]["threedbutler-app"]["linux"]["flatpak"]


def linux_job() -> str:
    workflow = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    match = re.search(r"\n  linux:\n(.*?)(?=\n  \w[\w-]*:\n|\Z)", workflow, re.DOTALL)
    assert match, "the release workflow has a job 'linux'"
    return match.group(1)


def test_flatpak_runtime():
    config = flatpak_config()
    assert config["flatpak_runtime"] == "org.freedesktop.Platform"
    assert config["flatpak_sdk"] == "org.freedesktop.Sdk"
    assert config["flatpak_runtime_version"] == "25.08"


def test_flatpak_permissions():
    """Q-181: the whole system's files; no sound or session bus; the network stays, so the browser outside
    the sandbox reaches the server inside it. (Display, IPC and GPU: given back in 10c, test_step_10c.)"""
    finish = flatpak_config()["finish_arg"]
    assert finish["filesystem=host"] is True
    for removed in ("socket=pulseaudio", "socket=session-bus"):
        assert finish[removed] is False, removed
    assert finish.get("share=network", True) is True


def test_icons_for_the_flatpak():
    """The workflow copies the hicolor icons to the names Briefcase wants; every size exists."""
    for size in ICON_SIZES:
        assert (ROOT / "src" / "threedbutler" / "icons" / "hicolor" / f"{size}x{size}" / "apps" / "3dbutler.png").is_file()
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    icon = project["tool"]["briefcase"]["app"]["threedbutler-app"]["linux"]["icon"]
    job = linux_job()
    assert icon in job  # the copies are made where the configuration looks for them
    assert job.index(icon) < job.index("package linux flatpak")


def test_release_workflow_linux_job():
    """APP-01, APP-02, APP-05: built on Linux, installed, checked through flatpak run, attached only
    for a release."""
    job = linux_job()
    assert "runs-on: ubuntu-latest" in job
    assert "flatpak flatpak-builder" in job
    assert "briefcase==0.4.8" in job
    assert "package linux flatpak" in job
    assert "flatpak install --user" in job and "dist/*.flatpak" in job
    assert "smoke_test_app.py" in job
    assert "flatpak run" in job and "io.github.urskr.threedbutler-app" in job
    assert "--env=THREEDBUTLER_CONFIG_DIR" in job and "--env=THREEDBUTLER_CACHE_DIR" in job
    assert "TMPDIR" in job  # the sandbox has its own /tmp
    assert "--no-browser" in job
    assert "if: github.event_name == 'release'" in job
    assert "gh release upload" in job
    assert job.index("smoke_test_app.py") < job.index("gh release upload")


def test_readme_linux_download():
    """APP-06."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    section = readme.split("## Downloading the application (Linux)", 1)[1].split("\n## ", 1)[0]
    assert "3D-Butler-<version>-x86_64.flatpak" in section
    assert "flatpak install --user" in section
    assert "applications menu" in section
    assert "quit icon" in section


# --- findings of the user's check on KDE (2026-12-18) --------------------------------------------------

METAINFO = ROOT / "src" / "threedbutler_app" / "io.github.urskr.threedbutler-app.metainfo.xml"


def test_flatpak_opens_the_browser_without_a_display():
    """Python's webbrowser only looks for graphical browsers with DISPLAY or WAYLAND_DISPLAY, which the
    sandbox lacks; BROWSER is honoured without them."""
    assert flatpak_config()["finish_arg"]["env=BROWSER=xdg-open"] is True


def test_metainfo_for_the_software_centre():
    """Name and version shown by the software centre (AppStream metadata)."""
    import xml.etree.ElementTree as ET

    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    component = ET.parse(METAINFO).getroot()
    assert component.get("type") == "desktop-application"
    assert component.findtext("id") == "io.github.urskr.threedbutler-app"
    assert component.findtext("name") == "3D Butler"
    assert component.findtext("project_license") == project["project"]["license"]
    assert component.find("launchable").text == "io.github.urskr.threedbutler-app.desktop"
    # Flatpak's appstreamcli compose needs a valid main category ("no-valid-category", v0.8.1); Briefcase's
    # desktop entry has none, so the metainfo names those of the launcher of 8c
    assert [c.text for c in component.iter("category")] == ["Graphics", "Viewer", "Engineering"]  # Q-189
    versions = [release.get("version") for release in component.iter("release")]
    assert versions[0] == project["project"]["version"]  # the newest release first


def test_metainfo_installed_by_the_flatpak_build():
    extra = flatpak_config()["modules_extra_content"]
    assert "src/app/threedbutler_app/io.github.urskr.threedbutler-app.metainfo.xml" in extra
    assert "/app/share/metainfo/io.github.urskr.threedbutler-app.metainfo.xml" in extra
    assert "appstreamcli validate" in linux_job()
