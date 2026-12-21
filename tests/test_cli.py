"""SPEC-015 (RUN-01 to RUN-09)."""

import http.server
import json
import socket
import threading

import pytest

import threedbutler
from threedbutler import cli
from threedbutler.settings import Settings, load_settings, save_settings


@pytest.fixture
def calls(monkeypatch):
    """Replace server start and browser opening with recorders."""
    recorded = {"server": [], "browser": []}
    monkeypatch.setattr(cli, "run_server", lambda app, host, port, **kwargs: recorded["server"].append((app, host, port)))
    monkeypatch.setattr(cli, "open_browser", lambda url: recorded["browser"].append(url))
    monkeypatch.setattr(cli, "probe_port", lambda host, port: "free")
    return recorded


def test_starts_server_on_loopback_and_opens_browser(calls, capsys):
    """RUN-01, RUN-02, RUN-04, NFR-07."""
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
    """RUN-02 / SET-08."""
    monkeypatch.setenv("THREEDBUTLER_CONFIG_DIR", str(tmp_path / "cfg"))
    save_settings(tmp_path / "cfg", Settings(None, 9100))
    cli.main([])
    assert calls["server"][0][2] == 9100


def test_no_browser(calls, capsys):
    """RUN-03 AC-2."""
    cli.main(["--no-browser"])
    assert calls["browser"] == []
    assert "http://127.0.0.1:8765/" in capsys.readouterr().out


def test_library_override_does_not_change_settings(calls, tmp_path, monkeypatch):
    """RUN-07 AC-4."""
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


def test_running_instance_is_reused(calls, monkeypatch, capsys):
    """RUN-05 AC-3: an instance without a window (SPEC-039 WIN-02) gets a browser tab."""
    monkeypatch.setattr(cli, "probe_port", lambda host, port: "3dbutler")
    monkeypatch.setattr(cli, "request_front", lambda host, port: False)  # never ask a real 3D Butler
    assert cli.main([]) == 0
    assert calls["server"] == []
    assert calls["browser"] == ["http://127.0.0.1:8765/"]


def test_port_used_by_other_program(calls, monkeypatch, capsys):
    """RUN-05."""
    monkeypatch.setattr(cli, "probe_port", lambda host, port: "other")
    assert cli.main([]) == 1
    assert calls["server"] == []
    assert "8765" in capsys.readouterr().err


def test_version(capsys):
    """RUN-08."""
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["--version"])
    assert exit_info.value.code == 0
    assert threedbutler.__version__ in capsys.readouterr().out


def test_help(capsys):
    """RUN-08."""
    with pytest.raises(SystemExit):
        cli.main(["--help"])
    out = capsys.readouterr().out
    for option in ("--port", "--no-browser", "--library"):
        assert option in out


# --- probe_port against real sockets ---------------------------------------------------

def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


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
