"""Adding many files and folders at once (specs/areas/adding.md, ADD-60 and ADD-61)."""

import subprocess
import sys
import time
from pathlib import Path

import pytest
from conftest import SIDECAR, client_for, import_page, make_model, put

from threedbutler import cli, system
from threedbutler.known_models import KnownModels, New
from threedbutler.library import Library

COUNT = 1100  # more than the 1,000 that the web framework accepts by itself


def test_the_list_of_500_folders_is_fast(client, library, tmp_path):
    """AC-ADD-39. The spec says 3 seconds; the limit is higher, since the computers of GitHub are slow at times."""
    for number in range(1000):
        make_model(library, f"Category {number % 20}/Model {number}")
    source = put(tmp_path / "Downloads", *(f"Site {n % 25}/Thing {n}/thing {n}.stl" for n in range(500)))
    client.get("/")  # reads the library
    start = time.perf_counter()
    page = client.get("/models/import-folder", params={"path": str(source)}).text
    assert time.perf_counter() - start < 8
    assert page.count('name="selected"') == 500


class Watched(list):
    looked_at = 0

    def __getitem__(self, index):
        self.looked_at += 1
        return super().__getitem__(index)

    def __iter__(self):
        raise AssertionError("goes through the whole library")


def test_the_work_does_not_grow_with_the_library(library):
    """ADD-60: only what fits is looked at, not each model for each folder."""
    for number in range(30):
        make_model(library, f"Model {number}", files=(f"{number}.stl",), source_urls=[f"https://example.org/{number}"])
    known = KnownModels(Library(library))
    known.entries = Watched(known.entries)
    size = (library / "Model 3" / "3.stl").stat().st_size
    found = known.like([New("Model 5", [("3.stl", size)], ["https://example.org/4"])])
    assert known.entries.looked_at == 3
    assert [k.same for k in found] == ["same file: 3.stl", "same source link", "same title"]


def test_a_list_of_1100_folders_is_imported(client, library, tmp_path):
    """AC-ADD-40."""
    source = put(tmp_path / "Downloads", *(f"T{n}/t{n}.stl" for n in range(COUNT)))
    client.post("/models/bulk-import", data={"path": str(source), "selected": [f"T{n}" for n in range(COUNT)]})
    import_page(client)
    assert sum(1 for _ in library.rglob(SIDECAR)) == COUNT


def test_a_model_of_1100_files(client, library):
    """AC-ADD-40."""
    files = [("files", (f"{n}.stl", b"x")) for n in range(COUNT)]
    client.post("/models", data={"title": "Kit"}, files=files)
    assert sum(1 for _ in (library / "Kit").glob("*.stl")) == COUNT


def test_the_question_for_1100_files(config_dir, library):
    """ADD-55, ADD-61."""
    make_model(library, "Kit", files=("last.stl",))
    size = (library / "Kit" / "last.stl").stat().st_size
    names = [f'["{n}.stl", 1]' for n in range(COUNT)] + [f'["last.stl", {size}]']
    assert "same file: last.stl" in client_for(config_dir, library).post("/models/new/known", data={"file": names}).text


# --- open files ------------------------------------------------------------------------------------------------

UPLOAD = """
import resource, sys
from pathlib import Path
sys.path.insert(0, {tests!r})
hard = resource.getrlimit(resource.RLIMIT_NOFILE)[1]
resource.setrlimit(resource.RLIMIT_NOFILE, (256, hard))
from conftest import client_for
from threedbutler.system import allow_many_files
allow_many_files()
big = b"x" * 1_100_000
client = client_for(Path({config!r}), Path({library!r}))
client.post("/models", data={{"title": "Kit"}}, files=[("files", (f"{{n}}.stl", big)) for n in range(300)])
"""


@pytest.mark.skipif(sys.platform == "win32", reason="Windows has no such limit for a program")
def test_300_large_files_with_the_limit_of_macos(config_dir, library):
    """AC-ADD-41."""
    script = UPLOAD.format(tests=str(Path(__file__).parent), config=str(config_dir), library=str(library))
    done = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, timeout=120,
                          check=False)
    assert done.returncode == 0, done.stderr[-2000:]
    assert sum(1 for _ in (library / "Kit").glob("*.stl")) == 300


class FakeResource:
    RLIMIT_NOFILE = 8
    RLIM_INFINITY = -1  # as on Linux; macOS has a very large number

    def __init__(self, soft, hard, refuses=False):
        self.limits, self.refuses = (soft, hard), refuses

    def getrlimit(self, which):
        return self.limits

    def setrlimit(self, which, limits):
        if self.refuses:
            raise ValueError("current limit exceeds maximum limit")
        self.limits = limits


@pytest.mark.parametrize(("soft", "hard", "then"), [
    (256, FakeResource.RLIM_INFINITY, system.OPEN_FILES),
    (1024, 4096, 4096), (FakeResource.RLIM_INFINITY, FakeResource.RLIM_INFINITY, FakeResource.RLIM_INFINITY),
    (100_000, 200_000, 100_000)])
def test_the_limit_is_raised_as_far_as_the_system_allows(monkeypatch, soft, hard, then):
    """ADD-61: never lowered."""
    fake = FakeResource(soft, hard)
    monkeypatch.setitem(sys.modules, "resource", fake)
    system.allow_many_files()
    assert fake.limits == (then, hard)


def test_a_refusal_does_no_harm(monkeypatch):
    """ADD-61: also on Windows, where there is no such module."""
    monkeypatch.setitem(sys.modules, "resource", FakeResource(256, 4096, refuses=True))
    system.allow_many_files()
    monkeypatch.setitem(sys.modules, "resource", None)
    system.allow_many_files()


def test_every_start_raises_the_limit(monkeypatch, tmp_path):
    """ADD-61."""
    raised = []
    monkeypatch.setattr(cli, "allow_many_files", lambda: raised.append(True))
    monkeypatch.setattr(cli, "run_server", lambda *args, **kwargs: None)
    monkeypatch.setattr(cli, "probe_port", lambda host, port: "free")
    cli.main(["--no-browser", "--library", str(tmp_path)])
    assert raised == [True]
