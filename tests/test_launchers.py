"""Launchers: the options, the settings page and macOS (specs/areas/settings.md, LCH-01 to LCH-15)."""

import os
import plistlib
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import client_for
from fastapi.testclient import TestClient

from threedbutler import cli
from threedbutler.launchers import BUNDLE_ID, LauncherError, Launchers, launcher_python
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

ICONS = Path(__file__).parent.parent / "src" / "threedbutler" / "icons"
POSIX_ONLY = pytest.mark.skipif(sys.platform == "win32", reason="runs the macOS start script with sh")


@pytest.fixture
def home(tmp_path):
    directory = tmp_path / "home"
    directory.mkdir()
    return directory


@pytest.fixture
def mac(home, tmp_path):
    """A macOS launcher place in a temporary home; the Python path contains a space and a quote."""
    python = tmp_path / "env's dir" / "bin" / "python"
    return Launchers(platform="darwin", home=home, python=python)


def bundle(home) -> Path:
    return home / "Applications" / "3D Butler.app"


def launcher_section(page):
    start = page.index('<section class="launcher"')
    return page[start:page.index("</section>", start)]


def foreign_bundle(home) -> Path:
    contents = bundle(home) / "Contents"
    contents.mkdir(parents=True)
    (contents / "Info.plist").write_bytes(plistlib.dumps({"CFBundleIdentifier": "com.example.other"}))
    return contents


@pytest.fixture
def old_mac(tmp_path):
    return Launchers(platform="darwin", home=tmp_path / "home", python=tmp_path / "bin" / "python")


def old_bundle(launchers: Launchers, bundle_id: str = BUNDLE_ID) -> Path:
    bundle = launchers.home / "Applications" / "3DButler.app"
    (bundle / "Contents").mkdir(parents=True)
    (bundle / "Contents" / "Info.plist").write_bytes(plistlib.dumps({"CFBundleIdentifier": bundle_id}))
    return bundle


# --- the options (LCH-06) -----------------------------------------------------------------------------------

def test_the_options_create_and_remove(no_server, mac, home, monkeypatch, capsys):
    """AC-SET-25: created, location printed, no server."""
    monkeypatch.setattr(cli, "launchers", lambda: mac)
    assert cli.main(["--create-launcher"]) == 0
    assert bundle(home).is_dir() and no_server == []
    assert f"Launcher created: {bundle(home)}" in capsys.readouterr().out
    assert cli.main(["--remove-launcher"]) == 0
    assert not bundle(home).exists()
    assert f"Launcher removed: {bundle(home)}" in capsys.readouterr().out


def test_remove_launcher_option_without_launcher(no_server, mac, monkeypatch, capsys):
    monkeypatch.setattr(cli, "launchers", lambda: mac)
    assert cli.main(["--remove-launcher"]) == 0
    assert "There is no launcher to remove." in capsys.readouterr().out


def test_launcher_option_failure(no_server, home, monkeypatch, capsys):
    monkeypatch.setattr(cli, "launchers", lambda: Launchers(platform="freebsd14", home=home, python=Path("/p")))
    assert cli.main(["--create-launcher"]) == 1
    assert "later version" in capsys.readouterr().err


def test_launched_option_hidden(capsys):
    """--launched is for launchers only and not offered in the help."""
    with pytest.raises(SystemExit):
        cli.main(["--help"])
    out = capsys.readouterr().out
    assert "--create-launcher" in out and "--remove-launcher" in out and "--launched" not in out


# --- the settings page (LCH-06) -----------------------------------------------------------------------------

def test_settings_without_launcher(config_dir, library, mac):
    section = launcher_section(client_for(config_dir, library, launchers=mac).get("/settings").text)
    assert "<h2>Launcher</h2>" in section
    assert "There is no launcher yet." in section
    assert '<button type="submit" name="action" value="create">Create launcher</button>' in section
    assert 'value="remove"' not in section


def test_settings_create_and_remove(config_dir, library, mac, home):
    """AC-SET-25."""
    client = client_for(config_dir, library, launchers=mac)
    response = client.post("/settings/launcher", data={"action": "create"}, follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == "/settings?launcher=created"
    assert bundle(home).is_dir()
    section = launcher_section(client.get("/settings?launcher=created").text)
    assert "The launcher was created." in section
    assert f"A launcher exists: {bundle(home)}" in section
    assert 'value="remove">Remove launcher</button>' in section
    client.post("/settings/launcher", data={"action": "remove"})
    assert not bundle(home).exists()
    assert "The launcher was removed." in launcher_section(client.get("/settings?launcher=removed").text)


def test_settings_launcher_error(config_dir, library, mac, home):
    foreign_bundle(home)
    client = client_for(config_dir, library, launchers=mac)
    response = client.post("/settings/launcher", data={"action": "create"})
    assert response.status_code == 400
    assert "not created by 3D Butler" in launcher_section(response.text)


def test_settings_unsupported_system(config_dir, library, home):
    section = launcher_section(client_for(config_dir, library, launchers=Launchers("freebsd14", home, Path("/p"))).get(
        "/settings").text)
    assert "Launchers for this system follow in a later version." in section
    assert "<button" not in section


def test_settings_launcher_unknown_action(config_dir, library, mac):
    assert client_for(config_dir, library, launchers=mac).post("/settings/launcher", data={"action": "x"}).status_code == 400


def test_settings_page_shows_old_launcher(config_dir, tmp_path, old_mac):
    library = tmp_path / "library"
    library.mkdir()
    save_settings(config_dir, Settings(library))
    bundle = old_bundle(old_mac)
    app = create_app(config_dir, cache_dir=config_dir / "cache", launchers=old_mac)
    page = TestClient(app, base_url="http://127.0.0.1:8765").get("/settings").text
    assert f"A launcher exists: {bundle}" in page


# --- the launcher on macOS (LCH-01, LCH-07, LCH-15) ---------------------------------------------------------

def test_mac_location(mac, home):
    """LCH-01: in the user's Applications folder."""
    assert mac.supported()
    assert mac.location() == bundle(home)
    assert not mac.exists()


def test_create_bundle(mac, home):
    """LCH-01: Info.plist (name, identifier, icon file), start file, ICNS icon."""
    assert mac.create() == bundle(home)
    contents = bundle(home) / "Contents"
    info = plistlib.loads((contents / "Info.plist").read_bytes())
    assert info["CFBundleName"] == "3D Butler"
    assert info["CFBundleIdentifier"] == BUNDLE_ID
    assert info["CFBundleExecutable"] == "3DButler"  # the start file; a technical name
    assert info["CFBundleIconFile"] == "3dbutler"
    assert info["CFBundlePackageType"] == "APPL"
    assert (contents / "Resources" / "3dbutler.icns").read_bytes() == (ICONS / "3dbutler.icns").read_bytes()
    start = contents / "MacOS" / "3DButler"
    assert start.read_text(encoding="utf-8").startswith("#!/bin/sh\n")
    if sys.platform != "win32":
        assert os.access(start, os.X_OK)
    assert mac.exists()


def test_start_script_names_python(mac, home):
    """LCH-07: the Python of the creating environment, as a module, with --launched."""
    mac.create()
    script = (bundle(home) / "Contents" / "MacOS" / "3DButler").read_text(encoding="utf-8")
    assert "-m threedbutler --launched" in script
    assert "env'\\''s dir" in script  # the quote in the path is escaped for sh


@POSIX_ONLY
def test_start_script_runs_python(home, tmp_path):
    """LCH-07: running the start file starts the named Python with the module and option."""
    python = tmp_path / "env with space" / "python"
    python.parent.mkdir()
    record = tmp_path / "args.txt"
    python.write_text(f'#!/bin/sh\nprintf "%s\\n" "$@" > "{record}"\n', encoding="utf-8")
    python.chmod(0o755)
    Launchers(platform="darwin", home=home, python=python).create()
    subprocess.run([str(bundle(home) / "Contents" / "MacOS" / "3DButler")], check=True, timeout=10)
    assert record.read_text(encoding="utf-8").split() == ["-m", "threedbutler", "--launched"]


def test_start_script_reports_missing_python(mac, home):
    """AC-SET-27 (LCH-07): a removed environment gives a system dialog, not a silent failure."""
    mac.create()
    script = (bundle(home) / "Contents" / "MacOS" / "3DButler").read_text(encoding="utf-8")
    assert 'if [ ! -x "$PYTHON" ]' in script
    assert "osascript" in script and "no longer exists" in script


def test_runs_as_module():
    """LCH-07: the launcher starts 3D Butler as a module."""
    result = subprocess.run([sys.executable, "-m", "threedbutler", "--version"], check=False, capture_output=True,
                            text=True, timeout=60)
    assert result.returncode == 0 and "3D Butler" in result.stdout


def test_mac_create_again_replaces(mac, home):
    """LCH-06: creating again replaces the launcher (e.g. after reinstalling)."""
    mac.create()
    (bundle(home) / "Contents" / "leftover").write_text("x", encoding="utf-8")
    other = Launchers(platform="darwin", home=home, python=Path("/new/env/bin/python"))
    other.create()
    assert not (bundle(home) / "Contents" / "leftover").exists()
    assert str(other.python) in (bundle(home) / "Contents" / "MacOS" / "3DButler").read_text(encoding="utf-8")


def test_mac_remove(mac, home):
    """LCH-06: removing deletes the bundle; the Applications folder stays."""
    mac.create()
    assert mac.remove() == bundle(home)
    assert not bundle(home).exists() and (home / "Applications").is_dir()
    assert mac.remove() is None  # nothing to remove


def test_foreign_bundle_left_alone(mac, home):
    """AC-SET-26 (LCH-15): only what 3D Butler created is removed or replaced."""
    contents = foreign_bundle(home)
    assert not mac.exists()
    with pytest.raises(LauncherError, match="not created by 3D Butler"):
        mac.remove()
    with pytest.raises(LauncherError, match="not created by 3D Butler"):
        mac.create()
    assert (contents / "Info.plist").exists()


def test_launcher_python():
    """LCH-07: on Windows pythonw.exe next to python.exe, so that no console window opens."""
    assert launcher_python(Path("C:/env/Scripts/python.exe"), "win32") == Path("C:/env/Scripts/pythonw.exe")
    assert launcher_python(Path("/env/bin/python3"), "darwin") == Path("/env/bin/python3")


# --- launchers with the earlier name (LCH-06, LCH-15) -------------------------------------------------------

def test_mac_old_launcher_counts_as_existing(old_mac):
    bundle = old_bundle(old_mac)
    assert old_mac.exists()
    assert old_mac.existing() == bundle


def test_mac_create_replaces_old_launcher(old_mac):
    """AC-SET-26."""
    bundle = old_bundle(old_mac)
    assert old_mac.create() == old_mac.home / "Applications" / "3D Butler.app"
    assert not bundle.exists()
    assert old_mac.existing() == old_mac.location()


def test_mac_remove_deletes_old_launcher(old_mac):
    bundle = old_bundle(old_mac)
    assert old_mac.remove() == bundle
    assert not bundle.exists()
    assert not old_mac.exists()


def test_mac_foreign_old_name_left_alone(old_mac):
    bundle = old_bundle(old_mac, bundle_id="org.example.other")
    assert not old_mac.exists()
    old_mac.create()
    assert bundle.exists()
    old_mac.remove()
    assert bundle.exists()


# --- other systems ------------------------------------------------------------------------------------------

@pytest.mark.parametrize("platform", ["freebsd14"])
def test_a_system_without_a_launcher(home, platform):
    """Systems without a launcher get a clear message."""
    launchers = Launchers(platform=platform, home=home, python=Path("/env/python"))
    assert not launchers.supported() and launchers.location() is None and not launchers.exists()
    with pytest.raises(LauncherError, match="later version"):
        launchers.create()
