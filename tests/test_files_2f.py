"""Step 2f: files on the details page (SPEC-003 FIL-05, FIL-05a, FIL-09, FIL-10, FIL-11;
SPEC-018 OTH-02, OTH-03; SPEC-006 DET-11)."""

import json
from pathlib import Path

import pytest
from conftest import STL_BYTES, make_model, snapshot
from fastapi.testclient import TestClient

from threedbutler import system
from threedbutler.files import add_files
from threedbutler.importer import UploadedFile
from threedbutler.settings import Settings, save_settings
from threedbutler.system import SystemOpener, is_program_file, open_command, reveal_command
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"


# --- platform layer (FIL-09, FIL-10; Windows and Linux simulated, P-03) ---------------------------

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


@pytest.mark.parametrize("name", ["setup.command", "Tool.app", "run.EXE", "x.bat", "x.cmd", "x.sh", "x.ps1",
                                  "x.msi", "x.jar", "x.scr", "x.vbs"])
def test_program_files(name):
    """FIL-11."""
    assert is_program_file(name)


@pytest.mark.parametrize("name", ["a.stl", "a.FCStd", "info.pdf", "parts.zip", "Printables.webloc", "README"])
def test_not_program_files(name):
    assert not is_program_file(name)


# --- adding files (FIL-05, FIL-05a) --------------------------------------------------------------

def uploads(tmp_path, *names):
    result = []
    for name in names:
        source = tmp_path / "upload" / Path(name.replace(":", "_")).name  # ":" is not allowed on Windows
        source.parent.mkdir(exist_ok=True)
        source.write_bytes(b"new " + name.encode())
        result.append(UploadedFile(name, source.open("rb")))
    return result


def test_add_files(library, tmp_path):
    """FIL-05 AC-3."""
    model = make_model(library, "A", files=("a.stl",))
    added = add_files(model, uploads(tmp_path, "b.3mf", "info.pdf"))
    assert added == ["b.3mf", "info.pdf"]
    assert (model / "b.3mf").read_bytes() == b"new b.3mf"


def test_add_never_overwrites(library, tmp_path):
    """FIL-05a AC-5; the sidecar is protected too, and a file of 3D Butler is not added (Q-427)."""
    model = make_model(library, "A", files=("clip.stl",))
    sidecar = (model / "3dbutler.json").read_bytes()
    added = add_files(model, uploads(tmp_path, "CLIP.stl", "3dbutler.json"))
    assert added == ["CLIP (2).stl"]
    assert (model / "clip.stl").read_bytes() == STL_BYTES
    assert (model / "3dbutler.json").read_bytes() == sidecar


def test_add_sanitizes_and_skips_hidden(library, tmp_path):
    model = make_model(library, "A")
    added = add_files(model, uploads(tmp_path, "a:b.stl", ".DS_Store") + [UploadedFile("../../evil.stl", (tmp_path / "upload" / "a_b.stl").open("rb"))])
    assert added == ["a-b.stl", "evil.stl"]
    assert not (library / "evil.stl").exists()


def test_add_failure_leaves_nothing(library, tmp_path, monkeypatch):
    """FIL-05a: if copying fails, none of the files of that action remain."""
    from threedbutler import files as files_module
    model = make_model(library, "A")
    before = snapshot(model)
    real_copy = files_module.shutil.copyfileobj
    calls = []

    def failing(*args, **kwargs):
        calls.append(1)
        if len(calls) == 2:
            raise OSError("disk full")
        return real_copy(*args, **kwargs)

    monkeypatch.setattr(files_module.shutil, "copyfileobj", failing)
    with pytest.raises(OSError):
        add_files(model, uploads(tmp_path, "b.stl", "c.stl"))
    assert snapshot(model) == before


def test_add_does_not_read_link_files(library, tmp_path):
    """FIL-05a: the record is not changed by adding files."""
    model = make_model(library, "A")
    before = (model / "3dbutler.json").read_bytes()
    add_files(model, uploads(tmp_path, "Printables.url"))
    assert (model / "3dbutler.json").read_bytes() == before


# --- web --------------------------------------------------------------------------------------------

class FakeOpener:
    def __init__(self, fail=False):
        self.calls, self.fail = [], fail

    def open(self, path):
        self._record("open", path)

    def reveal(self, path):
        self._record("reveal", path)

    def _record(self, action, path):
        if self.fail:
            raise FileNotFoundError("xdg-open")
        self.calls.append((action, path))


@pytest.fixture
def opener():
    return FakeOpener()


@pytest.fixture
def model(library):
    return make_model(library, "Home/Lid rack", id=ID, files=("lid.stl", "info.pdf", "setup.command"))


@pytest.fixture
def client(config_dir, library, model, opener):
    save_settings(config_dir, Settings(library, 8765))
    return TestClient(create_app(config_dir, opener=opener), base_url=BASE)


def test_details_offers_file_actions(client):
    """DET-11, FIL-11 AC-6."""
    page = client.get(f"/models/{ID}").text
    assert page.count('name="action" value="open"') == 2  # lid.stl, info.pdf; not setup.command
    assert page.count('name="action" value="reveal"') == 1  # FIL-09 AC-7: the folder only
    edit = client.get(f"/models/{ID}/edit").text  # SPEC-063 INE-26
    assert f'action="/models/{ID}/files"' in edit and 'type="file"' in edit


def test_open_file(client, opener, model):
    """FIL-10, OTH-02 AC-2."""
    response = client.post(f"/models/{ID}/file-action", data={"action": "open", "name": "info.pdf"}, follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == f"/models/{ID}"
    assert opener.calls == [("open", model / "info.pdf")]


def test_reveal_folder(client, opener, model):
    """FIL-09 AC-7."""
    response = client.post(f"/models/{ID}/file-action", data={"action": "reveal", "name": ""}, follow_redirects=False)
    assert response.status_code == 303
    assert opener.calls == [("reveal", model)]


def test_no_reveal_for_single_files(client, opener):
    """FIL-09: there is no per-file show."""
    response = client.post(f"/models/{ID}/file-action", data={"action": "reveal", "name": "lid.stl"})
    assert response.status_code == 400
    assert opener.calls == []


def test_program_file_cannot_be_opened(client, opener):
    """FIL-11."""
    response = client.post(f"/models/{ID}/file-action", data={"action": "open", "name": "setup.command"})
    assert response.status_code == 400
    assert opener.calls == []


@pytest.mark.parametrize("name", ["../other.stl", "missing.stl", "3dbutler.json", "/etc/hosts"])
def test_only_model_files_can_be_used(client, opener, name):
    """FIL-11: only files directly in the model directory."""
    response = client.post(f"/models/{ID}/file-action", data={"action": "open", "name": name})
    assert response.status_code == 404
    assert opener.calls == []


def test_unknown_action(client, opener):
    assert client.post(f"/models/{ID}/file-action", data={"action": "delete", "name": "lid.stl"}).status_code == 400
    assert opener.calls == []


def test_opener_failure_is_reported(config_dir, library, model):
    save_settings(config_dir, Settings(library, 8765))
    client = TestClient(create_app(config_dir, opener=FakeOpener(fail=True)), base_url=BASE)
    response = client.post(f"/models/{ID}/file-action", data={"action": "open", "name": "info.pdf"})
    assert response.status_code == 500
    assert "could not be opened" in response.text


def test_add_files_via_page(client, model):
    """FIL-05 AC-3, OTH-03."""
    response = client.post(f"/models/{ID}/files", files=[("files", ("lid.stl", b"other")), ("files", ("notes.txt", b"x"))],
                           follow_redirects=False)
    assert response.status_code == 303
    assert (model / "lid (2).stl").read_bytes() == b"other"
    page = client.get(f"/models/{ID}").text
    assert "lid (2).stl" in page and "notes.txt" in page


def test_add_without_files(client, model):
    before = snapshot(model)
    assert client.post(f"/models/{ID}/files", data={}).status_code == 400
    assert snapshot(model) == before


def test_file_actions_refuse_foreign_origin(client, opener, model):
    evil = {"Origin": "https://evil.example"}
    assert client.post(f"/models/{ID}/file-action", data={"action": "open", "name": "info.pdf"}, headers=evil).status_code == 403
    assert client.post(f"/models/{ID}/files", files=[("files", ("x.stl", b"x"))], headers=evil).status_code == 403
    assert opener.calls == [] and not (model / "x.stl").exists()


def test_unknown_model(client):
    assert client.post("/models/unknown/file-action", data={"action": "open", "name": "a"}).status_code == 404
    assert client.post("/models/unknown/files", files=[("files", ("x.stl", b"x"))]).status_code == 404


def test_sidecar_unchanged_by_actions(client, model):
    before = json.loads((model / "3dbutler.json").read_text())
    client.post(f"/models/{ID}/file-action", data={"action": "open", "name": "info.pdf"})
    assert json.loads((model / "3dbutler.json").read_text()) == before


def test_show_folder_is_above_the_file_lists(client):
    """DET-11: the folder button comes before the first file list."""
    page = client.get(f"/models/{ID}").text
    assert page.index('aria-label="Show folder in file manager"') < page.index('<table class="files"')
