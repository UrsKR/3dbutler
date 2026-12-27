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

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

SIDECAR = "3dbutler.json"
GROUP_FILE = "3dbutler-group.json"
STL_BYTES = b"solid cube\nendsolid cube\n"

# SPEC-028: folder names with leading or trailing spaces cannot be created on Windows.
NEEDS_SPACED_NAMES = pytest.mark.skipif(
    sys.platform == "win32", reason="Windows does not allow leading or trailing spaces in folder names")

# SPEC-028: file names with characters such as ":" cannot be created on Windows.
NEEDS_RESERVED_CHARACTERS = pytest.mark.skipif(
    sys.platform == "win32", reason="Windows does not allow characters such as ':' in file names")


@pytest.fixture
def unreadable(monkeypatch):
    """Make reading the given files fail, on every platform (SPEC-028; chmod has no effect on Windows)."""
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


def put(root: Path, *names: str) -> Path:
    """Create files below root, with the folders they need and without any record."""
    for name in names:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_bytes(STL_BYTES)
    return root


def snapshot(root: Path) -> dict:
    """Paths, sizes and modification times of everything below root."""
    return {
        str(p.relative_to(root)): (p.stat().st_size, p.stat().st_mtime_ns)
        for p in sorted(root.rglob("*"))
    }


def save_field(client, address: str, field: str, value: str):
    """SPEC-063: change one field in place, as the panel on the details page does (address: /models/<id>)."""
    stamp = client.get(f"{address}/fields/{field}").json()["fingerprint"]
    return client.post(f"{address}/fields/{field}", data={"value": value, "fingerprint": stamp})


def rename_entry(client, address: str, title: str):
    """SPEC-063 INE-08: rename a model or group, confirming the preview if there is one. Returns the last answer."""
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
    """SPEC-039 WIN-10: no test opens a real window; a start without --browser falls back to the browser
    (WIN-09) unless a test passes its own fake pywebview."""
    from threedbutler import window

    def unavailable():
        raise window.WindowUnavailable("tests never open a real window")

    monkeypatch.setattr(window, "load_webview", unavailable)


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
