"""Texts (specs/areas/vision.md, NFR-11)."""

import re

import pytest
from conftest import client_for, make_model

from threedbutler import cli
from threedbutler.settings import Settings, save_settings
from threedbutler.text import plural
from threedbutler.web.app import create_app, filesize


@pytest.fixture
def hook_web(library, config_dir):
    make_model(library, "Hook", title="Hook")
    return client_for(config_dir, library, follow_redirects=False)


def visible(page: str) -> str:
    """The text of a page, without its scripts and tags."""
    return re.sub(r"<[^>]*>", " ", re.sub(r"<(script|style)\b.*?</\1>", " ", page, flags=re.DOTALL))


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
    page = client_for(config_dir).get("/")
    assert "1 problem found" in page.text
    assert 'id="model-count">1 model<' in page.text


def test_plural_filter_available_in_templates(config_dir):
    app = create_app(config_dir)
    route_env = app.state.templates.env
    assert route_env.filters["plural"](1, "file") == "1 file"


# --- NFR-13: paths inside the library with "/" on all platforms ---------------------------------------------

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


# --- "folder", not "directory" ------------------------------------------------------------------------------

def test_the_pages_say_folder(hook_web, config_dir, library, tmp_path, capsys):
    """NFR-11."""
    (tmp_path / "file.txt").write_text("x", encoding="utf-8")
    (tmp_path / "empty").mkdir()
    pages = [hook_web.get("/settings").text, client_for(tmp_path / "empty", follow_redirects=False).get("/setup").text,
             client_for(config_dir, library_override=tmp_path / "gone", follow_redirects=False).get("/").text]
    pages += [hook_web.post("/settings", data={"library_root": str(p)}).text
              for p in ("", tmp_path / "file.txt", tmp_path / "file.txt" / "lib")]
    pages.append(hook_web.get(re.search(r'href="(/models/[0-9a-f-]+)"', hook_web.get("/").text).group(1)).text)
    pages.append(hook_web.get("/api/validate", params={"field": "library_root", "path": str(tmp_path / "new")}).text)
    pages.append(hook_web.post("/api/picker/folder", data={"path": str(tmp_path / "gone"), "name": "A"}).text)
    save_settings(config_dir, Settings(library_root=tmp_path / "gone"))
    pages.append(hook_web.get("/").text)
    with pytest.raises(SystemExit):
        cli.main(["--help"])
    pages.append(capsys.readouterr().out)
    cli.main(["--library", str(tmp_path / "gone")])
    pages.append(capsys.readouterr().err)
    for page in pages:
        assert "folder" in visible(page).lower()
        assert not re.search("director(y|ies)", visible(page), re.IGNORECASE), visible(page)
