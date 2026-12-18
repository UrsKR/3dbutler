"""Step 8c: the Linux launcher (SPEC-016 LCH-03, LCH-06, LCH-07, LCH-09, AC-1 to AC-3, AC-6)."""

import configparser
import shutil
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from threedbutler import cli, system
from threedbutler.launchers import LauncherError, Launchers
from threedbutler.settings import Settings, save_settings
from threedbutler.system import error_dialog_command
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
HICOLOR = Path(__file__).parent.parent / "src" / "threedbutler" / "icons" / "hicolor"
SIZES = sorted(p.name for p in HICOLOR.iterdir() if p.is_dir())


@pytest.fixture
def data_home(tmp_path):
    return tmp_path / "data"


@pytest.fixture
def linux(tmp_path, data_home):
    return Launchers(platform="linux", home=tmp_path / "home", python=Path("/home/me/.local/share/uv/tools/threedbutler/bin/python"),
                     data_home=data_home)


def entry_of(path: Path) -> dict:
    parser = configparser.ConfigParser(interpolation=None)
    parser.optionxform = str  # keys are case-sensitive
    parser.read_string(path.read_text(encoding="utf-8"))
    return dict(parser["Desktop Entry"])


def unquote_exec(value: str) -> list[str]:
    """The reverse of the Desktop Entry Specification's rules for Exec (string escapes, then quoting)."""
    text, i = "", 0
    while i < len(value):  # string-level escapes: \\ -> \, \s -> space
        if value[i] == "\\" and i + 1 < len(value):
            text += {"\\": "\\", "s": " ", "n": "\n", "t": "\t", "r": "\r"}.get(value[i + 1], "\\" + value[i + 1])
            i += 2
        else:
            text += value[i]
            i += 1
    args, current, quoted, i, started = [], "", False, 0, False
    while i < len(text):
        c = text[i]
        if quoted and c == "\\" and i + 1 < len(text):
            current += text[i + 1]
            i += 2
            continue
        if c == '"':
            quoted, started = not quoted, True
        elif c == " " and not quoted:
            if current or started:
                args.append(current)
            current, started = "", False
        else:
            current += c
        i += 1
    if current or started:
        args.append(current)
    return [a.replace("%%", "%") for a in args]


# --- the desktop entry and icons (LCH-03, LCH-07, AC-3, AC-6) ----------------------------------------

def test_location(linux, data_home):
    assert linux.supported()
    assert linux.location() == data_home / "applications" / "3dbutler.desktop"
    assert not linux.exists()


def test_default_data_home(monkeypatch, tmp_path):
    """XDG Base Directory: $XDG_DATA_HOME, else ~/.local/share."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))
    assert Launchers(platform="linux", home=tmp_path, python=Path("/p")).location() == \
        tmp_path / "xdg" / "applications" / "3dbutler.desktop"
    monkeypatch.delenv("XDG_DATA_HOME")
    assert Launchers(platform="linux", home=tmp_path, python=Path("/p")).location() == \
        tmp_path / ".local" / "share" / "applications" / "3dbutler.desktop"


def test_create_entry(linux, data_home):
    """AC-6: Type, Name, Exec, Icon; AC-3: the creating Python, as a module, with --launched."""
    assert linux.create() == data_home / "applications" / "3dbutler.desktop"
    entry = entry_of(linux.location())
    assert entry["Type"] == "Application"
    assert entry["Name"] == "3D Butler"
    assert entry["Icon"] == "3dbutler"
    assert entry["Terminal"] == "false"
    assert entry["Categories"] == "Graphics;Viewer;Engineering;"  # Q-189
    assert "TryExec" not in entry
    assert unquote_exec(entry["Exec"]) == [str(linux.python), "-m", "threedbutler", "--launched"]
    assert linux.exists()


def test_icons_installed(linux, data_home):
    """LCH-03, LCH-11: the icon in the user's hicolor theme, every size the package has."""
    linux.create()
    for size in SIZES:
        installed = data_home / "icons" / "hicolor" / size / "apps" / "3dbutler.png"
        assert installed.read_bytes() == (HICOLOR / size / "apps" / "3dbutler.png").read_bytes()
    assert "48x48" in SIZES  # freedesktop.org: minimally 48x48


@pytest.mark.parametrize("python", [
    "/home/o'neil/my env/bin/python",
    '/opt/"quoted"/$HOME/`tick`/back\\slash/100%/python',
])
def test_exec_quoting(tmp_path, python):
    """Decision 8c: reserved characters are quoted and escaped; the path comes back unchanged."""
    launchers = Launchers(platform="linux", home=tmp_path, python=Path(python), data_home=tmp_path / "data")
    launchers.create()
    assert unquote_exec(entry_of(launchers.location())["Exec"])[0] == str(Path(python))


def test_create_again_replaces(linux, data_home):
    linux.create()
    other = Launchers(platform="linux", home=linux.home, python=Path("/new/env/bin/python"), data_home=data_home)
    other.create()
    assert unquote_exec(entry_of(linux.location())["Exec"])[0] == str(Path("/new/env/bin/python"))


def test_remove(linux, data_home):
    """LCH-06: the entry and 3D Butler's icons go; other files stay."""
    linux.create()
    other_icon = data_home / "icons" / "hicolor" / "48x48" / "apps" / "other.png"
    other_icon.write_bytes(b"other")
    other_entry = data_home / "applications" / "other.desktop"
    other_entry.write_text("[Desktop Entry]\n", encoding="utf-8")
    assert linux.remove() == linux.location()
    assert not linux.location().exists()
    assert not any((data_home / "icons" / "hicolor" / s / "apps" / "3dbutler.png").exists() for s in SIZES)
    assert other_icon.exists() and other_entry.exists()
    assert linux.remove() is None


def test_remove_keeps_changed_icon(linux, data_home):
    """Only icon files whose content is 3D Butler's are deleted."""
    linux.create()
    changed = data_home / "icons" / "hicolor" / "64x64" / "apps" / "3dbutler.png"
    changed.write_bytes(b"someone else's icon")
    linux.remove()
    assert changed.exists()


def test_foreign_entry_left_alone(linux, data_home):
    foreign = data_home / "applications" / "3dbutler.desktop"
    foreign.parent.mkdir(parents=True)
    foreign.write_text("[Desktop Entry]\nType=Application\nName=Other\nExec=other-program\n", encoding="utf-8")
    assert not linux.exists()
    with pytest.raises(LauncherError, match="not created by 3D Butler"):
        linux.create()
    with pytest.raises(LauncherError, match="not created by 3D Butler"):
        linux.remove()
    assert "other-program" in foreign.read_text(encoding="utf-8")


@pytest.mark.skipif(shutil.which("desktop-file-validate") is None, reason="desktop-file-validate is not installed")
def test_entry_validates(linux):
    """AC-6: a valid desktop entry by the freedesktop.org tool."""
    linux.create()
    result = subprocess.run(["desktop-file-validate", str(linux.location())], capture_output=True, text=True,
                            check=False, timeout=60)
    assert result.returncode == 0, result.stdout + result.stderr


def test_place_description(linux):
    assert "applications menu" in linux.place_description()


def test_other_systems_follow(tmp_path):
    with pytest.raises(LauncherError, match="later version"):
        Launchers(platform="freebsd14", home=tmp_path, python=Path("/p")).create()


# --- settings page and command option (LCH-06, AC-1, AC-2) ------------------------------------------

def test_settings_page(config_dir, tmp_path, linux):
    library = tmp_path / "library"
    library.mkdir()
    save_settings(config_dir, Settings(library))
    client = TestClient(create_app(config_dir, cache_dir=config_dir / "cache", launchers=linux), base_url=BASE)
    assert "applications menu" in client.get("/settings").text
    client.post("/settings/launcher", data={"action": "create"})
    assert f"A launcher exists: {linux.location()}" in client.get("/settings").text


def test_create_launcher_option(linux, monkeypatch, capsys):
    monkeypatch.setattr(cli, "launchers", lambda: linux)
    assert cli.main(["--create-launcher"]) == 0
    assert f"Launcher created: {linux.location()}" in capsys.readouterr().out


# --- the system dialog (LCH-09) ---------------------------------------------------------------------

def test_dialog_kdialog(monkeypatch):
    monkeypatch.setattr(system.shutil, "which", lambda name: f"/usr/bin/{name}" if name == "kdialog" else None)
    assert error_dialog_command("Port 8765 is used", "linux") == \
        ["kdialog", "--title", "3D Butler", "--error", "Port 8765 is used"]


def test_dialog_zenity(monkeypatch):
    monkeypatch.setattr(system.shutil, "which", lambda name: f"/usr/bin/{name}" if name == "zenity" else None)
    assert error_dialog_command("A <b> & c", "linux") == \
        ["zenity", "--error", "--title=3D Butler", "--text=A &lt;b&gt; &amp; c"]  # zenity reads markup


def test_dialog_none(monkeypatch):
    monkeypatch.setattr(system.shutil, "which", lambda name: None)
    assert error_dialog_command("x", "linux") is None
