"""Shared fixtures.

Tests never touch the user's real collection or real settings (CLAUDE.md):
every test gets a temporary library and a temporary configuration directory.
"""

import builtins
import io
import json
import os
import re
import socket
import sys
import threading
import time
import uuid
from pathlib import Path

import pytest
import uvicorn
from fastapi.testclient import TestClient

from threedbutler import cli
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
SIDECAR = "3dbutler.json"
GROUP_FILE = "3dbutler-group.json"
STL_BYTES = b"solid cube\nendsolid cube\n"

# NFR-10: folder names with leading or trailing spaces cannot be created on Windows.
NEEDS_SPACED_NAMES = pytest.mark.skipif(
    sys.platform == "win32", reason="Windows does not allow leading or trailing spaces in folder names")

# NFR-10: file names with characters such as ":" cannot be created on Windows.
NEEDS_RESERVED_CHARACTERS = pytest.mark.skipif(
    sys.platform == "win32", reason="Windows does not allow characters such as ':' in file names")


@pytest.fixture
def unreadable(monkeypatch):
    """Make reading the given files fail, on every platform (chmod has no effect on Windows)."""
    locked: set[str] = set()
    original = io.open

    def guarded_open(file, mode="r", *args, **kwargs):
        if isinstance(file, (str, os.PathLike)) and os.path.abspath(os.fspath(file)) in locked and "r" in mode:
            raise PermissionError(13, "Permission denied", os.fspath(file))
        return original(file, mode, *args, **kwargs)

    monkeypatch.setattr(io, "open", guarded_open)
    monkeypatch.setattr(builtins, "open", guarded_open)
    return lambda *paths: locked.update(os.path.abspath(p) for p in paths)


@pytest.fixture
def locked_folder(monkeypatch):
    """Make reading the given folders fail, on every platform: neither their content nor a file in them."""
    locked: set[str] = set()
    list_folder, status, open_file = os.scandir, os.stat, io.open

    def refuse(path, inside_only=False):
        if isinstance(path, (str, os.PathLike)):
            name = os.path.abspath(os.fspath(path))
            if any(name.startswith(each + os.sep) or name == each and not inside_only for each in locked):
                raise PermissionError(13, "Permission denied", os.fspath(path))

    def scandir(path="."):
        refuse(path)
        return list_folder(path)

    def stat(path, *args, **kwargs):
        refuse(path, inside_only=True)
        return status(path, *args, **kwargs)

    def guarded_open(file, *args, **kwargs):
        refuse(file)
        return open_file(file, *args, **kwargs)

    monkeypatch.setattr(os, "scandir", scandir)
    monkeypatch.setattr(os, "stat", stat)
    monkeypatch.setattr(io, "open", guarded_open)
    monkeypatch.setattr(builtins, "open", guarded_open)
    return lambda path: locked.add(os.path.abspath(path))


def make_model(root: Path, rel: str, title: str | None = None, files=("model.stl",), **fields) -> Path:
    """Create a model directory with a sidecar, as an existing library would have it."""
    directory = root / rel
    directory.mkdir(parents=True, exist_ok=True)
    for name in files:
        (directory / name).write_bytes(STL_BYTES)
    data = {
        "schema_version": 1,
        "id": fields.pop("id", str(uuid.uuid4())),
        "title": title if title is not None else Path(rel).name.strip(),
        "created_at": fields.pop("created_at", "2026-01-01T00:00:00+00:00"),
        "updated_at": fields.pop("updated_at", "2026-01-01T00:00:00+00:00"),
    }
    data.update(fields)
    (directory / SIDECAR).write_text(json.dumps(data, indent=2), encoding="utf-8")
    return directory


def make_group(root: Path, rel: str, id: str | None = None, **fields) -> Path:
    """Create a group directory with its record; make_model creates the members in it."""
    directory = root / rel
    directory.mkdir(parents=True, exist_ok=True)
    data = {"schema_version": 1, "id": id or str(uuid.uuid4()), "title": directory.name,
            "created_at": "2026-01-01T00:00:00+00:00", "updated_at": "2026-01-01T00:00:00+00:00", **fields}
    (directory / GROUP_FILE).write_text(json.dumps(data), encoding="utf-8")
    return directory


def put(root: Path, *names: str, content: bytes = STL_BYTES) -> Path:
    """Create files below root, with the folders they need and without any record."""
    root.mkdir(parents=True, exist_ok=True)
    for name in names:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_bytes(content)
    return root


def put_model(root: Path, rel: str, *names: str, **fields) -> Path:
    """Create a model whose files may lie in sub-folders."""
    return put(make_model(root, rel, files=(), **fields), *names)


def sidecar(directory: Path, name: str = SIDECAR) -> dict:
    """The record of a model, or of a group with GROUP_FILE as name."""
    return json.loads((directory / name).read_text(encoding="utf-8"))


def tree(root: Path) -> dict:
    """Folders and files below root with their contents; the times of folders change when a step is undone."""
    return {p.relative_to(root).as_posix(): p.read_bytes() if p.is_file() else None for p in root.rglob("*")}


def snapshot(root: Path) -> dict:
    """Paths, with "/" on every system, sizes and modification times of everything below root."""
    return {
        p.relative_to(root).as_posix(): (p.stat().st_size, p.stat().st_mtime_ns)
        for p in sorted(root.rglob("*"))
    }


def save_field(client, address: str, field: str, value: str):
    """INE-07: change one field in place, as the panel on the details page does (address: /models/<id>)."""
    stamp = client.get(f"{address}/fields/{field}").json()["fingerprint"]
    return client.post(f"{address}/fields/{field}", data={"value": value, "fingerprint": stamp})


def save_part_names(client, address: str, names: dict, fingerprint: str | None = None):
    """FED-04: save part names as the fields in the file table do (address: /models/<id>)."""
    stamp = fingerprint or client.get(f"{address}/part-names").json()["fingerprint"]
    return client.post(f"{address}/part-names", data={"fingerprint": stamp, "part_file": list(names),
                                                      "part_name": list(names.values())})


def rename_entry(client, address: str, title: str):
    """INE-08: rename a model or group, confirming the preview if there is one. Returns the last answer."""
    answer = save_field(client, address, "title", title)
    if "preview" not in answer.json():
        return answer
    hidden = dict(re.findall(r'<input type="hidden" name="(\w+)" value="([^"]*)">', client.get(answer.json()["preview"]).text))
    return client.post(f"{address}/rename", data=hidden, follow_redirects=False)


@pytest.fixture
def library(tmp_path: Path) -> Path:
    root = tmp_path / "library"
    root.mkdir()
    return root


@pytest.fixture
def config_dir(tmp_path: Path) -> Path:
    directory = tmp_path / "config"
    directory.mkdir()
    return directory


@pytest.fixture(autouse=True)
def isolated_config(tmp_path: Path, monkeypatch):
    """Make sure no test can read or write the real user configuration or cache."""
    monkeypatch.setenv("THREEDBUTLER_CONFIG_DIR", str(tmp_path / "isolated-config"))
    monkeypatch.setenv("THREEDBUTLER_CACHE_DIR", str(tmp_path / "isolated-cache"))  # LIB-09


@pytest.fixture(autouse=True)
def no_real_window(monkeypatch):
    """No test opens a real window; a start without --browser falls back to the browser
    (WIN-09) unless a test passes its own fake pywebview."""
    from threedbutler import window

    def unavailable():
        raise window.WindowUnavailable("tests never open a real window")

    monkeypatch.setattr(window, "load_webview", unavailable)


def client_for(config_dir: Path, library: Path | None = None, follow_redirects=True,
               raise_server_exceptions=True, **options) -> TestClient:
    """A client for 3D Butler with the settings in config_dir; a library is written to them first."""
    if library:
        save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir, **options), base_url=BASE, follow_redirects=follow_redirects,
                      raise_server_exceptions=raise_server_exceptions)


@pytest.fixture
def no_server(monkeypatch):
    """The command starts neither the server nor the browser; what it would start is recorded."""
    started = []
    monkeypatch.setattr(cli, "run_server", lambda *args, **kwargs: started.append((args, kwargs)))
    monkeypatch.setattr(cli, "open_browser", lambda url: started.append(url))
    monkeypatch.setattr(cli, "probe_port", lambda host, port: "free")
    return started


@pytest.fixture
def client(config_dir: Path, library: Path) -> TestClient:
    """3D Butler with the library of the test, as a browser sees it: redirects are followed."""
    return client_for(config_dir, library)


@pytest.fixture
def web(config_dir: Path, library: Path) -> TestClient:
    """As client, but a redirect is the answer itself."""
    return client_for(config_dir, library, follow_redirects=False)


class FakeOpener:
    """Records what would be opened or shown instead of starting a program."""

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
def opener() -> FakeOpener:
    return FakeOpener()


def import_page(client, end: str = "Import finished") -> str:
    """The page after an import in the background (ADD-28). The limit is far above what an import takes: on a busy
    computer a single write to the disk can take seconds."""
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        page = client.get("/models/bulk-import/progress").text
        if end in page:
            return page
        time.sleep(0.02)
    pytest.fail("the import does not end")


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def serve(tmp_path: Path):
    """Start 3D Butler for a test in the browser and return its address; it is stopped after the test.

    The settings are written to tmp_path / "config". Without a library there are none, as on a first start.
    """
    running = []

    def start(library: Path | None = None, opener=None, **settings) -> str:
        config = tmp_path / "config"
        if library:
            save_settings(config, Settings(library, **settings))
        app = create_app(config, opener=opener, cache_dir=tmp_path / "cache")
        port = free_port()
        server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        while not server.started:
            time.sleep(0.05)
        running.append((server, thread))
        return f"http://127.0.0.1:{port}"

    yield start
    for server, thread in running:
        server.should_exit = True
        thread.join(timeout=5)
