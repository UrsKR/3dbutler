"""Step 8b: the Windows launcher (SPEC-016 LCH-02, LCH-06, LCH-07, AC-1 to AC-3, AC-5)."""

import os
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from threedbutler import cli
from threedbutler.launchers import LauncherError, Launchers, launcher_python, shortcut_command
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
ICO = Path(__file__).parent.parent / "src" / "threedbutler" / "icons" / "3dbutler.ico"
ARGUMENTS = "-m threedbutler --launched"
WINDOWS_ONLY = pytest.mark.skipif(sys.platform != "win32", reason="needs Windows PowerShell")


class FakeWriter:
    """Records the shortcuts it is asked to write; writes a file that looks like one (arguments in UTF-16)."""

    def __init__(self):
        self.calls = []

    def __call__(self, link: Path, target: Path, arguments: str, icon: Path, working_directory: Path):
        self.calls.append((link, target, arguments, icon, working_directory))
        link.write_bytes(b"L\0\0\0" + arguments.encode("utf-16-le"))


@pytest.fixture
def writer():
    return FakeWriter()


@pytest.fixture
def start_menu(tmp_path):
    folder = tmp_path / "Start Menu" / "Programs"
    folder.mkdir(parents=True)
    return folder


@pytest.fixture
def win(tmp_path, start_menu, writer):
    return Launchers(platform="win32", home=tmp_path / "home", python=Path("C:/env/Scripts/pythonw.exe"),
                     start_menu=start_menu, write_shortcut=writer)


# --- the Start menu entry (LCH-02, LCH-07, AC-3, AC-5) ----------------------------------------------

def test_location(win, start_menu):
    """LCH-02: in the user's Start menu."""
    assert win.supported()
    assert win.location() == start_menu / "3DButler.lnk"
    assert not win.exists()


def test_default_start_menu(monkeypatch, tmp_path):
    """FOLDERID_Programs: %APPDATA%\\Microsoft\\Windows\\Start Menu\\Programs."""
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    launchers = Launchers(platform="win32", home=tmp_path, python=Path("C:/p/pythonw.exe"))
    assert launchers.location() == tmp_path / "Roaming" / "Microsoft" / "Windows" / "Start Menu" / "Programs" / \
        "3DButler.lnk"


def test_create(win, writer, start_menu, tmp_path):
    """AC-3, AC-5: target pythonw.exe, arguments, the ICO icon, the home directory."""
    assert win.create() == start_menu / "3DButler.lnk"
    (link, target, arguments, icon, working_directory), = writer.calls
    assert link == start_menu / "3DButler.lnk"
    assert target == Path("C:/env/Scripts/pythonw.exe")
    assert arguments == ARGUMENTS
    assert icon.read_bytes() == ICO.read_bytes()
    assert working_directory == tmp_path / "home"
    assert win.exists()


def test_create_again_replaces(win, writer):
    win.create()
    win.create()
    assert len(writer.calls) == 2 and win.exists()


def test_remove(win, start_menu):
    win.create()
    assert win.remove() == start_menu / "3DButler.lnk"
    assert not (start_menu / "3DButler.lnk").exists()
    assert win.remove() is None


def test_foreign_shortcut_left_alone(win, start_menu, writer):
    """LCH-06: only what 3DButler created is replaced or removed."""
    foreign = start_menu / "3DButler.lnk"
    foreign.write_bytes(b"L\0\0\0" + "C:\\Other\\3DButler.exe".encode("utf-16-le"))
    assert not win.exists()
    with pytest.raises(LauncherError, match="not created by 3DButler"):
        win.create()
    with pytest.raises(LauncherError, match="not created by 3DButler"):
        win.remove()
    assert foreign.exists() and writer.calls == []


def test_writer_failure(tmp_path, start_menu):
    def failing(*args):
        raise OSError(2, "No such file or directory", "powershell.exe")

    launchers = Launchers(platform="win32", home=tmp_path, python=Path("C:/p/pythonw.exe"), start_menu=start_menu,
                          write_shortcut=failing)
    with pytest.raises(LauncherError, match="could not be created"):
        launchers.create()


def test_shortcut_command():
    """Decision 8b: Windows PowerShell with WScript.Shell; the paths go in the environment, not the command."""
    link, target = Path("C:/Users/O'Neil/Start Menu/3DButler.lnk"), Path("C:/env/Scripts/pythonw.exe")
    argv, env = shortcut_command(link, target, ARGUMENTS, Path("C:/env/icons/3dbutler.ico"), Path("C:/Users/O'Neil"))
    assert argv[:4] == ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command"]
    script = argv[4]
    assert "WScript.Shell" in script and ".Save()" in script
    assert "O'Neil" not in script and "pythonw" not in script
    assert env["THREEDBUTLER_LINK"] == str(link)
    assert env["THREEDBUTLER_TARGET"] == str(target)
    assert env["THREEDBUTLER_ARGUMENTS"] == ARGUMENTS
    assert env["THREEDBUTLER_ICON"] == str(Path("C:/env/icons/3dbutler.ico"))
    assert env["THREEDBUTLER_WORKDIR"] == str(Path("C:/Users/O'Neil"))


def test_place_description(win, tmp_path):
    """The settings page says where the launcher goes, for each system."""
    assert "Start menu" in win.place_description()
    mac = Launchers(platform="darwin", home=tmp_path, python=Path("/p"))
    assert "Applications folder" in mac.place_description() and "Dock" in mac.place_description()


def test_linux_follows(tmp_path):
    """Sub-step 8c."""
    with pytest.raises(LauncherError, match="later version"):
        Launchers(platform="linux", home=tmp_path, python=Path("/p")).create()


# --- settings page and command option (LCH-06, AC-1, AC-2) ------------------------------------------

def test_settings_page(config_dir, tmp_path, win, start_menu):
    library = tmp_path / "library"
    library.mkdir()
    save_settings(config_dir, Settings(library))
    client = TestClient(create_app(config_dir, cache_dir=config_dir / "cache", launchers=win), base_url=BASE)
    assert "in your Start menu" in client.get("/settings").text
    client.post("/settings/launcher", data={"action": "create"})
    assert f"A launcher exists: {start_menu / '3DButler.lnk'}" in client.get("/settings").text


def test_create_launcher_option(win, start_menu, monkeypatch, capsys):
    monkeypatch.setattr(cli, "launchers", lambda: win)
    assert cli.main(["--create-launcher"]) == 0
    assert f"Launcher created: {start_menu / '3DButler.lnk'}" in capsys.readouterr().out


# --- on Windows itself (GitHub Actions; AC-5 by hand, Q-160) ------------------------------------------

def read_shortcut(link: Path) -> dict:
    script = ("$s = (New-Object -ComObject WScript.Shell).CreateShortcut($env:LINK); "
              "Write-Output $s.TargetPath; Write-Output $s.Arguments; Write-Output $s.IconLocation; "
              "Write-Output $s.WorkingDirectory")
    result = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
                            env={**os.environ, "LINK": str(link)}, capture_output=True, text=True,
                            check=True, timeout=60)
    target, arguments, icon, workdir = result.stdout.splitlines()[:4]
    return {"target": target, "arguments": arguments, "icon": icon, "workdir": workdir}


@WINDOWS_ONLY
def test_real_shortcut(tmp_path, start_menu):
    """AC-5: a real shortcut, read back by Windows; recognised as 3DButler's own."""
    python = launcher_python(Path(sys.executable))
    launchers = Launchers(platform="win32", home=tmp_path, python=python, start_menu=start_menu)
    link = launchers.create()
    shortcut = read_shortcut(link)
    assert Path(shortcut["target"]) == python
    assert shortcut["arguments"] == ARGUMENTS
    assert shortcut["icon"].lower().endswith("3dbutler.ico,0")
    assert Path(shortcut["workdir"]) == tmp_path
    assert launchers.exists()
    assert launchers.remove() == link and not link.exists()


@WINDOWS_ONLY
def test_pythonw_exists():
    """LCH-07: the environment has pythonw.exe next to python.exe (to verify, 8b)."""
    assert launcher_python(Path(sys.executable)).name == "pythonw.exe"
    assert launcher_python(Path(sys.executable)).exists()
