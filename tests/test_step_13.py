"""Step 13: "What's new" after an update (SPEC-055 NEW-01 to NEW-07, AC-1 to AC-5; Q-265 to Q-270)."""

import json
import re
import tomllib
from pathlib import Path

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

import threedbutler
from threedbutler.releases import is_newer, load_releases, releases_since
from threedbutler.settings import SETTINGS_FILE, Settings, load_settings, save_settings
from threedbutler.web.app import create_app

ROOT = Path(__file__).resolve().parent.parent
METAINFO_NAME = "io.github.urskr.threedbutler-app.metainfo.xml"
BASE = "http://127.0.0.1:8765"
ID = "5d0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e13"


# --- Q-265: the texts live in the metainfo file, which is part of the package ---------------------------

def test_metainfo_is_part_of_the_package():
    """Q-265: every way of installing has it (an installation from source contains only src/threedbutler)."""
    assert (ROOT / "src" / "threedbutler" / METAINFO_NAME).is_file()
    assert not (ROOT / "src" / "threedbutler_app" / METAINFO_NAME).exists()
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert project["tool"]["hatch"]["build"]["targets"]["wheel"]["packages"] == ["src/threedbutler"]


def test_linux_build_takes_the_metainfo_from_the_package():
    """The Flatpak module still reads Briefcase's copy of the sources; the release job puts the file there
    before Briefcase builds, and the AppStream check reads the package's file."""
    workflow = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    copy = f"cp src/threedbutler/{METAINFO_NAME} src/threedbutler_app/"
    assert copy in workflow
    assert workflow.index(copy) < workflow.index("briefcase package linux flatpak")
    assert f"appstreamcli validate --no-net src/threedbutler/{METAINFO_NAME}" in workflow


def test_releases_newest_first_with_dates():
    releases = load_releases()
    assert releases[0].version == threedbutler.__version__
    assert [r.version for r in releases][:2] == ["1.1.0", "1.0.0"]
    assert releases[-1].version == "0.8.0"
    assert all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", r.date) for r in releases)


def test_current_version_describes_its_changes():
    """NEW-03: the text of the current version comes with the application."""
    current = load_releases()[0]
    assert current.paragraphs or current.items
    text = " ".join(current.paragraphs + current.items)
    assert "image" in text.lower() and "thumbnail" in text.lower()


def test_texts_are_written_for_users():
    """NEW-07: no requirement IDs, no question numbers, no internal step numbers."""
    for release in load_releases():
        for text in release.paragraphs + release.items:
            assert not re.search(r"\b[A-Z]{2,4}-\d{2,3}\b", text), text
            assert not re.search(r"\bstep \d", text, re.IGNORECASE), text


def test_version_comparison():
    assert is_newer("1.10.0", "1.9.0") and is_newer("1.1.0", "1.0.0") and not is_newer("1.0.0", "1.0.0")
    assert [r.version for r in releases_since("0.10.3", "1.1.0")] == ["1.1.0", "1.0.0"]
    assert releases_since("1.1.0", "1.1.0") == []
    assert releases_since("9.0.0", "1.1.0") == []  # an older version started after a newer one


# --- NEW-02, Q-270: the last seen version is kept with the settings -----------------------------------------

def test_new_settings_have_seen_the_current_version(config_dir):
    """NEW-05: a first installation counts as having seen the current version."""
    assert load_settings(config_dir).last_seen_version == threedbutler.__version__


def test_settings_from_1_0_count_as_seen_1_0_0(config_dir, library):
    """Q-270."""
    (config_dir / SETTINGS_FILE).write_text(json.dumps({"library_root": str(library), "port": 8765}),
                                            encoding="utf-8")
    assert load_settings(config_dir).last_seen_version == "1.0.0"


def test_last_seen_version_is_saved(config_dir, library):
    save_settings(config_dir, Settings(library, last_seen_version="0.9.0"))
    assert load_settings(config_dir).last_seen_version == "0.9.0"


def test_saving_the_settings_page_keeps_the_last_seen_version(config_dir, library):
    save_settings(config_dir, Settings(library, last_seen_version="1.0.0"))
    client = TestClient(create_app(config_dir), base_url=BASE)
    client.post("/settings", data={"library_root": str(library), "appearance": "dark"})
    assert load_settings(config_dir).last_seen_version == "1.0.0"


# --- NEW-01, NEW-02, NEW-04, NEW-05: the dialog ------------------------------------------------------------

def client_having_seen(config_dir, library, version):
    make_model(library, "Home/Lid rack", id=ID)
    save_settings(config_dir, Settings(library, last_seen_version=version))
    return TestClient(create_app(config_dir), base_url=BASE)


def dialog(page: str) -> str | None:
    match = re.search(r'<dialog class="whats-new".*?</dialog>', page, re.DOTALL)
    return match.group(0) if match else None


def test_dialog_after_an_update(config_dir, library):
    """AC-1, NEW-01."""
    client = client_having_seen(config_dir, library, "1.0.0")
    shown = dialog(client.get("/").text)
    assert shown is not None
    assert f"What's new in 3D Butler {threedbutler.__version__}" in shown
    assert load_releases()[0].items[0] in shown or load_releases()[0].paragraphs[0] in shown


def test_dialog_on_other_pages_too(config_dir, library):
    client = client_having_seen(config_dir, library, "1.0.0")
    assert dialog(client.get(f"/models/{ID}").text) is not None


def test_dialog_closed_once_does_not_come_back(config_dir, library):
    """AC-1, NEW-02: closing stores the current version; the page is shown again without the dialog."""
    client = client_having_seen(config_dir, library, "1.0.0")
    response = client.post("/whats-new/seen", data={"next": f"/models/{ID}"}, follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == f"/models/{ID}"
    assert load_settings(config_dir).last_seen_version == threedbutler.__version__
    assert dialog(client.get("/").text) is None


def test_closing_keeps_the_other_settings(config_dir, library):
    make_model(library, "Home/Lid rack", id=ID)
    save_settings(config_dir, Settings(library, port=8790, appearance="dark", last_seen_version="1.0.0"))
    TestClient(create_app(config_dir), base_url=BASE).post("/whats-new/seen", data={"next": "/"})
    settings = load_settings(config_dir)
    assert (settings.library_root, settings.port, settings.appearance) == (library, 8790, "dark")


@pytest.mark.parametrize("target", ["https://example.com/", "//example.com/", "settings"])
def test_closing_returns_only_to_own_pages(config_dir, library, target):
    client = client_having_seen(config_dir, library, "1.0.0")
    response = client.post("/whats-new/seen", data={"next": target}, follow_redirects=False)
    assert response.headers["location"] == "/"


def test_skipped_versions_newest_first(config_dir, library):
    """AC-2, NEW-04."""
    client = client_having_seen(config_dir, library, "0.10.3")
    shown = dialog(client.get("/").text)
    headings = re.findall(r"<h3>3D Butler ([\d.]+)", shown)
    assert headings == ["1.1.0", "1.0.0"]


def test_no_dialog_when_up_to_date(config_dir, library):
    client = client_having_seen(config_dir, library, threedbutler.__version__)
    assert dialog(client.get("/").text) is None


def test_no_dialog_on_first_start(config_dir):
    """AC-3, NEW-05: no settings yet."""
    client = TestClient(create_app(config_dir), base_url=BASE)
    assert dialog(client.get("/setup").text) is None
    assert dialog(client.get("/", follow_redirects=True).text) is None


def test_first_settings_saved_count_as_seen(config_dir, library):
    """NEW-05: after the first start's settings are saved, no dialog for the current version."""
    client = TestClient(create_app(config_dir), base_url=BASE)
    client.post("/settings", data={"library_root": str(library)})
    assert load_settings(config_dir).last_seen_version == threedbutler.__version__
    assert dialog(client.get("/").text) is None


# --- NEW-06: the full history from the settings page ---------------------------------------------------------

def footer(page: str) -> str:
    return re.search(r"<footer>(.*?)</footer>", page, re.DOTALL).group(1)


@pytest.mark.parametrize("path", ["/", "/settings", f"/models/{ID}", "/whats-new"])
def test_footer_links_to_the_history(config_dir, library, path):
    """NEW-06 (user, 2026-12-23): next to the version in the footer of every page, not on the settings page."""
    client = client_having_seen(config_dir, library, threedbutler.__version__)
    page = client.get(path).text
    assert f"3D Butler {threedbutler.__version__}" in footer(page)
    assert re.search(r'<a href="/whats-new">What(&#39;|\')s new</a>', footer(page))
    assert 'class="version"' not in page


def test_history_lists_all_versions_newest_first(config_dir, library):
    """AC-5."""
    client = client_having_seen(config_dir, library, threedbutler.__version__)
    page = client.get("/whats-new").text
    headings = re.findall(r"<h2>3D Butler ([\d.]+)", page)
    assert headings == [r.version for r in load_releases() if r.paragraphs or r.items]
    assert headings[:2] == ["1.1.0", "1.0.0"]
    assert "0.10.3" not in page  # NEW-06 (user, 2026-12-23): only versions with a description
    assert dialog(page) is None
