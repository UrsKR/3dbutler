"""Q-184: the name "3D Butler"; launchers under the earlier name (SPEC-016 LCH-06, AC-12) and the names of
the downloads (SPEC-038)."""

import plistlib
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from threedbutler.launchers import ARGUMENTS, BUNDLE_ID, Launchers
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

ROOT = Path(__file__).parent.parent


# --- macOS: 3DButler.app ------------------------------------------------------------------------------

@pytest.fixture
def mac(tmp_path):
    return Launchers(platform="darwin", home=tmp_path / "home", python=tmp_path / "bin" / "python")


def old_bundle(launchers: Launchers, bundle_id: str = BUNDLE_ID) -> Path:
    bundle = launchers.home / "Applications" / "3DButler.app"
    (bundle / "Contents").mkdir(parents=True)
    (bundle / "Contents" / "Info.plist").write_bytes(plistlib.dumps({"CFBundleIdentifier": bundle_id}))
    return bundle


def test_mac_old_launcher_counts_as_existing(mac):
    bundle = old_bundle(mac)
    assert mac.exists()
    assert mac.existing() == bundle


def test_mac_create_replaces_old_launcher(mac):
    bundle = old_bundle(mac)
    assert mac.create() == mac.home / "Applications" / "3D Butler.app"
    assert not bundle.exists()
    assert mac.existing() == mac.location()


def test_mac_remove_deletes_old_launcher(mac):
    bundle = old_bundle(mac)
    assert mac.remove() == bundle
    assert not bundle.exists()
    assert not mac.exists()


def test_mac_foreign_old_name_left_alone(mac):
    bundle = old_bundle(mac, bundle_id="org.example.other")
    assert not mac.exists()
    mac.create()
    assert bundle.exists()
    mac.remove()
    assert bundle.exists()


# --- Windows: 3DButler.lnk ----------------------------------------------------------------------------

def fake_shortcut(link: Path, target: Path, arguments: str, icon: Path, working_directory: Path) -> None:
    link.write_bytes(b"L\0\0\0" + arguments.encode("utf-16-le"))


@pytest.fixture
def win(tmp_path):
    start_menu = tmp_path / "Start Menu"
    start_menu.mkdir()
    return Launchers(platform="win32", home=tmp_path / "home", python=tmp_path / "pythonw.exe",
                     start_menu=start_menu, write_shortcut=fake_shortcut)


def test_win_create_replaces_old_shortcut(win):
    old = win.start_menu / "3DButler.lnk"
    fake_shortcut(old, win.python, ARGUMENTS, Path("i"), Path("w"))
    assert win.existing() == old
    assert win.create() == win.start_menu / "3D Butler.lnk"
    assert not old.exists()


def test_win_remove_deletes_old_shortcut(win):
    old = win.start_menu / "3DButler.lnk"
    fake_shortcut(old, win.python, ARGUMENTS, Path("i"), Path("w"))
    assert win.remove() == old
    assert not old.exists()


def test_win_foreign_old_name_left_alone(win):
    old = win.start_menu / "3DButler.lnk"
    old.write_bytes(b"L\0\0\0" + "C:\\Other\\program.exe".encode("utf-16-le"))
    assert not win.exists()
    win.create()
    assert old.exists()


# --- the settings page --------------------------------------------------------------------------------

def test_settings_page_shows_old_launcher(config_dir, tmp_path, mac):
    library = tmp_path / "library"
    library.mkdir()
    save_settings(config_dir, Settings(library))
    bundle = old_bundle(mac)
    app = create_app(config_dir, cache_dir=config_dir / "cache", launchers=mac)
    page = TestClient(app, base_url="http://127.0.0.1:8765").get("/settings").text
    assert f"A launcher exists: {bundle}" in page


# --- the downloads (SPEC-038) -------------------------------------------------------------------------

def jobs() -> dict[str, str]:
    workflow = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    return {name: body for name, body in re.findall(r"\n  (\w+):\n(.*?)(?=\n  \w+:\n|\Z)", workflow, re.DOTALL)}


@pytest.mark.parametrize("job, suffix", [("macos", "dmg"), ("windows", "msi"), ("linux", "flatpak")])
def test_downloads_named_3d_butler(job, suffix):
    body = jobs()[job]
    assert f'gh release upload "$TAG" dist/3D-Butler-*.{suffix}' in body
    rename = body.index("Name the file 3D-Butler-")
    assert rename < body.index("gh release upload")
    step = body[rename:body.index("\n      - ", rename)]
    assert "if:" not in step  # also in runs started by hand, so that they check the renaming


def test_application_name():
    import tomllib

    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert project["tool"]["briefcase"]["app"]["threedbutler-app"]["formal_name"] == "3D Butler"
