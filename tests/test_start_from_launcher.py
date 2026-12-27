"""Started from a launcher: the log and the dialogs of the system (specs/areas/settings.md, LCH-09)."""

import sys

import pytest

from threedbutler import cli, system
from threedbutler.settings import Settings, save_settings
from threedbutler.system import error_dialog_command


@pytest.fixture
def launched(tmp_path, monkeypatch, no_server):
    config = tmp_path / "cfg"
    monkeypatch.setenv("THREEDBUTLER_CONFIG_DIR", str(config))
    dialogs = []
    monkeypatch.setattr(cli, "show_error_dialog", dialogs.append)
    monkeypatch.setattr(sys, "stdout", sys.stdout)  # restored after the test
    monkeypatch.setattr(sys, "stderr", sys.stderr)
    return config / "3dbutler.log", dialogs


@pytest.fixture
def started(monkeypatch):
    """What a start would open; nothing is really started."""
    opened = []
    monkeypatch.setattr(cli, "run_server", lambda *args, **kwargs: opened.append("server"))
    monkeypatch.setattr(cli, "run_window", lambda *args, **kwargs: opened.append("window"))
    monkeypatch.setattr(cli, "open_browser", lambda url: opened.append("browser"))
    monkeypatch.setattr(cli, "request_front", lambda host, port: opened.append("front") or True)
    return opened


# --- the log (LCH-09) ---------------------------------------------------------------------------------------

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


def test_a_used_port_is_in_the_log_and_in_a_dialog(launched, monkeypatch):
    """AC-SET-15: the log file and a system dialog name the port."""
    log, dialogs = launched
    monkeypatch.setattr(cli, "probe_port", lambda host, port: "other")
    assert cli.main(["--launched"]) == 1
    sys.stderr.flush()
    assert "Port 8765 is used by another program" in log.read_text(encoding="utf-8")
    assert len(dialogs) == 1 and "8765" in dialogs[0]


def test_running_instance_keeps_its_log(launched, monkeypatch):
    """AC-SET-28 (LCH-09, RUN-05): the browser opens on the running instance; its log file is not replaced."""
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
    """LCH-09: only without a terminal."""
    monkeypatch.setenv("THREEDBUTLER_CONFIG_DIR", str(tmp_path / "cfg"))
    cli.main([])
    assert not (tmp_path / "cfg" / "3dbutler.log").exists()


# --- the dialog of the system (LCH-09) ----------------------------------------------------------------------

@pytest.mark.parametrize("platform", ["darwin", "win32"])
def test_dialog_command(platform):
    """LCH-09: macOS through osascript; quotes and backslashes are escaped."""
    from threedbutler.system import error_dialog_command
    command = error_dialog_command('Port "8765" \\ used', platform)
    if platform == "darwin":
        assert command[:2] == ["osascript", "-e"]
        assert 'display dialog "Port \\"8765\\" \\\\ used" with title "3D Butler"' in command[2]
    else:
        assert command is None  # Windows: a message box through the system library; Linux: below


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


def test_the_reason_is_shown_when_started_with_the_launcher(started, monkeypatch, config_dir):
    """AC-SET-15, LCH-09."""
    shown = []
    monkeypatch.setenv("THREEDBUTLER_CONFIG_DIR", str(config_dir))
    monkeypatch.setattr(cli, "show_error_dialog", shown.append)
    monkeypatch.setattr("sys.stdout", None)  # restored after the test; LaunchLog replaces both
    monkeypatch.setattr("sys.stderr", None)
    save_settings(config_dir, Settings(None, 99999))
    assert cli.main(["--launched"]) == 1
    assert "cannot start: port 99999 cannot be used: a port is a number from 1 to 65535. Details" in shown[0]
    assert "Port 99999 cannot be used" in (config_dir / "3dbutler.log").read_text(encoding="utf-8")


# --- the Dock on macOS (LCH-08, WIN-02) ---------------------------------------------------------------------

def test_launched_start_uses_event_loop(launched, no_server):
    cli.main(["--launched"])
    assert [kwargs for args, kwargs in filter(lambda c: isinstance(c, tuple), no_server)] == [{"launched": True}]


def test_terminal_start_without_event_loop(tmp_path, monkeypatch, no_server):
    monkeypatch.setenv("THREEDBUTLER_CONFIG_DIR", str(tmp_path / "cfg"))
    cli.main([])
    assert [kwargs for args, kwargs in filter(lambda c: isinstance(c, tuple), no_server)] == [{"launched": False}]
