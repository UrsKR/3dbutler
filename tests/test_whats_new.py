""""What's new" (specs/areas/guidance.md, NEW-01 to NEW-07)."""

import json
import re
import xml.etree.ElementTree as ET

import pytest
from conftest import client_for, make_model
from markupsafe import escape
from project_files import METAINFO

import threedbutler
from threedbutler.releases import is_newer, load_releases, releases_since
from threedbutler.settings import SETTINGS_FILE, Settings, load_settings, save_settings

ID = "5d0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e13"


def dialog(page: str) -> str | None:
    match = re.search(r'<dialog class="whats-new".*?</dialog>', page, re.DOTALL)
    return match.group(0) if match else None


def client_having_seen(config_dir, library, version):
    make_model(library, "Home/Lid rack", id=ID)
    save_settings(config_dir, Settings(library, last_seen_version=version))
    return client_for(config_dir)


def footer(page: str) -> str:
    return re.search(r"<footer>(.*?)</footer>", page, re.DOTALL).group(1)


# --- the list of versions (NEW-06, NEW-07) ------------------------------------------------------------------

def test_releases_newest_first_with_dates():
    releases = load_releases()
    assert releases[0].version == threedbutler.__version__
    assert [r.version for r in releases][:3] == ["1.4.22", "1.4.21", "1.4.20"]
    assert releases[-1].version == "0.8.0"
    assert all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", r.date) for r in releases)


def test_version_comparison():
    assert is_newer("1.10.0", "1.9.0") and is_newer("1.1.0", "1.0.0") and not is_newer("1.0.0", "1.0.0")
    assert [r.version for r in releases_since("0.10.3", "1.1.0")] == ["1.1.0", "1.0.0"]
    assert releases_since("1.1.0", "1.1.0") == []
    assert releases_since("9.0.0", "1.1.0") == []  # an older version started after a newer one


@pytest.mark.parametrize("version", ["0.9.0", "0.9.1", "0.9.2", "0.10.0", "0.10.1", "0.10.2", "0.10.3", "1.0.0"])
def test_earlier_versions_stay_in_the_list(version):
    """NEW-06."""
    assert version in [release.get("version") for release in ET.parse(METAINFO).getroot().iter("release")]


# --- which version was seen (NEW-02, NEW-05) ----------------------------------------------------------------

def test_new_settings_have_seen_the_current_version(config_dir):
    """NEW-05: a first installation counts as having seen the current version."""
    assert load_settings(config_dir).last_seen_version == threedbutler.__version__


def test_settings_from_1_0_count_as_seen_1_0_0(config_dir, library):
    """NEW-01: settings without a last seen version are those of 1.0.0."""
    (config_dir / SETTINGS_FILE).write_text(json.dumps({"library_root": str(library), "port": 8765}),
                                            encoding="utf-8")
    assert load_settings(config_dir).last_seen_version == "1.0.0"


def test_last_seen_version_is_saved(config_dir, library):
    save_settings(config_dir, Settings(library, last_seen_version="0.9.0"))
    assert load_settings(config_dir).last_seen_version == "0.9.0"


def test_saving_the_settings_page_keeps_the_last_seen_version(config_dir, library):
    save_settings(config_dir, Settings(library, last_seen_version="1.0.0"))
    client = client_for(config_dir)
    client.post("/settings", data={"library_root": str(library), "appearance": "dark"})
    assert load_settings(config_dir).last_seen_version == "1.0.0"


def test_first_settings_saved_count_as_seen(config_dir, library):
    """NEW-05: after the first start's settings are saved, no dialog for the current version."""
    client = client_for(config_dir)
    client.post("/settings", data={"library_root": str(library), "kind": "new"})
    assert load_settings(config_dir).library_root == library
    assert load_settings(config_dir).last_seen_version == threedbutler.__version__
    assert dialog(client.get("/").text) is None


# --- the dialog (NEW-01, NEW-02) ----------------------------------------------------------------------------

def test_dialog_after_an_update(config_dir, library):
    """AC-DLG-28, NEW-01."""
    client = client_having_seen(config_dir, library, "1.0.0")
    shown = dialog(client.get("/").text)
    assert shown is not None
    assert f"What's new in 3D Butler {threedbutler.__version__}" in shown
    current = load_releases()[0]
    assert str(escape((current.paragraphs + current.items)[0])) in shown


def test_dialog_on_other_pages_too(config_dir, library):
    client = client_having_seen(config_dir, library, "1.0.0")
    assert dialog(client.get(f"/models/{ID}").text) is not None


def test_dialog_closed_once_does_not_come_back(config_dir, library):
    """AC-DLG-28, NEW-02: closing stores the current version; the page is shown again without the dialog."""
    client = client_having_seen(config_dir, library, "1.0.0")
    response = client.post("/whats-new/seen", data={"next": f"/models/{ID}"}, follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == f"/models/{ID}"
    assert load_settings(config_dir).last_seen_version == threedbutler.__version__
    assert dialog(client.get("/").text) is None


def test_closing_keeps_the_other_settings(config_dir, library):
    make_model(library, "Home/Lid rack", id=ID)
    save_settings(config_dir, Settings(library, port=8790, appearance="dark", last_seen_version="1.0.0"))
    client_for(config_dir).post("/whats-new/seen", data={"next": "/"})
    settings = load_settings(config_dir)
    assert (settings.library_root, settings.port, settings.appearance) == (library, 8790, "dark")


@pytest.mark.parametrize("target", ["https://example.com/", "//example.com/", "settings"])
def test_closing_returns_only_to_own_pages(config_dir, library, target):
    client = client_having_seen(config_dir, library, "1.0.0")
    response = client.post("/whats-new/seen", data={"next": target}, follow_redirects=False)
    assert response.headers["location"] == "/"


def test_skipped_versions_newest_first(config_dir, library):
    """AC-DLG-28, NEW-01."""
    client = client_having_seen(config_dir, library, "0.10.3")
    shown = dialog(client.get("/").text)
    headings = re.findall(r"<h3>3D Butler ([\d.]+)", shown)
    assert headings == ["1.4.22", "1.4.21", "1.4.20", "1.4.19", "1.4.18", "1.4.17", "1.4.16", "1.4.15", "1.4.14", "1.4.13", "1.4.12", "1.4.11", "1.4.10", "1.4.9", "1.4.8", "1.4.7", "1.4.6", "1.4.5", "1.4.4", "1.4.3", "1.4.2", "1.4.1", "1.4.0", "1.3.0", "1.2.0", "1.1.1", "1.1.0", "1.0.0"]


def test_no_dialog_when_up_to_date(config_dir, library):
    client = client_having_seen(config_dir, library, threedbutler.__version__)
    assert dialog(client.get("/").text) is None


def test_no_dialog_on_first_start(config_dir):
    """AC-DLG-29, NEW-05: no settings yet."""
    client = client_for(config_dir)
    assert dialog(client.get("/setup").text) is None
    assert dialog(client.get("/", follow_redirects=True).text) is None


# --- the footer (NEW-06) ------------------------------------------------------------------------------------

@pytest.mark.parametrize("path", ["/", "/settings", f"/models/{ID}", "/whats-new"])
def test_footer_links_to_the_history(config_dir, library, path):
    """NEW-06 (user, 2026-12-23): next to the version in the footer of every page, not on the settings page."""
    client = client_having_seen(config_dir, library, threedbutler.__version__)
    page = client.get(path).text
    assert f"3D Butler {threedbutler.__version__}" in footer(page)
    assert re.search(r'<a href="/whats-new" data-dialog>What(&#39;|\')s new</a>', footer(page))
    assert 'class="version"' not in page


def test_history_lists_all_versions_newest_first(config_dir, library):
    """AC-DLG-30."""
    client = client_having_seen(config_dir, library, threedbutler.__version__)
    page = client.get("/whats-new").text
    headings = re.findall(r"<h2>3D Butler ([\d.]+)", page)
    assert headings == [r.version for r in load_releases() if r.paragraphs or r.items]
    assert headings[:3] == ["1.4.22", "1.4.21", "1.4.20"]
    assert "0.10.3" not in page  # NEW-06 (user, 2026-12-23): only versions with a description
    assert dialog(page) is None
