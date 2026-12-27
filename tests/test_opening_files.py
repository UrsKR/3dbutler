"""Opening files and showing the folder (specs/areas/file-types.md, FIL-09 to FIL-11)."""

import json
import subprocess
from pathlib import Path

import pytest
from conftest import STL_BYTES, FakeOpener, client_for, make_model, put_model
from meshes import f3d, fcstd, png_image

from threedbutler import system
from threedbutler.system import SystemOpener, is_program_file, open_command, reveal_command

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
PICTURE = png_image()
HOOK = "7a1d2c3e-13ab-4c0d-9e2f-3a1b0c9d8e21"


@pytest.fixture
def model(library):
    return make_model(library, "Home/Lid rack", id=ID, files=("lid.stl", "info.pdf", "setup.command"))


@pytest.fixture
def rack_client(config_dir, library, model, opener):
    return client_for(config_dir, library, opener=opener)


def model_dir(library, *names):
    directory = make_model(library, "Box", id=ID, files=())
    for name in names:
        if name.lower().endswith(".fcstd"):
            fcstd(directory / name, PICTURE)
        elif name.lower().endswith((".f3d", ".f3z")):
            f3d(directory / name, PICTURE)
        else:
            (directory / name).write_bytes(STL_BYTES)
    return directory


class Process:
    def __init__(self, code):
        self.code = code

    def wait(self, timeout=None):
        assert timeout is not None and timeout <= 1
        if self.code is None:
            raise subprocess.TimeoutExpired("open", timeout)
        return self.code


# --- the commands of each system (FIL-09, FIL-10) -----------------------------------------------------------

def test_open_commands():
    f = Path("/lib/A/a.stl")
    assert open_command(f, "darwin") == ["open", str(f)]
    assert open_command(f, "linux") == ["xdg-open", str(f)]
    assert open_command(f, "win32") is None  # os.startfile


def test_reveal_commands(tmp_path):
    """FIL-09: the model directory is opened in the file manager (no per-file selection)."""
    assert reveal_command(tmp_path, "darwin") == ["open", str(tmp_path)]
    assert reveal_command(tmp_path, "win32") == ["explorer", str(tmp_path)]
    assert reveal_command(tmp_path, "linux") == ["xdg-open", str(tmp_path)]


def test_system_opener_starts_the_command(monkeypatch, tmp_path):
    started = []

    class Done:
        def __init__(self, argv, **kwargs):
            started.append((argv, kwargs))

        def wait(self, timeout=None):
            return 0

    monkeypatch.setattr(system.subprocess, "Popen", Done)
    SystemOpener(platform="darwin").open(tmp_path / "a.stl")
    argv, kwargs = started[0]
    assert argv == ["open", str(tmp_path / "a.stl")]
    assert kwargs.get("start_new_session") is True


def test_system_opener_windows_uses_startfile(monkeypatch, tmp_path):
    opened = []
    monkeypatch.setattr(system.os, "startfile", lambda p: opened.append(p), raising=False)
    SystemOpener(platform="win32").open(tmp_path / "a.stl")
    assert opened == [str(tmp_path / "a.stl")]


# --- programs are not opened (FIL-11) -----------------------------------------------------------------------

@pytest.mark.parametrize("name", [
    "x.bat", "x.cmd", "run.EXE", "x.msi", "x.ps1", "x.scr", "x.vbs", "a.js", "a.hta", "a.py",  # Windows
    "a.PIF", "a.vbe", "a.wsf", "a.reg", "a.msc", "a.cpl",  # Windows
    "Tool.app", "setup.command", "a.tool", "a.terminal", "a.zsh", "a.mpkg", "a.workflow",  # macOS
    "a.desktop", "a.deb", "a.rpm",  # Linux
    "x.jar", "x.sh", "a.bash"])  # several systems
def test_programs_and_scripts(name):
    """AC-TYP-06."""
    assert is_program_file(name)


@pytest.mark.parametrize("name", ["a.stl", "a.FCStd", "info.pdf", "Printables.webloc", "README", "LICENSE",
                                  "manual", "site.url", "site.webloc", "box.scad", "box.gcode", "notes.txt",
                                  "page.html", "parts.zip", "photo.jpg"])
def test_files_that_can_be_opened(name):
    """FIL-10; only the extension counts (user, 2026-12-26)."""
    assert not is_program_file(name)


def test_program_file_cannot_be_opened(rack_client, opener):
    """FIL-11."""
    response = rack_client.post(f"/models/{ID}/file-action", data={"action": "open", "name": "setup.command"})
    assert response.status_code == 400
    assert opener.calls == []


# --- from the page of a model -------------------------------------------------------------------------------

def test_details_offers_file_actions(rack_client):
    """DET-11, FIL-11 AC-TYP-06."""
    page = rack_client.get(f"/models/{ID}").text
    assert page.count('name="action" value="open"') == 2  # lid.stl, info.pdf; not setup.command
    assert page.count('name="action" value="reveal"') == 1  # FIL-09 AC-TYP-07: the folder only
    edit = rack_client.get(f"/models/{ID}/edit").text  # INE-26
    assert f'action="/models/{ID}/files"' in edit and 'type="file"' in edit


def test_open_file(rack_client, opener, model):
    """FIL-10 AC-TYP-05."""
    response = rack_client.post(f"/models/{ID}/file-action", data={"action": "open", "name": "info.pdf"}, follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == f"/models/{ID}"
    assert opener.calls == [("open", model / "info.pdf")]


def test_reveal_folder(rack_client, opener, model):
    """FIL-09 AC-TYP-07."""
    response = rack_client.post(f"/models/{ID}/file-action", data={"action": "reveal", "name": ""}, follow_redirects=False)
    assert response.status_code == 303
    assert opener.calls == [("reveal", model)]


def test_no_reveal_for_single_files(rack_client, opener):
    """FIL-09: there is no per-file show."""
    response = rack_client.post(f"/models/{ID}/file-action", data={"action": "reveal", "name": "lid.stl"})
    assert response.status_code == 400
    assert opener.calls == []


@pytest.mark.parametrize("name", ["../other.stl", "missing.stl", "3dbutler.json", "/etc/hosts"])
def test_only_model_files_can_be_used(rack_client, opener, name):
    """FIL-11: only files directly in the model directory."""
    response = rack_client.post(f"/models/{ID}/file-action", data={"action": "open", "name": name})
    assert response.status_code == 404
    assert opener.calls == []


def test_unknown_file_action(rack_client, opener):
    assert rack_client.post(f"/models/{ID}/file-action", data={"action": "delete", "name": "lid.stl"}).status_code == 400
    assert opener.calls == []


def test_file_actions_refuse_foreign_origin(rack_client, opener, model):
    evil = {"Origin": "https://evil.example"}
    assert rack_client.post(f"/models/{ID}/file-action", data={"action": "open", "name": "info.pdf"}, headers=evil).status_code == 403
    assert rack_client.post(f"/models/{ID}/files", files=[("files", ("x.stl", b"x"))], headers=evil).status_code == 403
    assert opener.calls == [] and not (model / "x.stl").exists()


def test_file_actions_of_an_unknown_model(rack_client):
    assert rack_client.post("/models/unknown/file-action", data={"action": "open", "name": "a"}).status_code == 404
    assert rack_client.post("/models/unknown/files", files=[("files", ("x.stl", b"x"))]).status_code == 404


def test_sidecar_unchanged_by_actions(rack_client, model):
    before = json.loads((model / "3dbutler.json").read_text())
    rack_client.post(f"/models/{ID}/file-action", data={"action": "open", "name": "info.pdf"})
    assert json.loads((model / "3dbutler.json").read_text()) == before


@pytest.mark.parametrize("name", ["box.scad", "box.f3d", "box.f3z"])
def test_open_openscad_and_fusion_files(config_dir, library, name):
    opener = FakeOpener()
    client = client_for(config_dir, library, opener=opener)
    directory = model_dir(library, name)
    assert f'aria-label="Open {name}"' in client.get(f"/models/{ID}").text
    client.post(f"/models/{ID}/file-action", data={"action": "open", "name": name}, follow_redirects=False)
    assert opener.calls == [("open", directory / name)]


def test_opening_a_file_in_a_sub_folder(library, config_dir):
    opened = []

    class Opener:
        def open(self, path):
            opened.append(path)

        reveal = open

    directory = put_model(library, "Knight", "knight.stl", "Base/a.stl", id=ID)
    web = client_for(config_dir, library, opener=Opener())
    web.post(f"/models/{ID}/file-action", data={"action": "open", "name": "Base/a.stl"})
    assert opened == [directory / "Base" / "a.stl"]


# --- no program for a file (FIL-10, Q-408) ------------------------------------------------------------------

def test_opener_failure_is_reported(config_dir, library, model):
    rack_client = client_for(config_dir, library, opener=FakeOpener(fail=True))
    response = rack_client.post(f"/models/{ID}/file-action", data={"action": "open", "name": "info.pdf"})
    assert response.status_code == 500
    assert "could not be opened" in response.text


@pytest.mark.parametrize("platform", ["darwin", "linux"])
def test_no_program_is_reported(monkeypatch, tmp_path, platform):
    """AC-TYP-14."""
    monkeypatch.setattr(system.subprocess, "Popen", lambda *a, **k: Process(1))
    with pytest.raises(OSError, match="no program is set up"):
        SystemOpener(platform).open(tmp_path / "box.f3z")


@pytest.mark.parametrize("code", [0, None])
def test_opened_or_still_running_is_no_error(monkeypatch, tmp_path, code):
    """AC-TYP-14: the command may run as long as the program does."""
    monkeypatch.setattr(system.subprocess, "Popen", lambda *a, **k: Process(code))
    SystemOpener("linux").open(tmp_path / "box.f3z")


def test_showing_a_folder_ignores_the_answer(monkeypatch, tmp_path):
    """FIL-09: the Explorer of Windows does not report success reliably."""
    monkeypatch.setattr(system.subprocess, "Popen", lambda *a, **k: Process(1))
    SystemOpener("win32").reveal(tmp_path)


def test_message_on_the_page(monkeypatch, client, library):
    """AC-TYP-14."""
    make_model(library, "Hook", id=HOOK, files=("box.f3z",))
    client.post("/rescan", data={"next": "/"})
    monkeypatch.setattr(system, "open_command", lambda path, platform=None: ["open", str(path)])
    monkeypatch.setattr(system.subprocess, "Popen", lambda *a, **k: Process(1))
    page = client.post(f"/models/{HOOK}/file-action", data={"action": "open", "name": "box.f3z"}).text
    assert ("box.f3z could not be opened: no program is set up for this type of file, or the program could not be "
            "started.") in page
