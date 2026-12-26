"""Step 2b: details page, read-only (SPEC-006 DET-01, DET-02, DET-04, DET-06, DET-10, DET-14,
DET-16; SPEC-003 FIL-04; SPEC-018 OTH-01, OTH-04; SPEC-001 LIB-17)."""

import html
from datetime import datetime

import pytest
from conftest import make_model, snapshot
from fastapi.testclient import TestClient

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app, timestamp

BASE = "http://127.0.0.1:8765"
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"


@pytest.fixture
def client(config_dir, library):
    save_settings(config_dir, Settings(library, 8765))
    return TestClient(create_app(config_dir), base_url=BASE)


@pytest.fixture
def full(library):
    """A model with every record field set."""
    return make_model(
        library, "Home/Kitchen/Lid rack", id=ID,
        files=("lid.FCStd", "lid.stl", "lid.3mf", "info.pdf", "parts.zip", "Printables.webloc"),
        description="Line 1\nLine 2 <b>x</b>",
        keywords=["kitchen", "gift"],
        source_urls=["https://www.printables.com/model/1", "javascript:alert(1)"],
        original_title="Pot Lid Rack", creator_name="Maker Max", license="CC BY 4.0",
        metadata_fetched_at="2026-03-01T10:00:00+00:00", preview_file="lid.stl",
        file_info={"lid.stl": {"part_name": "holder"}},
        created_at="2026-01-02T08:30:00+00:00", updated_at="2026-02-03T09:45:00+00:00",
    )


def section(page_text, css_class):
    start = page_text.index(f'class="{css_class}"')
    return page_text[start:page_text.index("</section>", start)]


def trail(page_text):
    """SPEC-062 TRL-01: the category in the top bar."""
    start = page_text.index('<nav class="trail"')
    return page_text[start:page_text.index("</nav>", start)]


def group(page_text, key):
    """One group of the file list (DET-04): its tbody."""
    start = page_text.index(f'class="files-group files-{key}"')
    return page_text[start:page_text.index("</tbody>", start)]


# --- DET-01: stable address -----------------------------------------------------------------

def test_reachable_from_overview_by_uuid(client, full):
    """DET-01."""
    assert f'href="/models/{ID}"' in client.get("/").text
    assert client.get(f"/models/{ID}").status_code == 200


def test_unknown_model(client):
    assert client.get("/models/unknown").status_code == 404


# --- DET-02: all record fields --------------------------------------------------------------

def test_all_fields_are_shown(client, full):
    """DET-02."""
    text = client.get(f"/models/{ID}").text
    assert "Original title" not in text and "Pot Lid Rack" not in text  # Q-104: dropped, value kept in the file
    for expected in ("Lid rack", "Maker Max", "CC BY 4.0", "kitchen", "gift",
                     "https://www.printables.com/model/1", "lid.stl", ID,
                     timestamp("2026-01-02T08:30:00+00:00"), timestamp("2026-02-03T09:45:00+00:00")):
        assert html.escape(expected) in text, expected
    assert html.escape(timestamp("2026-03-01T10:00:00+00:00")) not in text  # Q-137: metadata fetch dropped


def test_empty_fields_say_not_set(client, library):
    """DET-02: fields without a value are visible as such."""
    make_model(library, "Hook", id=ID)
    info = section(client.get(f"/models/{ID}").text, "record-info")
    assert info.count("not set") == 4  # creator, license, source links, thumbnail file
    assert "never" not in info  # Q-137: no metadata fetch row


def test_rarely_needed_fields_are_collapsed(client, full):
    """DET-02a, AC-10: closed by default, everything still in the page."""
    info = section(client.get(f"/models/{ID}").text, "record-info")
    start = info.index('<details class="more-info">')
    end = info.index("</details>", start)
    more, rest = info[start:end], info[:start] + info[end:]
    assert "<summary>More information</summary>" in more
    for name in ("Thumbnail file", "Added", "Changed", "ID"):
        assert f"<dt>{name}</dt>" in more and f"<dt>{name}</dt>" not in rest
    assert "Metadata fetched" not in info  # Q-137: row removed
    for name in ("Creator", "License", "Source links"):
        assert f"<dt>{name}</dt>" in rest


def test_timestamps_in_local_time():
    value = "2026-01-02T08:30:00+00:00"
    expected = datetime.fromisoformat(value).astimezone().strftime("%Y-%m-%d %H:%M")
    assert timestamp(value) == expected
    assert timestamp(datetime.fromisoformat(value)) == expected
    assert timestamp("garbage") == "garbage"
    assert timestamp(None) == ""


# --- DET-06: source link ----------------------------------------------------------------------

def test_source_link_opens_in_new_tab(client, full):
    """DET-06 AC-3."""
    text = client.get(f"/models/{ID}").text
    assert ('<a href="https://www.printables.com/model/1" target="_blank" rel="noopener noreferrer">'
            in text)


def test_non_web_source_link_is_not_clickable(client, full):
    """Only http(s) links become links; a hand-edited javascript: URL stays text."""
    text = client.get(f"/models/{ID}").text
    assert 'href="javascript:' not in text
    assert "javascript:alert(1)" in text


# --- DET-10: plain text description -----------------------------------------------------------

def test_description_is_plain_text(client, full):
    """DET-10 AC-5: HTML is shown as text; line breaks are kept (white-space in CSS, UI test)."""
    description = section(client.get(f"/models/{ID}").text, "description")
    assert "Line 1\nLine 2 &lt;b&gt;x&lt;/b&gt;" in description
    assert "<b>" not in description


# --- DET-14 (display), LIB-17: category and subcategory -------------------------------------

def test_location_links_to_filtered_overview(client, full):
    """DET-14, LIB-17."""
    location = trail(client.get(f"/models/{ID}").text)
    assert 'href="/?cat=Home"' in location
    assert 'href="/?cat=Home%2FKitchen"' in location  # SPEC-048 DEP-05


def test_without_category(client, library):
    make_model(library, "Hook", id=ID)
    location = trail(client.get(f"/models/{ID}").text)
    assert "Uncategorized" in location  # SPEC-048 DEP-03, Q-286


# --- DET-04, DET-16, FIL-04, OTH-01: files ----------------------------------------------------

def test_files_grouped_by_category(client, full):
    """DET-04 AC-9, FIL-04: one table, a group per category, in the order CAD, printable, other."""
    text = client.get(f"/models/{ID}").text
    assert text.count("<table class=\"files\"") == 1
    cad, printable, other = (group(text, c) for c in ("cad", "printable", "other"))
    assert "lid.FCStd" in cad and "FreeCAD document" in cad
    assert "lid.3mf" in printable and "lid.stl" in printable and "lid.FCStd" not in printable
    assert "lid.stl" not in other and "lid.FCStd" not in other
    assert text.index("files-group files-cad") < text.index("files-group files-printable") \
        < text.index("files-group files-other")
    assert "25 bytes" in printable  # STL_BYTES from conftest
    assert "<th>Modified</th>" in section(text, "file-list")


def test_group_rows_name_category_and_count(client, full):
    """DET-04 AC-9: a slim group row with name and number of files."""
    text = client.get(f"/models/{ID}").text
    assert 'class="group-row"' in group(text, "cad")
    assert "CAD files · 1" in group(text, "cad")
    assert "Printable files · 2" in group(text, "printable")
    assert "Other files · 3" in group(text, "other")


def test_other_files_in_own_group(client, full):
    """DET-16, OTH-01 AC-1; link files are listed too (SPEC-018)."""
    other = group(client.get(f"/models/{ID}").text, "other")
    for name in ("info.pdf", "parts.zip", "Printables.webloc"):
        assert name in other
    assert "PDF" in other and "ZIP" in other


def test_empty_groups_are_omitted(client, library):
    make_model(library, "Hook", id=ID, files=("hook.stl",))
    text = client.get(f"/models/{ID}").text
    assert "files-group files-printable" in text
    assert "files-group files-cad" not in text and "files-group files-other" not in text


def test_open_is_an_icon(client, full):
    """DET-11: one icon per file row, named after the file, no visible text."""
    text = section(client.get(f"/models/{ID}").text, "file-list")
    table = text[text.index("<table"):text.index("</table>")]
    assert 'aria-label="Open info.pdf" title="Open info.pdf"' in table
    assert ">Open<" not in table


def test_file_tools_in_header_line(client, full):
    """DET-11 AC-9: "Add files" and "Show folder" in the header line, above the table."""
    text = section(client.get(f"/models/{ID}").text, "file-list")
    header = text[:text.index("<table")]
    assert 'aria-label="Show folder in file manager"' in header
    assert 'type="file"' in header and 'action="/models/' in header
    # DET-11: one icon button, no visible label or submit button (2026-12-15)
    assert 'aria-label="Add files" title="Add files"' in header and "<svg" in header
    assert ">Add files<" not in header and ">Add<" not in header
    assert 'aria-label="Show folder in file manager" title="Show folder in file manager"' in header
    assert ">Show folder in file manager<" not in header
    assert header.count("<svg") == 4  # add files, edit files (SPEC-063 INE-10), automatic thumbnail (SPEC-009 D-7), show folder
    # the add icon directly after the heading, the folder icon at the end
    assert header.index("</h2>") < header.index('class="add-files"') < header.index("reveal")


def test_actions_at_the_title_are_icons(client, full):
    """SPEC-017 D-1 (look and feel, 2026-12-15), SPEC-063 INE-10, INE-11: icons with accessible names, no visible text."""
    page = client.get(f"/models/{ID}").text
    row = page[page.index('class="title-row"'):page.index("</div>", page.index('class="title-row"'))]
    assert "<h1>Lid rack</h1>" in row and "/edit" not in row and "<svg" in row
    assert 'aria-label="Add to a group" title="Add to a group"' in row  # SPEC-062 TRL-07
    assert 'aria-label="Delete model" title="Delete model"' in row
    assert "category-pen" not in page
    assert ">Edit files</a>" not in page and ">Move</a>" not in page and ">Delete model</a>" not in page


def test_part_names_shown_when_present(client, full, library):
    """DET-02 (file_info); the part name column appears only when a part name exists.
    SPEC-027 PRT-11: not for single-part models such as `full` (one STL, one 3MF)."""
    tray = "11111111-2222-3333-4444-555555555555"
    make_model(library, "Tray", id=tray, files=("left.stl", "right.stl"), file_info={"left.stl": {"part_name": "holder"}})
    make_model(library, "Hook", id="22222222-2222-3333-4444-555555555555", files=("a.stl", "b.stl"))
    client.post("/rescan")
    text = client.get(f"/models/{tray}").text
    assert "<th>Part</th>" in section(text, "file-list") and "holder" in group(text, "printable")
    assert "<th>Part</th>" not in client.get("/models/22222222-2222-3333-4444-555555555555").text
    assert "<th>Part</th>" not in client.get(f"/models/{ID}").text


def test_viewing_changes_nothing(client, full, library):
    """OTH-04: loading the page never modifies files."""
    before = snapshot(library)
    client.get(f"/models/{ID}")
    assert snapshot(library) == before
