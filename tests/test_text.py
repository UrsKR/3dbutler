"""NFR-11: grammatically correct texts, singular and plural after numbers."""

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler.settings import Settings, save_settings
from threedbutler.text import plural
from threedbutler.web.app import create_app, filesize

BASE = "http://127.0.0.1:8765"


@pytest.mark.parametrize(("count", "expected"), [(0, "0 models"), (1, "1 model"), (2, "2 models")])
def test_plural(count, expected):
    assert plural(count, "model") == expected


def test_plural_irregular():
    assert plural(1, "directory", "directories") == "1 directory"
    assert plural(3, "directory", "directories") == "3 directories"


@pytest.mark.parametrize(("size", "expected"), [
    (0, "0 bytes"), (1, "1 byte"), (2, "2 bytes"), (1023, "1023 bytes"),
    (1024, "1.0 KB"), (1536, "1.5 KB"), (5 * 1024 ** 2, "5.0 MB"), (3 * 1024 ** 3, "3.0 GB"),
])
def test_filesize(size, expected):
    assert filesize(size) == expected


def test_problem_summary_singular(config_dir, library):
    """NFR-11 in the overview: "1 problem", not "1 problems"."""
    save_settings(config_dir, Settings(library, 8765))
    make_model(library, "A")
    broken = library / "B"
    broken.mkdir()
    (broken / "3dbutler.json").write_text("{broken", encoding="utf-8")
    page = TestClient(create_app(config_dir), base_url=BASE).get("/")
    assert "1 problem found" in page.text
    assert 'id="model-count">1 model<' in page.text


def test_plural_filter_available_in_templates(config_dir):
    app = create_app(config_dir)
    route_env = app.state.templates.env
    assert route_env.filters["plural"](1, "file") == "1 file"


# --- NFR-13: paths inside the library with "/" on all platforms ------------------------------------

def test_inner_path_uses_slashes_on_windows():
    from pathlib import PureWindowsPath

    from threedbutler.text import inner_path

    root = PureWindowsPath(r"C:\Users\me\Models")
    assert inner_path(root / "Home" / "Shelf" / "Variant", root) == "Home/Shelf/Variant"


def test_inner_path_on_posix():
    from pathlib import PurePosixPath

    from threedbutler.text import inner_path

    root = PurePosixPath("/lib")
    assert inner_path(root / "Home" / "Shelf", root) == "Home/Shelf"
