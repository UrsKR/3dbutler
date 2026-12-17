"""Step 6b: license links and suggestions (SPEC-036 LCS-01 to LCS-09, AC-1 to AC-9; SPEC-006 DET-15)."""

import html
import json

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler.licenses import SUGGESTIONS, recognise
from threedbutler.settings import Settings, save_settings

BASE = "http://127.0.0.1:8765"
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
CC = "https://creativecommons.org/licenses/"
NO_VERSION = "Version not stated; the link shows the current version."
FOUNDRY = "Terms set by the foundry; see the model's source page."


# --- recognising a value (LCS-05, LCS-07 to LCS-09) -------------------------------------------------

@pytest.mark.parametrize(("value", "link"), [
    ("CC BY-NC 4.0", CC + "by-nc/4.0/"),  # AC-1
    ("cc by-nc 3.0", CC + "by-nc/3.0/"),  # AC-5
    ("CC-BY-NC 3.0", CC + "by-nc/3.0/"),  # AC-5, MakerWorld spelling
    ("CC BY 4.0", CC + "by/4.0/"),
    ("CC BY-SA 4.0", CC + "by-sa/4.0/"),
    ("CC BY-NC-SA 4.0", CC + "by-nc-sa/4.0/"),
    ("CC BY-ND 2.5", CC + "by-nd/2.5/"),
    ("CC BY-NC-ND 2.0", CC + "by-nc-nd/2.0/"),
    ("  CC BY 4.0  ", CC + "by/4.0/"),
    ("CC0 1.0", "https://creativecommons.org/publicdomain/zero/1.0/"),
    ("cc0", "https://creativecommons.org/publicdomain/zero/1.0/"),
])
def test_versioned_and_cc0_values(value, link):
    found = recognise(value)
    assert found is not None and found.link == link and found.note is None


@pytest.mark.parametrize(("value", "link"), [
    ("Creative Commons - Attribution", CC + "by/"),
    ("Creative Commons - Attribution - Share Alike", CC + "by-sa/"),
    ("Creative Commons - Attribution - Non-Commercial", CC + "by-nc/"),
    ("Creative Commons - Attribution - Non-Commercial - Share Alike", CC + "by-nc-sa/"),
    ("Creative Commons - Attribution - No Derivatives", CC + "by-nd/"),
    ("Creative Commons - Attribution - Non-Commercial - No Derivatives", CC + "by-nc-nd/"),  # AC-7
    ("CC BY-SA", CC + "by-sa/"),
])
def test_values_without_version(value, link):
    """LCS-07, AC-7 (Thingiverse spells the licenses out, without version)."""
    found = recognise(value)
    assert found is not None and found.link == link and found.note == NO_VERSION


@pytest.mark.parametrize("value", ["Standard Digital File License", "standard digital file license", "SDFL"])
def test_standard_digital_file_license(value):
    """LCS-08, AC-8."""
    found = recognise(value)
    assert found is not None and found.link is None and found.note == FOUNDRY


def test_public_domain():
    """LCS-09, AC-9."""
    found = recognise("Public Domain")
    assert found is not None and found.link is None and found.note is None


@pytest.mark.parametrize("value", [None, "", "My own terms", "GNU - GPL", "BSD License", "CC BY 5.0", "CC BY 4"])
def test_unknown_values(value):
    """LCS-03, AC-2; Q-147: less common licenses are not in the list."""
    assert recognise(value) is None


def test_suggestions():
    """LCS-06, Q-147."""
    assert SUGGESTIONS == ["CC BY 4.0", "CC BY-SA 4.0", "CC BY-NC 4.0", "CC BY-NC-SA 4.0", "CC BY-ND 4.0",
                           "CC BY-NC-ND 4.0", "CC0 1.0", "Public Domain", "Standard Digital File License"]
    assert all(recognise(s) for s in SUGGESTIONS)


# --- in the app ------------------------------------------------------------------------------------

@pytest.fixture
def client(config_dir, library):
    save_settings(config_dir, Settings(library))
    from threedbutler.web.app import create_app

    return TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url=BASE)


def license_field(client):
    page = client.get(f"/models/{ID}").text
    start = page.index("<dt>License</dt>")
    return page[start:page.index("</dd>", start)]


def test_details_link(client, library):
    """AC-1."""
    make_model(library, "Home/Hook", id=ID, license="CC BY-NC 4.0")
    field = license_field(client)
    assert f'<a href="{CC}by-nc/4.0/" target="_blank" rel="noopener noreferrer">CC BY-NC 4.0</a>' in field


def test_details_unknown_as_text(client, library):
    """AC-2."""
    make_model(library, "Home/Hook", id=ID, license="My own terms")
    field = license_field(client)
    assert "My own terms" in field and "<a " not in field


def test_details_note_without_version(client, library):
    """AC-7."""
    make_model(library, "Home/Hook", id=ID, license="Creative Commons - Attribution - Non-Commercial - No Derivatives")
    field = html.unescape(license_field(client))
    assert f'href="{CC}by-nc-nd/"' in field and NO_VERSION in field


def test_details_note_without_link(client, library):
    """AC-8, AC-9."""
    make_model(library, "Home/Hook", id=ID, license="Standard Digital File License")
    field = html.unescape(license_field(client))
    assert "<a " not in field and FOUNDRY in field


def test_details_public_domain(client, library):
    """AC-9."""
    make_model(library, "Home/Hook", id=ID, license="Public Domain")
    field = license_field(client)
    assert "Public Domain" in field and "<a " not in field and "hint" not in field


def test_sidecar_keeps_the_value(client, library):
    """AC-4: viewing writes nothing; the sidecar holds only the value as entered."""
    directory = make_model(library, "Home/Hook", id=ID, license="cc-by-nc 4.0")
    before = (directory / "3dbutler.json").read_text(encoding="utf-8")
    client.get(f"/models/{ID}")
    assert (directory / "3dbutler.json").read_text(encoding="utf-8") == before
    assert json.loads(before)["license"] == "cc-by-nc 4.0"


def test_edit_page_suggests_licenses(client, library):
    """AC-6 (LCS-06): a suggestion list as for the category; free text stays possible."""
    make_model(library, "Home/Hook", id=ID)
    page = client.get(f"/models/{ID}/edit").text
    assert '<input id="license" name="license" value="" placeholder="e.g. CC BY 4.0" list="license-list"' in page
    start = page.index('<datalist id="license-list">')
    options = page[start:page.index("</datalist>", start)]
    for suggestion in SUGGESTIONS:
        assert f'<option value="{suggestion}">' in options
