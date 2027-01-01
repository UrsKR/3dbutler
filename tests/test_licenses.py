"""Licenses (specs/areas/details.md, LCS-01 to LCS-15)."""

import html
import json
from pathlib import Path

import pytest
from conftest import make_model

from threedbutler.licenses import SUGGESTIONS, foundry_initial, recognise

CC = "https://creativecommons.org/licenses/"
NO_VERSION = "Version not stated; the link shows the current version."
FOUNDRY = "Terms set by the foundry; see the model's source page."
MAKERWORLD = "Terms set by MakerWorld; see the model's source page."
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
STATIC = Path(__file__).parent.parent / "src" / "threedbutler" / "web" / "static"
CC_BUTTONS = ["by", "by-sa", "by-nc", "by-nc-sa", "by-nd", "by-nc-nd", "cc-zero", "publicdomain"]
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e81"
PAGE = f"/models/{HOOK}"


def license_field(client):
    page = client.get(f"/models/{ID}").text
    start = page.index("<dt>License</dt>")
    return page[start:page.index("<dt>Source links</dt>", start)]  # the value and its note (LCS-14)


def badge(client):
    """LCS-14: the cell with the license button, or None."""
    page = client.get(f"/models/{ID}").text
    if '<dd class="license-badge"' not in page:
        return None
    start = page.index('<dd class="license-badge"')
    return page[start:page.index("</dd>", start)]


# --- recognizing a license (LCS-01, LCS-05, LCS-07, LCS-08) -------------------------------------------------

@pytest.mark.parametrize(("value", "link"), [
    ("CC BY-NC 4.0", CC + "by-nc/4.0/"),  # AC-DET-29
    ("cc by-nc 3.0", CC + "by-nc/3.0/"),  # AC-DET-29
    ("CC-BY-NC 3.0", CC + "by-nc/3.0/"),  # AC-DET-29, MakerWorld spelling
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
    ("Creative Commons - Attribution - Non-Commercial - No Derivatives", CC + "by-nc-nd/"),  # AC-DET-30
    ("CC BY-SA", CC + "by-sa/"),
])
def test_values_without_version(value, link):
    """LCS-07, AC-DET-30 (Thingiverse spells the licenses out, without version)."""
    found = recognise(value)
    assert found is not None and found.link == link and found.note == NO_VERSION


@pytest.mark.parametrize("value", ["Standard Digital File License", "standard digital file license", "SDFL"])
def test_standard_digital_file_license(value):
    """LCS-08, AC-DET-30."""
    found = recognise(value)
    assert found is not None and found.link is None and found.note == FOUNDRY


@pytest.mark.parametrize("value", ["MakerWorld Exclusive License", "makerworld exclusive license"])
def test_makerworld_exclusive_license(value):
    """LCS-15, AC-DET-34."""
    found = recognise(value)
    assert found is not None and found.link is None and found.note == MAKERWORLD
    assert found.button == "makerworld/exclusive-license.svg" and not found.foundry_button


def test_public_domain():
    """LCS-08, AC-DET-30."""
    found = recognise("Public Domain")
    assert found is not None and found.link is None and found.note is None


@pytest.mark.parametrize("value", [None, "", "My own terms", "GNU - GPL", "BSD License", "CC BY 5.0", "CC BY 4"])
def test_unknown_values(value):
    """LCS-01, AC-DET-29: less common licenses are not in the list."""
    assert recognise(value) is None


def test_suggestions():
    """INE-06."""
    assert SUGGESTIONS == ["CC BY 4.0", "CC BY-SA 4.0", "CC BY-NC 4.0", "CC BY-NC-SA 4.0", "CC BY-ND 4.0",
                           "CC BY-NC-ND 4.0", "CC0 1.0", "Public Domain", "Standard Digital File License",
                           "MakerWorld Exclusive License"]
    assert all(recognise(s) for s in SUGGESTIONS)


# --- on the page (LCS-01, LCS-07, LCS-08) -------------------------------------------------------------------

def test_details_link(client, library):
    """AC-DET-29."""
    make_model(library, "Home/Hook", id=ID, license="CC BY-NC 4.0")
    field = license_field(client)
    link = field[field.index("<a "):field.index("</a>") + 4]
    assert f'href="{CC}by-nc/4.0/" target="_blank" rel="noopener noreferrer">' in link
    assert link.endswith("CC BY-NC 4.0</a>")


def test_details_unknown_as_text(client, library):
    """AC-DET-29."""
    make_model(library, "Home/Hook", id=ID, license="My own terms")
    field = license_field(client)
    assert "My own terms" in field and "<a " not in field


def test_details_note_without_version(client, library):
    """AC-DET-30."""
    make_model(library, "Home/Hook", id=ID, license="Creative Commons - Attribution - Non-Commercial - No Derivatives")
    field = html.unescape(license_field(client))
    assert f'href="{CC}by-nc-nd/"' in field and NO_VERSION in field


def test_details_note_without_link(client, library):
    """AC-DET-30."""
    make_model(library, "Home/Hook", id=ID, license="Standard Digital File License")
    field = html.unescape(license_field(client))
    assert "<a " not in field and FOUNDRY in field


def test_details_public_domain(client, library):
    """AC-DET-30."""
    make_model(library, "Home/Hook", id=ID, license="Public Domain")
    field = license_field(client)
    assert "Public Domain" in field and "<a " not in field and "hint" not in field


def test_sidecar_keeps_the_value(client, library):
    """AC-DET-29: viewing writes nothing; the sidecar holds only the value as entered."""
    directory = make_model(library, "Home/Hook", id=ID, license="cc-by-nc 4.0")
    before = (directory / "3dbutler.json").read_text(encoding="utf-8")
    client.get(f"/models/{ID}")
    assert (directory / "3dbutler.json").read_text(encoding="utf-8") == before
    assert json.loads(before)["license"] == "cc-by-nc 4.0"


def test_details_page_suggests_licenses(client, library):
    """AC-DET-17 (INE-06): a suggestion list as for the category; free text stays possible."""
    make_model(library, "Home/Hook", id=ID)
    page = client.get(f"/models/{ID}").text
    start = page.index('<datalist id="license-list">')
    options = page[start:page.index("</datalist>", start)]
    for suggestion in SUGGESTIONS:
        assert f'<option value="{suggestion}">' in options


# --- the buttons (LCS-10, LCS-12, LCS-14) -------------------------------------------------------------------

@pytest.mark.parametrize(("value", "button"), [
    ("CC BY 4.0", "cc/by.svg"),
    ("CC BY-SA 4.0", "cc/by-sa.svg"),  # AC-DET-31
    ("Creative Commons - Attribution - Share Alike", "cc/by-sa.svg"),  # AC-DET-31, without version
    ("CC BY-NC 3.0", "cc/by-nc.svg"),
    ("CC BY-NC-SA 4.0", "cc/by-nc-sa.svg"),
    ("CC BY-ND 4.0", "cc/by-nd.svg"),
    ("CC BY-NC-ND 2.0", "cc/by-nc-nd.svg"),
    ("CC0 1.0", "cc/cc-zero.svg"),  # AC-DET-31
    ("Public Domain", "cc/publicdomain.svg"),  # AC-DET-31
])
def test_cc_buttons(value, button):
    """LCS-10."""
    assert recognise(value).button == button


def test_standard_license_uses_own_button():
    """LCS-12: no Creative Commons button, but the own foundry button."""
    found = recognise("Standard Digital File License")
    assert found.button is None and found.foundry_button


@pytest.mark.parametrize(("urls", "initial"), [
    (["https://makerworld.com/en/models/123"], "M"),  # AC-DET-31
    (["https://www.printables.com/model/1", "https://makerworld.com/x"], "P"),  # AC-DET-31, first link counts
    (["https://cults3d.com/en/3d-model/x"], "C"),
    (["https://3dexport.com/item"], "3"),
    ([], None),  # AC-DET-31: no source link, no button
    (None, None),
    (["not a link"], None),
])
def test_foundry_initial(urls, initial):
    """LCS-12."""
    assert foundry_initial(urls) == initial


@pytest.mark.parametrize("name", [*(f"cc/{name}" for name in CC_BUTTONS), "makerworld/exclusive-license"])
def test_buttons_are_bundled(name):
    """LCS-10, LCS-15: the buttons are application files, plain SVG without scripts or external references."""
    text = (STATIC / "vendor" / f"{name}.svg").read_text(encoding="utf-8")
    assert "<svg" in text and "<script" not in text.lower() and 'href="http' not in text


def test_details_cc_button(client, library):
    """AC-DET-31, LCS-14: the button in its own cell, linked to the license text; hidden from screen readers
    and keyboard, because the license name is the same link (LCS-10)."""
    make_model(library, "Home/Hook", id=ID, license="CC BY-SA 4.0")
    page = client.get(f"/models/{ID}").text
    assert '<dl class="fields with-badge">' in page
    cell = badge(client)
    assert cell.startswith('<dd class="license-badge" aria-hidden="true">')
    assert f'<a href="{CC}by-sa/4.0/" target="_blank" rel="noopener noreferrer" tabindex="-1">' \
           '<img class="license-button" src="/static/vendor/cc/by-sa.svg" alt="" width="88" height="31"></a>' in cell
    field = license_field(client)
    assert "license-button" not in field and f'href="{CC}by-sa/4.0/"' in field  # the name stays the link
    assert client.get("/static/vendor/cc/by-sa.svg").status_code == 200


def test_badge_spans_creator_and_license(client, library):
    """AC-DET-32: the cell comes right after the Creator value, before the License field."""
    make_model(library, "Home/Hook", id=ID, license="CC BY 4.0", creator_name="Ann")
    page = client.get(f"/models/{ID}").text
    assert page.index("<dt>Creator</dt>") < page.index('<dd class="license-badge"') < page.index("<dt>License</dt>")


def test_details_public_domain_button(client, library):
    """AC-DET-31: button without link."""
    make_model(library, "Home/Hook", id=ID, license="Public Domain")
    cell = badge(client)
    assert 'src="/static/vendor/cc/publicdomain.svg"' in cell and "<a " not in cell


def test_details_makerworld_exclusive_button(client, library):
    """AC-DET-34: the logo without link, and the note."""
    make_model(library, "Home/Hook", id=ID, license="MakerWorld Exclusive License",
               source_urls=["https://makerworld.com/en/models/123"])
    cell = badge(client)
    assert '<img class="license-button" src="/static/vendor/makerworld/exclusive-license.svg" alt="" width="88" ' \
           'height="31">' in cell and "<a " not in cell
    field = html.unescape(license_field(client))
    assert MAKERWORLD in field and "<a " not in field
    assert client.get("/static/vendor/makerworld/exclusive-license.svg").status_code == 200


def test_details_standard_license_button(client, library):
    """AC-DET-31: own button with the foundry's initial, as an image like the CC buttons."""
    make_model(library, "Home/Hook", id=ID, license="Standard Digital File License",
               source_urls=["https://makerworld.com/en/models/123"])
    cell = badge(client)
    assert '<img class="license-button" src="/license-buttons/standard-license/M.svg" alt="" width="88" height="31">' \
        in cell
    assert "/static/vendor/cc/" not in cell and "<a " not in cell
    assert FOUNDRY in html.unescape(license_field(client))


def test_details_standard_license_without_source(client, library):
    """AC-DET-31: without a source link, the button with an empty circle."""
    make_model(library, "Home/Hook", id=ID, license="Standard Digital File License")
    assert '<img class="license-button" src="/static/standard-license.svg" alt="" width="88" height="31">' \
        in badge(client)


def test_standard_license_file():
    """LCS-12: a plain SVG file, empty circle, own drawing without Creative Commons material."""
    text = (STATIC / "standard-license.svg").read_text(encoding="utf-8")
    assert text.startswith("<svg") and ">STANDARD</text>" in text and ">LICENSE</text>" in text
    assert '<text id="initial"' in text and "></text>" in text
    assert "<script" not in text.lower() and 'href="http' not in text


@pytest.mark.parametrize("initial", ["M", "P", "3"])
def test_standard_license_with_initial(client, initial):
    """LCS-12, AC-DET-31: the file with the initial filled in."""
    response = client.get(f"/license-buttons/standard-license/{initial}.svg")
    assert response.status_code == 200 and response.headers["content-type"].startswith("image/svg+xml")
    plain = (STATIC / "standard-license.svg").read_text(encoding="utf-8")
    assert f">{initial}</text>" in response.text
    assert response.text.replace(f">{initial}</text>", "></text>", 1) == plain  # only the initial differs


@pytest.mark.parametrize("initial", ["m", "MM", "%3C", "-"])
def test_standard_license_rejects_other_initials(client, initial):
    """LCS-12: only one character A-Z or 0-9."""
    assert client.get(f"/license-buttons/standard-license/{initial}.svg").status_code == 404


def test_details_unknown_without_button(client, library):
    """AC-DET-29, LCS-14: a value outside the list shows no button; the fields keep the full width."""
    make_model(library, "Home/Hook", id=ID, license="My own terms")
    assert badge(client) is None
    assert "with-badge" not in client.get(f"/models/{ID}").text


def test_note_in_its_own_row(client, library):
    """LCS-14: the note is its own cell after the license value, so that it can run below the button."""
    make_model(library, "Home/Hook", id=ID, license="Standard Digital File License")
    field = html.unescape(license_field(client))
    assert f'</dd>\n      <dd class="license-note hint">{FOUNDRY}</dd>' in field


@pytest.mark.parametrize(("link", "button"), [
    ("https://www.printables.com/model/1", "/license-buttons/standard-license/P.svg"),
    ("https://3d.example/x", "/license-buttons/standard-license/3.svg"),
    ("https://ärzte.example/x", "/static/standard-license.svg")])
def test_the_initial_of_the_foundry(client, library, link, button):
    """AC-DET-31: every button that is shown exists."""
    make_model(library, "Hook", id=HOOK, license="SDFL", source_urls=[link])
    assert f'src="{button}"' in client.get(PAGE).text
    assert client.get(button).status_code == 200
