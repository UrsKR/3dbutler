"""Step 8a: launchers, common part and macOS (SPEC-016 LCH-01, LCH-04, LCH-06 to LCH-13)."""

import os
import plistlib
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from threedbutler import cli
from threedbutler.launchers import BUNDLE_ID, LauncherError, Launchers, launcher_python
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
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


# --- the macOS bundle (LCH-01, LCH-07, AC-3, AC-4) --------------------------------------------------

def test_location(mac, home):
    """LCH-01: in the user's Applications folder."""
    assert mac.supported()
    assert mac.location() == bundle(home)
    assert not mac.exists()


def test_create_bundle(mac, home):
    """AC-4: Info.plist (name, identifier, icon file), start file, ICNS icon."""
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
    """AC-3, LCH-07: the Python of the creating environment, as a module, with --launched."""
    mac.create()
    script = (bundle(home) / "Contents" / "MacOS" / "3DButler").read_text(encoding="utf-8")
    assert "-m threedbutler --launched" in script
    assert "env'\\''s dir" in script  # the quote in the path is escaped for sh


@POSIX_ONLY
def test_start_script_runs_python(home, tmp_path):
    """AC-3: running the start file starts the named Python with the module and option."""
    python = tmp_path / "env with space" / "python"
    python.parent.mkdir()
    record = tmp_path / "args.txt"
    python.write_text(f'#!/bin/sh\nprintf "%s\\n" "$@" > "{record}"\n', encoding="utf-8")
    python.chmod(0o755)
    Launchers(platform="darwin", home=home, python=python).create()
    subprocess.run([str(bundle(home) / "Contents" / "MacOS" / "3DButler")], check=True, timeout=10)
    assert record.read_text(encoding="utf-8").split() == ["-m", "threedbutler", "--launched"]


def test_start_script_reports_missing_python(mac, home):
    """LCH-07, LCH-09: a removed environment gives a system dialog, not a silent failure."""
    mac.create()
    script = (bundle(home) / "Contents" / "MacOS" / "3DButler").read_text(encoding="utf-8")
    assert 'if [ ! -x "$PYTHON" ]' in script
    assert "osascript" in script and "no longer exists" in script


def test_create_again_replaces(mac, home):
    """LCH-06: creating again replaces the launcher (e.g. after reinstalling)."""
    mac.create()
    (bundle(home) / "Contents" / "leftover").write_text("x", encoding="utf-8")
    other = Launchers(platform="darwin", home=home, python=Path("/new/env/bin/python"))
    other.create()
    assert not (bundle(home) / "Contents" / "leftover").exists()
    assert str(other.python) in (bundle(home) / "Contents" / "MacOS" / "3DButler").read_text(encoding="utf-8")


def test_remove(mac, home):
    """LCH-06: removing deletes the bundle; the Applications folder stays."""
    mac.create()
    assert mac.remove() == bundle(home)
    assert not bundle(home).exists() and (home / "Applications").is_dir()
    assert mac.remove() is None  # nothing to remove


def foreign_bundle(home) -> Path:
    contents = bundle(home) / "Contents"
    contents.mkdir(parents=True)
    (contents / "Info.plist").write_bytes(plistlib.dumps({"CFBundleIdentifier": "com.example.other"}))
    return contents


def test_foreign_bundle_left_alone(mac, home):
    """LCH-06: removing deletes only what 3D Butler created; creating does not replace it either."""
    contents = foreign_bundle(home)
    assert not mac.exists()
    with pytest.raises(LauncherError, match="not created by 3D Butler"):
        mac.remove()
    with pytest.raises(LauncherError, match="not created by 3D Butler"):
        mac.create()
    assert (contents / "Info.plist").exists()


@pytest.mark.parametrize("platform", ["freebsd14"])
def test_other_systems_follow(home, platform):
    """Systems without a launcher get a clear message (Windows: test_step_8b, Linux: test_step_8c)."""
    launchers = Launchers(platform=platform, home=home, python=Path("/env/python"))
    assert not launchers.supported() and launchers.location() is None and not launchers.exists()
    with pytest.raises(LauncherError, match="later version"):
        launchers.create()


def test_launcher_python():
    """LCH-07: on Windows pythonw.exe next to python.exe, so that no console window opens."""
    assert launcher_python(Path("C:/env/Scripts/python.exe"), "win32") == Path("C:/env/Scripts/pythonw.exe")
    assert launcher_python(Path("/env/bin/python3"), "darwin") == Path("/env/bin/python3")


# --- command options (LCH-06, AC-2) --------------------------------------------------------------

@pytest.fixture
def no_server(monkeypatch):
    started = []
    monkeypatch.setattr(cli, "run_server", lambda *args, **kwargs: started.append((args, kwargs)))
    monkeypatch.setattr(cli, "open_browser", lambda url: started.append(url))
    monkeypatch.setattr(cli, "probe_port", lambda host, port: "free")
    return started


def test_create_launcher_option(no_server, mac, home, monkeypatch, capsys):
    """AC-2: created, location printed, no server."""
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


# --- the settings page (LCH-06, AC-1) -------------------------------------------------------------

@pytest.fixture
def library(tmp_path):
    root = tmp_path / "library"
    root.mkdir()
    return root


def client_for(config_dir, library, launchers, quits=None):
    save_settings(config_dir, Settings(library))
    app = create_app(config_dir, cache_dir=config_dir / "cache", launchers=launchers)
    if quits is not None:
        app.state.quit = lambda: quits.append(True)
    return TestClient(app, base_url=BASE)


def launcher_section(page):
    start = page.index('<section class="launcher"')
    return page[start:page.index("</section>", start)]


def test_settings_without_launcher(config_dir, library, mac):
    section = launcher_section(client_for(config_dir, library, mac).get("/settings").text)
    assert "<h2>Launcher</h2>" in section
    assert "There is no launcher yet." in section
    assert '<button type="submit" name="action" value="create">Create launcher</button>' in section
    assert 'value="remove"' not in section


def test_settings_create_and_remove(config_dir, library, mac, home):
    """AC-1."""
    client = client_for(config_dir, library, mac)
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
    client = client_for(config_dir, library, mac)
    response = client.post("/settings/launcher", data={"action": "create"})
    assert response.status_code == 400
    assert "not created by 3D Butler" in launcher_section(response.text)


def test_settings_unsupported_system(config_dir, library, home):
    section = launcher_section(client_for(config_dir, library, Launchers("freebsd14", home, Path("/p"))).get(
        "/settings").text)
    assert "Launchers for this system follow in a later version." in section
    assert "<button" not in section


def test_settings_launcher_unknown_action(config_dir, library, mac):
    assert client_for(config_dir, library, mac).post("/settings/launcher", data={"action": "x"}).status_code == 400


# --- quitting from the web interface (LCH-08, AC-8) -----------------------------------------------

QUIT_FORM = '<form method="post" action="/quit" class="inline" data-confirm="Quit 3D Butler?" ' \
            'data-confirm-from="/quit/question" data-confirm-action="Quit">'


@pytest.mark.parametrize("path", ["/", "/settings"])
def test_quit_icon_in_top_bar(config_dir, library, mac, path):
    page = client_for(config_dir, library, mac).get(path).text
    bar = page[page.index('<header class="topbar">'):page.index("</header>")]
    assert QUIT_FORM in bar
    assert 'aria-label="Quit 3D Butler" title="Quit 3D Butler"' in bar
    assert bar.index('href="/settings"') < bar.index('action="/quit"')  # next to the settings icon


def test_quit_stops(config_dir, library, mac):
    quits = []
    response = client_for(config_dir, library, mac, quits).post("/quit")
    assert response.status_code == 200
    assert "3D Butler has stopped. Start it again to continue." in response.text  # without JavaScript (LCH-08)
    assert 'class="topbar"' not in response.text  # its links would no longer work
    assert quits == [True]


# --- pages notice a stopped 3D Butler (LCH-14, Q-173, Q-174) -------------------------------------------

def test_pages_check_liveness(config_dir, library, mac):
    """LCH-14: every page loads the check and knows the instance that served it."""
    client = client_for(config_dir, library, mac)
    instance = client.get("/api/health").json()["instance"]
    assert len(instance) >= 16
    for path in ("/", "/settings"):
        page = client.get(path).text
        assert f'data-instance="{instance}"' in page
        assert 'data-liveness-interval="5000"' in page
        assert "/static/liveness.js" in page


def test_instance_differs_per_start(config_dir, library, mac):
    """LCH-14: a restarted 3D Butler is told apart from one that was only out of reach."""
    first = client_for(config_dir, library, mac).get("/api/health").json()["instance"]
    second = client_for(config_dir, library, mac).get("/api/health").json()["instance"]
    assert first != second


# --- the log file and the system dialog (LCH-09, AC-9, LCH-10) -----------------------------------

@pytest.fixture
def launched(tmp_path, monkeypatch, no_server):
    config = tmp_path / "cfg"
    monkeypatch.setenv("THREEDBUTLER_CONFIG_DIR", str(config))
    dialogs = []
    monkeypatch.setattr(cli, "show_error_dialog", dialogs.append)
    monkeypatch.setattr(sys, "stdout", sys.stdout)  # restored after the test
    monkeypatch.setattr(sys, "stderr", sys.stderr)
    return config / "3dbutler.log", dialogs


def test_log_file_written(launched, no_server):
    log, dialogs = launched
    assert cli.main(["--launched"]) == 0
    sys.stdout.flush()
    assert "3D Butler is running at http://127.0.0.1:8765/" in log.read_text(encoding="utf-8")
    assert dialogs == [] and len(no_server) == 2  # server and browser


def test_log_file_replaced_at_start(launched):
    log, _ = launched
    log.parent.mkdir(parents=True)
    log.write_text("old run\n", encoding="utf-8")
    cli.main(["--launched"])
    sys.stdout.flush()
    assert "old run" not in log.read_text(encoding="utf-8")


def test_port_used_by_other_program(launched, monkeypatch):
    """AC-9: the log file and a system dialog name the port."""
    log, dialogs = launched
    monkeypatch.setattr(cli, "probe_port", lambda host, port: "other")
    assert cli.main(["--launched"]) == 1
    sys.stderr.flush()
    assert "Port 8765 is used by another program" in log.read_text(encoding="utf-8")
    assert len(dialogs) == 1 and "8765" in dialogs[0]


def test_running_instance_keeps_its_log(launched, monkeypatch):
    """LCH-10: the browser opens on the running instance; its log file is not replaced."""
    log, dialogs = launched
    log.parent.mkdir(parents=True)
    log.write_text("running instance\n", encoding="utf-8")
    monkeypatch.setattr(cli, "probe_port", lambda host, port: "3dbutler")
    assert cli.main(["--launched"]) == 0
    assert log.read_text(encoding="utf-8") == "running instance\n"
    assert dialogs == []


def test_unexpected_error_reported(launched, monkeypatch):
    log, dialogs = launched

    def broken(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(cli, "run_server", broken)
    assert cli.main(["--launched"]) == 1
    sys.stderr.flush()
    assert "RuntimeError: boom" in log.read_text(encoding="utf-8")
    assert len(dialogs) == 1 and str(log) in dialogs[0]


def test_terminal_start_has_no_log(tmp_path, monkeypatch, no_server):
    """Without --launched nothing changes (SPEC-015)."""
    monkeypatch.setenv("THREEDBUTLER_CONFIG_DIR", str(tmp_path / "cfg"))
    cli.main([])
    assert not (tmp_path / "cfg" / "3dbutler.log").exists()


@pytest.mark.parametrize("platform", ["darwin", "win32"])
def test_dialog_command(platform):
    """LCH-09: macOS through osascript; quotes and backslashes are escaped."""
    from threedbutler.system import error_dialog_command
    command = error_dialog_command('Port "8765" \\ used', platform)
    if platform == "darwin":
        assert command[:2] == ["osascript", "-e"]
        assert 'display dialog "Port \\"8765\\" \\\\ used" with title "3D Butler"' in command[2]
    else:
        assert command is None  # Windows: a message box through the system library; Linux: test_step_8c


# --- the server can be stopped; the Dock on macOS (LCH-04, LCH-08, AC-7, Q-179) ---------------------------------------------

def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_server_stops_on_request(config_dir, library, mac):
    """AC-7: stop() ends the server after open requests (RUN-06)."""
    save_settings(config_dir, Settings(library))
    app = create_app(config_dir, cache_dir=config_dir / "cache", launchers=mac)
    server = cli.AppServer(app, "127.0.0.1", free_port())
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    assert app.state.quit == server.stop  # the web interface quits this server
    server.stop()
    thread.join(timeout=10)
    assert not thread.is_alive()


class FakeLoop:
    """Blocks in run() until stopped, like the macOS event loop; `action` plays the user's Dock choice."""

    def __init__(self, open_page, quit, action):
        self.open_page, self.quit, self.action = open_page, quit, action
        self.stopped = threading.Event()

    def run(self, on_ready):
        on_ready()
        self.action(self)
        assert self.stopped.wait(10), "the event loop was not stopped"

    def stop(self):
        self.stopped.set()


class FakeServer:
    def __init__(self):
        self.stopped = threading.Event()

    def run(self):
        self.stopped.wait(10)

    def stop(self):
        self.stopped.set()


def loop_playing(action, loops):
    def make_loop(open_page, quit):
        loops.append(FakeLoop(open_page, quit, action))
        return loops[-1]
    return make_loop


def test_serve_dock_quit():
    """LCH-04, AC-7: "Quit" in the Dock menu stops the server, then the event loop."""
    server, loops = FakeServer(), []
    cli.serve(server, "http://127.0.0.1:1/", loop_playing(lambda loop: loop.quit(), loops))
    assert server.stopped.is_set() and loops[0].stopped.is_set()


def test_serve_web_quit_ends_loop():
    """AC-7, LCH-08: when the server stops (web interface), the process ends too."""
    server, loops = FakeServer(), []
    cli.serve(server, "http://127.0.0.1:1/", loop_playing(lambda loop: server.stop(), loops))
    assert loops[0].stopped.is_set()


def test_serve_dock_click_opens_page(monkeypatch):
    """LCH-04, LCH-10: a click on the Dock icon opens the start page."""
    opened, loops = [], []
    monkeypatch.setattr(cli.webbrowser, "open", opened.append)
    cli.serve(FakeServer(), "http://127.0.0.1:1/",
              loop_playing(lambda loop: (loop.open_page(), loop.quit()), loops))
    assert opened == ["http://127.0.0.1:1/"]


def test_serve_without_loop():
    """Windows, Linux and a start from the terminal: the server runs alone (Q-179)."""
    server = FakeServer()
    threading.Timer(0.1, server.stop).start()
    cli.serve(server, "http://127.0.0.1:1/", None)
    assert server.stopped.is_set()


def test_serve_loop_failure_falls_back(capsys):
    server = FakeServer()

    def broken(open_page, quit):
        raise RuntimeError("no Dock here")

    threading.Timer(0.1, server.stop).start()
    cli.serve(server, "http://127.0.0.1:1/", broken)
    assert server.stopped.is_set()
    assert "The Dock integration is not available: no Dock here" in capsys.readouterr().err


@pytest.mark.parametrize("platform,launched,expected", [
    ("darwin", True, True), ("darwin", False, False), ("win32", True, False), ("linux", True, False)])
def test_event_loop_only_for_macos_launcher(platform, launched, expected):
    """Q-179: the Dock integration on macOS, for a start from the launcher; no tray icon anywhere."""
    from threedbutler.dock import event_loop_factory
    assert (event_loop_factory(platform, launched) is not None) == expected


def test_launched_start_uses_event_loop(launched, no_server):
    cli.main(["--launched"])
    assert [kwargs for args, kwargs in filter(lambda c: isinstance(c, tuple), no_server)] == [{"launched": True}]


def test_terminal_start_without_event_loop(tmp_path, monkeypatch, no_server):
    monkeypatch.setenv("THREEDBUTLER_CONFIG_DIR", str(tmp_path / "cfg"))
    cli.main([])
    assert [kwargs for args, kwargs in filter(lambda c: isinstance(c, tuple), no_server)] == [{"launched": False}]


def test_no_tray_dependencies():
    """Q-179: pystray and Pillow are gone; PyObjC only on macOS."""
    from importlib.metadata import requires
    names = {r.split(";")[0].split(">")[0].split("=")[0].split("<")[0].strip().lower(): r for r in requires("threedbutler")}
    assert "pystray" not in names and "pillow" not in names
    marker = names["pyobjc-framework-cocoa"].replace("'", '"')
    assert 'sys_platform == "darwin"' in marker


def test_runs_as_module():
    """AC-3: the launcher starts 3D Butler as a module."""
    result = subprocess.run([sys.executable, "-m", "threedbutler", "--version"], check=False, capture_output=True,
                            text=True, timeout=60)
    assert result.returncode == 0 and "3D Butler" in result.stdout


@pytest.mark.skipif(sys.platform != "darwin", reason="the application delegate exists on macOS only")
def test_mac_delegate():
    """RUN-06, LCH-10: the server starts with the event loop; a request to terminate stops the server
    first; the Dock icon opens the start page."""
    import AppKit

    from threedbutler.dock import _mac_delegate_class

    calls = []
    delegate = _mac_delegate_class().alloc().init()
    delegate.on_ready = lambda: calls.append("ready")
    delegate.on_quit = lambda: calls.append("quit")
    delegate.on_reopen = lambda: calls.append("open")
    delegate.terminating = False
    delegate.applicationDidFinishLaunching_(None)
    assert delegate.applicationShouldTerminate_(None) == AppKit.NSTerminateLater
    assert delegate.terminating
    assert not delegate.applicationShouldHandleReopen_hasVisibleWindows_(None, False)
    assert calls == ["ready", "quit", "open"]
