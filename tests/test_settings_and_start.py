"""Settings, start, window (specs/areas/settings.md): the corrections of version 1.4.10 (Q-470 to Q-477)."""

import errno
import json
import os
import re
import socket
from pathlib import Path

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler import cli
from threedbutler.settings import Settings, load_settings, save_settings
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
COMPLETE = "Please enter the complete path."


def client_for(config_dir, **options):
    return TestClient(create_app(config_dir, **options), base_url=BASE, follow_redirects=False)


@pytest.fixture
def web(library, config_dir):
    make_model(library, "Hook", title="Hook")
    save_settings(config_dir, Settings(library_root=library))
    return client_for(config_dir)


@pytest.fixture
def not_writable(monkeypatch):
    """The settings file cannot be replaced, on every platform."""
    replace = os.replace

    def refuse(source, target):
        if Path(source).name.startswith(".settings-"):
            raise PermissionError(errno.EACCES, "Permission denied", str(target))
        return replace(source, target)

    monkeypatch.setattr(os, "replace", refuse)


# --- the path of the library folder (SET-07, SET-17) -----------------------------------------

@pytest.mark.parametrize("path", ["Models", "../Models", "./Models", "~nobody-of-this-name-3db/../Models"])
def test_an_incomplete_path_is_refused(web, config_dir, library, tmp_path, monkeypatch, path):
    """AC-SET-05, Q-470."""
    start = tmp_path / "started" / "here"
    start.mkdir(parents=True)
    monkeypatch.chdir(start)
    if path.startswith("~"):  # Windows guesses the home folder of another user
        monkeypatch.setattr(os.path, "expanduser", lambda text: text)
    assert web.get("/api/validate", params={"field": "library_root", "path": path}).json() == {
        "error": COMPLETE, "notice": None}
    answer = web.post("/settings", data={"library_root": path})
    assert answer.status_code == 400 and COMPLETE in answer.text
    assert load_settings(config_dir).library_root == library
    assert list(start.iterdir()) == [] and [p.name for p in start.parent.iterdir()] == ["here"]


def test_the_home_folder_can_be_shortened(web, config_dir, tmp_path, monkeypatch):
    """AC-SET-05."""
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    answer = web.get("/api/validate", params={"field": "library_root", "path": "~/Models"}).json()
    assert answer["error"] is None and str(tmp_path / "Models") in answer["notice"]
    assert web.post("/settings", data={"library_root": "~/Models"}).status_code == 303
    assert load_settings(config_dir).library_root == tmp_path / "Models"


def test_a_folder_that_cannot_be_read_is_refused(web, config_dir, library, tmp_path, locked_folder):
    """AC-SET-08, Q-473."""
    closed = tmp_path / "closed"
    closed.mkdir()
    locked_folder(closed)
    message = f"The folder {closed} cannot be read: Permission denied."
    assert web.get("/api/validate", params={"field": "library_root", "path": str(closed)}).json()["error"] == message
    answer = web.post("/settings", data={"library_root": str(closed)})
    assert answer.status_code == 400 and message in answer.text
    assert load_settings(config_dir).library_root == library


@pytest.mark.parametrize("seen_before", [True, False])
def test_a_library_that_can_no_longer_be_read(web, library, locked_folder, seen_before):
    """AC-SET-08, LIB-11, Q-473."""
    if seen_before:
        assert "Hook" in web.get("/").text
    locked_folder(library)
    answer = web.get("/")
    assert answer.status_code == 503
    text = " ".join(answer.text.split())
    assert f"The library folder <code>{library}</code> cannot be read: Permission denied." in text
    assert "Is the drive connected?" not in text and "Create it" not in text and "Try again" in text


# --- the settings file (SET-20, SET-21) ------------------------------------------------------

def test_settings_that_cannot_be_saved(web, config_dir, library, tmp_path, not_writable):
    """AC-SET-02, Q-472."""
    wanted = tmp_path / "new" / "Models"
    answer = web.post("/settings", data={"library_root": str(wanted), "appearance": "dark"})
    assert answer.status_code == 400
    assert "The settings could not be saved: Permission denied" in answer.text
    assert f'value="{wanted}"' in answer.text and 'value="dark" checked' in answer.text
    assert "<h1>Settings</h1>" in answer.text
    assert not (tmp_path / "new").exists()
    assert load_settings(config_dir).library_root == library
    assert [p.name for p in config_dir.iterdir()] == ["settings.json"]


def test_a_folder_that_was_there_stays_if_the_settings_cannot_be_saved(web, tmp_path, not_writable):
    (tmp_path / "other").mkdir()
    assert web.post("/settings", data={"library_root": str(tmp_path / "other")}).status_code == 400
    assert (tmp_path / "other").is_dir()


def test_the_first_settings_cannot_be_saved(config_dir, tmp_path, not_writable):
    """AC-SET-02: the welcome page stays."""
    answer = client_for(config_dir).post("/settings", data={"library_root": str(tmp_path / "Models")})
    assert answer.status_code == 400
    assert "Welcome to 3D Butler" in answer.text and "The settings could not be saved: Permission denied" in answer.text
    assert not (tmp_path / "Models").exists()


def test_a_refused_path_on_the_first_start_stays_on_the_welcome_page(config_dir, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # if the path were accepted, the folder would be created here
    answer = client_for(config_dir).post("/settings", data={"library_root": "Models"})
    assert answer.status_code == 400 and "Welcome to 3D Butler" in answer.text and COMPLETE in answer.text


BROKEN = '{"library_root": "/somewhere", "port": 90'


def test_a_damaged_settings_file(config_dir, library):
    """AC-SET-03, Q-471."""
    make_model(library, "Hook", title="Hook")
    path = config_dir / "settings.json"
    path.write_text(BROKEN, encoding="utf-8")
    web = client_for(config_dir)
    assert web.get("/").headers["location"] == "/settings"
    assert web.get("/setup").headers["location"] == "/settings"
    page = web.get("/settings").text
    assert f"The settings file {path} is damaged." in page and "settings-damaged.json" in page
    assert "line 1" not in page and "column" not in page
    assert web.post("/settings", data={"library_root": str(library)}).status_code == 303
    assert "Hook" in web.get("/").text
    assert (config_dir / "settings-damaged.json").read_text(encoding="utf-8") == BROKEN
    assert json.loads(path.read_text(encoding="utf-8"))["library_root"] == str(library)


def test_a_damaged_settings_file_stays_in_place_if_saving_fails(config_dir, library, not_writable):
    """SET-20: nothing is changed."""
    (config_dir / "settings.json").write_text(BROKEN, encoding="utf-8")
    assert client_for(config_dir).post("/settings", data={"library_root": str(library)}).status_code == 400
    assert [p.name for p in config_dir.iterdir()] == ["settings.json"]
    assert (config_dir / "settings.json").read_text(encoding="utf-8") == BROKEN


def test_a_good_settings_file_is_simply_replaced(web, config_dir, library):
    web.post("/settings", data={"library_root": str(library), "appearance": "dark"})
    assert [p.name for p in config_dir.iterdir()] == ["settings.json"]


# --- where the welcome page and the settings lead (SET-05) -------------------------------------

def test_before_the_first_start_is_done(config_dir, library):
    """AC-SET-04, Q-476."""
    web = client_for(config_dir)
    for address in ("/", "/keywords", "/settings"):
        assert web.get(address).headers.get("location") == "/setup", address
    assert "Welcome to 3D Butler" in web.get("/setup").text
    assert web.post("/settings", data={"library_root": str(library)}).headers["location"] == "/"
    assert web.get("/setup").headers.get("location") == "/"
    assert "<h1>Settings</h1>" in web.get("/settings").text


def test_with_a_library_for_this_run_only(config_dir, library):
    """RUN-07, Q-476: nothing is chosen in the settings, but there is a library."""
    web = client_for(config_dir, library_override=library)
    assert web.get("/setup").headers.get("location") == "/"
    assert "started with --library" in web.get("/settings").text


# --- the port (RUN-10) and --library (RUN-07) --------------------------------------------------

@pytest.fixture
def started(monkeypatch):
    """What a start would open; nothing is really started."""
    opened = []
    monkeypatch.setattr(cli, "run_server", lambda *args, **kwargs: opened.append("server"))
    monkeypatch.setattr(cli, "run_window", lambda *args, **kwargs: opened.append("window"))
    monkeypatch.setattr(cli, "open_browser", lambda url: opened.append("browser"))
    monkeypatch.setattr(cli, "request_front", lambda host, port: opened.append("front") or True)
    return opened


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


def test_a_library_for_this_run_while_3d_butler_is_running(started, monkeypatch, library, capsys):
    """AC-SET-18, Q-475."""
    monkeypatch.setattr(cli, "probe_port", lambda host, port: "3dbutler")
    assert cli.main(["--library", str(library)]) == 1
    message = capsys.readouterr().err
    assert "3D Butler is already running at http://127.0.0.1:8765/" in message and "--port <number>" in message
    assert started == []


def test_a_damaged_settings_file_does_not_prevent_the_start(started, monkeypatch, config_dir, capsys):
    """SET-21."""
    monkeypatch.setenv("THREEDBUTLER_CONFIG_DIR", str(config_dir))
    monkeypatch.setattr(cli, "probe_port", lambda host, port: "free")
    (config_dir / "settings.json").write_text(BROKEN, encoding="utf-8")
    assert cli.main(["--no-browser"]) == 0
    assert started == ["server"]
    message = capsys.readouterr().err
    assert "settings.json is damaged. " in message and "line 1" not in message


# --- "folder", not "directory" (Q-477) -----------------------------------------------------------

def visible(page: str) -> str:
    """The text of a page, without its scripts and tags."""
    return re.sub(r"<[^>]*>", " ", re.sub(r"<(script|style)\b.*?</\1>", " ", page, flags=re.DOTALL))


def test_the_pages_say_folder(web, config_dir, library, tmp_path, capsys):
    """Q-477."""
    (tmp_path / "file.txt").write_text("x", encoding="utf-8")
    (tmp_path / "empty").mkdir()
    pages = [web.get("/settings").text, client_for(tmp_path / "empty").get("/setup").text,
             client_for(config_dir, library_override=tmp_path / "gone").get("/").text]
    pages += [web.post("/settings", data={"library_root": str(p)}).text
              for p in ("", tmp_path / "file.txt", tmp_path / "file.txt" / "lib")]
    pages.append(web.get(re.search(r'href="(/models/[0-9a-f-]+)"', web.get("/").text).group(1)).text)
    pages.append(web.get("/api/validate", params={"field": "library_root", "path": str(tmp_path / "new")}).text)
    pages.append(web.post("/api/picker/folder", data={"path": str(tmp_path / "gone"), "name": "A"}).text)
    save_settings(config_dir, Settings(library_root=tmp_path / "gone"))
    pages.append(web.get("/").text)
    with pytest.raises(SystemExit):
        cli.main(["--help"])
    pages.append(capsys.readouterr().out)
    cli.main(["--library", str(tmp_path / "gone")])
    pages.append(capsys.readouterr().err)
    for page in pages:
        assert "folder" in visible(page).lower()
        assert not re.search("director(y|ies)", visible(page), re.IGNORECASE), visible(page)
