"""Starting 3D Butler with the command (specs/areas/settings.md, RUN-01 to RUN-10, WIN-09)."""

import errno
import http.server
import json
import re
import socket
import sys
import threading

import pytest
from conftest import free_port
from window_fakes import FakeWebview

import threedbutler
from threedbutler import cli, window
from threedbutler.settings import (
    Settings,
    load_settings,
    save_settings,
)

URL = "http://127.0.0.1:8765/"
BROKEN = '{"library_root": "/somewhere", "port": 90'


@pytest.fixture
def window_calls(monkeypatch):
    recorded = {"server": [], "browser": [], "window": [], "front": []}
    monkeypatch.setattr(cli, "run_server", lambda app, host, port, **kwargs: recorded["server"].append(port))
    monkeypatch.setattr(cli, "open_browser", lambda url: recorded["browser"].append(url))
    monkeypatch.setattr(cli, "run_window", lambda app, host, port, webview, **kwargs: recorded["window"].append(port))
    monkeypatch.setattr(cli, "probe_port", lambda host, port: "free")
    monkeypatch.setattr(window, "load_webview", lambda: FakeWebview())
    return recorded


@pytest.fixture
def calls(monkeypatch):
    """Replace server start and browser opening with recorders."""
    recorded = {"server": [], "browser": []}
    monkeypatch.setattr(cli, "run_server", lambda app, host, port, **kwargs: recorded["server"].append((app, host, port)))
    monkeypatch.setattr(cli, "open_browser", lambda url: recorded["browser"].append(url))
    monkeypatch.setattr(cli, "probe_port", lambda host, port: "free")
    return recorded


@pytest.fixture
def started(monkeypatch):
    """What a start would open; nothing is really started."""
    opened = []
    monkeypatch.setattr(cli, "run_server", lambda *args, **kwargs: opened.append("server"))
    monkeypatch.setattr(cli, "run_window", lambda *args, **kwargs: opened.append("window"))
    monkeypatch.setattr(cli, "open_browser", lambda url: opened.append("browser"))
    monkeypatch.setattr(cli, "request_front", lambda host, port: opened.append("front") or True)
    return opened


# --- window or browser (RUN-01, WIN-09) ---------------------------------------------------------------------

def test_window_by_default(window_calls, capsys):
    """RUN-01, AC-SET-13."""
    assert cli.main([]) == 0
    assert window_calls["window"] == [8765] and window_calls["browser"] == [] and window_calls["server"] == []
    out = capsys.readouterr().out
    assert "http://127.0.0.1:8765/" in out
    assert cli.window_stop_hint(sys.platform, launched=False) in out


def test_stop_hint_per_system():
    """RUN-01 with the window: closing quits on Windows and Linux; on macOS "Quit" in the Dock (WIN-04)."""
    assert cli.window_stop_hint("win32", launched=False) == (
        'Stop it by closing the window or with "Quit 3D Butler", or press Ctrl+C.')
    assert cli.window_stop_hint("darwin", launched=True) == 'Stop it with "Quit" in its Dock menu or with "Quit 3D Butler".'


def test_browser_option(window_calls):
    """RUN-01, AC-SET-13."""
    assert cli.main(["--browser"]) == 0
    assert window_calls["browser"] == [URL] and window_calls["server"] == [8765] and window_calls["window"] == []


def test_no_browser_starts_the_server_only(window_calls):
    """RUN-01, AC-SET-13."""
    assert cli.main(["--no-browser"]) == 0
    assert window_calls["server"] == [8765] and window_calls["browser"] == [] and window_calls["window"] == []


def test_options_exclude_each_other(window_calls, capsys):
    with pytest.raises(SystemExit):
        cli.main(["--browser", "--no-browser"])


def test_fall_back_to_the_browser(window_calls, monkeypatch, capsys):
    """WIN-09, AC-SET-13: the reason is printed (and so in the log file of a launched start)."""
    def unavailable():
        raise window.WindowUnavailable("no web view")

    monkeypatch.setattr(window, "load_webview", unavailable)
    assert cli.main([]) == 0
    assert window_calls["browser"] == [URL] and window_calls["server"] == [8765] and window_calls["window"] == []
    assert "The window is not available (no web view); 3D Butler opens in the browser." in capsys.readouterr().err


# --- the options (RUN-01, RUN-02, RUN-08) -------------------------------------------------------------------

def test_starts_server_on_loopback_and_opens_browser(calls, capsys):
    """RUN-01, RUN-02."""
    assert cli.main([]) == 0
    (_, host, port), = calls["server"]
    assert (host, port) == ("127.0.0.1", 8765)
    assert calls["browser"] == ["http://127.0.0.1:8765/"]
    out = capsys.readouterr().out
    assert "http://127.0.0.1:8765/" in out
    assert "Ctrl+C" in out


def test_port_option(calls):
    """RUN-02."""
    cli.main(["--port", "9001"])
    assert calls["server"][0][2] == 9001


def test_port_from_settings(calls, tmp_path, monkeypatch):
    """RUN-02."""
    monkeypatch.setenv("THREEDBUTLER_CONFIG_DIR", str(tmp_path / "cfg"))
    save_settings(tmp_path / "cfg", Settings(None, 9100))
    cli.main([])
    assert calls["server"][0][2] == 9100


def test_no_browser(calls, capsys):
    """RUN-01 AC-SET-13."""
    cli.main(["--no-browser"])
    assert calls["browser"] == []
    assert "http://127.0.0.1:8765/" in capsys.readouterr().out


def test_version(capsys):
    """RUN-08."""
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["--version"])
    assert exit_info.value.code == 0
    assert threedbutler.__version__ in capsys.readouterr().out


def test_help(capsys):
    """RUN-08, AC-SET-13."""
    with pytest.raises(SystemExit):
        cli.main(["--help"])
    out = capsys.readouterr().out
    for option in ("--port", "--browser", "--no-browser", "--library", "--version", "--create-launcher", "--remove-launcher"):
        assert re.search(rf"^  {option}\b", out, re.MULTILINE), option


# --- another library for this run (RUN-07) ------------------------------------------------------------------

def test_library_override_does_not_change_settings(calls, tmp_path, monkeypatch):
    """RUN-07 AC-SET-17."""
    monkeypatch.setenv("THREEDBUTLER_CONFIG_DIR", str(tmp_path / "cfg"))
    configured = tmp_path / "configured"
    configured.mkdir()
    override = tmp_path / "copy"
    override.mkdir()
    save_settings(tmp_path / "cfg", Settings(configured, 8765))
    cli.main(["--library", str(override), "--no-browser"])
    app = calls["server"][0][0]
    assert app.state.library_root == override
    assert load_settings(tmp_path / "cfg").library_root == configured


def test_library_option_refuses_missing_path(monkeypatch, tmp_path, capsys):
    """AC-SET-17 (RUN-07)."""
    started = []
    monkeypatch.setattr(cli, "run_server", lambda *a: started.append(a))
    monkeypatch.setattr(cli, "probe_port", lambda host, port: "free")
    monkeypatch.setattr(cli, "open_browser", lambda url: None)
    assert cli.main(["--library", str(tmp_path / "missing"), "--no-browser"]) == 1
    assert started == []
    assert str(tmp_path / "missing") in capsys.readouterr().err
    assert not (tmp_path / "missing").exists()


def test_a_library_for_this_run_while_3d_butler_is_running(started, monkeypatch, library, capsys):
    """AC-SET-18, Q-475."""
    monkeypatch.setattr(cli, "probe_port", lambda host, port: "3dbutler")
    assert cli.main(["--library", str(library)]) == 1
    message = capsys.readouterr().err
    assert "3D Butler is already running at http://127.0.0.1:8765/" in message and "--port <number>" in message
    assert started == []


# --- the port (RUN-10) --------------------------------------------------------------------------------------

def test_port_used_by_other_program(calls, monkeypatch, capsys):
    """AC-SET-15 (RUN-10)."""
    monkeypatch.setattr(cli, "probe_port", lambda host, port: "other")
    assert cli.main([]) == 1
    assert calls["server"] == []
    assert "8765" in capsys.readouterr().err


def test_probe_free_port():
    assert cli.probe_port("127.0.0.1", free_port()) == "free"


def test_probe_other_program():
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        server.listen()
        assert cli.probe_port("127.0.0.1", server.getsockname()[1]) == "other"


def test_probe_running_3dbutler():
    class Health(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            body = json.dumps({"app": "3dbutler"}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = http.server.HTTPServer(("127.0.0.1", 0), Health)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        assert cli.probe_port("127.0.0.1", server.server_address[1]) == "3dbutler"
    finally:
        server.shutdown()


@pytest.mark.parametrize("port", [99999, 0, -1, 65536])
def test_a_number_that_is_no_port(started, monkeypatch, config_dir, capsys, port):
    """AC-SET-16, Q-474."""
    message = (f"Port {port} cannot be used: a port is a number from 1 to 65535. "
               "Start with --port <number> to use a different one.")
    monkeypatch.setattr(cli, "probe_port", lambda host, port: pytest.fail("the port must not be tried"))
    assert cli.main([f"--port={port}"]) == 1
    assert capsys.readouterr().err.strip() == message
    monkeypatch.setenv("THREEDBUTLER_CONFIG_DIR", str(config_dir))
    save_settings(config_dir, Settings(None, port))
    assert cli.main([]) == 1
    output = capsys.readouterr()
    assert output.err.strip() == message and "is running" not in output.out
    assert started == []


def test_a_port_taken_by_a_program_that_does_not_answer(started, capsys):
    """AC-SET-15, Q-474."""
    with socket.socket() as other:
        other.bind(("127.0.0.1", 0))  # never listens
        port = other.getsockname()[1]
        assert cli.main(["--port", str(port)]) == 1
    output = capsys.readouterr()
    assert f"Port {port} is used by another program. Start with --port <number>" in output.err
    assert "is running" not in output.out and started == []


def test_a_port_that_is_not_allowed(started, monkeypatch, capsys):
    """RUN-10: e.g. port 80; imitated, since it depends on the system which ports are allowed."""
    class Refused(socket.socket):
        def bind(self, address):
            raise PermissionError(errno.EACCES, "Permission denied")

        def connect(self, address):
            raise ConnectionRefusedError(errno.ECONNREFUSED, "Connection refused")

    monkeypatch.setattr(socket, "socket", Refused)
    assert cli.main(["--port", "8099"]) == 1
    output = capsys.readouterr()
    assert output.err.strip() == ("Port 8099 cannot be used: Permission denied. "
                                  "Start with --port <number> to use a different one.")
    assert "is running" not in output.out and started == []


# --- a second start (RUN-05, WIN-02) ------------------------------------------------------------------------

def test_running_instance_is_reused(calls, monkeypatch, capsys):
    """RUN-05 AC-SET-14: an instance without a window (WIN-02) gets a browser tab."""
    monkeypatch.setattr(cli, "probe_port", lambda host, port: "3dbutler")
    monkeypatch.setattr(cli, "request_front", lambda host, port: False)  # never ask a real 3D Butler
    assert cli.main([]) == 0
    assert calls["server"] == []
    assert calls["browser"] == ["http://127.0.0.1:8765/"]


def test_running_instance_brings_its_window_to_front(window_calls, monkeypatch, capsys):
    """WIN-02, RUN-05, AC-SET-14."""
    monkeypatch.setattr(cli, "probe_port", lambda host, port: "3dbutler")
    monkeypatch.setattr(cli, "request_front", lambda host, port: window_calls["front"].append(port) or True)
    assert cli.main([]) == 0
    assert window_calls["front"] == [8765] and window_calls["browser"] == [] and window_calls["server"] == []


def test_running_instance_without_window_opens_browser(window_calls, monkeypatch):
    """RUN-05: an instance started with --browser or --no-browser has no window."""
    monkeypatch.setattr(cli, "probe_port", lambda host, port: "3dbutler")
    monkeypatch.setattr(cli, "request_front", lambda host, port: False)
    cli.main([])
    assert window_calls["browser"] == [URL]


def test_running_instance_with_browser_option(window_calls, monkeypatch):
    monkeypatch.setattr(cli, "probe_port", lambda host, port: "3dbutler")
    monkeypatch.setattr(cli, "request_front", lambda host, port: pytest.fail("not asked"))
    cli.main(["--browser"])
    assert window_calls["browser"] == [URL]


def test_request_front_reads_the_answer():
    """WIN-02: the second start asks the running instance over 127.0.0.1."""
    answers = []

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            answers.append(self.path)
            body = json.dumps({"window": True}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.handle_request, daemon=True).start()
    assert cli.request_front("127.0.0.1", server.server_address[1]) is True
    assert answers == ["/api/window/front"]
    server.server_close()


def test_request_front_without_answer_is_false():
    import socket
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    assert cli.request_front("127.0.0.1", port) is False


def test_a_running_3d_butler_says_so(client):
    """RUN-05: a second start recognizes it by this answer."""
    assert client.get("/api/health").json()["app"] == "3dbutler"


# --- damaged settings (SET-21) ------------------------------------------------------------------------------

def test_a_damaged_settings_file_does_not_prevent_the_start(started, monkeypatch, config_dir, capsys):
    """SET-21."""
    monkeypatch.setenv("THREEDBUTLER_CONFIG_DIR", str(config_dir))
    monkeypatch.setattr(cli, "probe_port", lambda host, port: "free")
    (config_dir / "settings.json").write_text(BROKEN, encoding="utf-8")
    assert cli.main(["--no-browser"]) == 0
    assert started == ["server"]
    message = capsys.readouterr().err
    assert "settings.json is damaged. " in message and "line 1" not in message
