"""The details page of a model and of a group (specs/areas/details.md)."""

import html
import os
import re
import struct
import zlib
from datetime import datetime

import pytest
from conftest import STL_BYTES, client_for, make_group, make_model, put, put_model, snapshot

from threedbutler.settings import Settings, save_settings
from threedbutler.sidecar import read_sidecar, write_sidecar
from threedbutler.web.app import timestamp

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e81"
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e82"
PAGE = f"/models/{HOOK}"
CLOUD = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e52"
LOOSE = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e53"
CLIP = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e83"
EMPTY = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e84"
RACK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e85"
GROUP = "9a1e0c6e-0000-4000-8000-000000001501"
CORE = "9a1e0c6e-0000-4000-8000-000000001502"
GEARS = "9a1e0c6e-0000-4000-8000-000000001503"
BOX = "9a1e0c6e-0000-4000-8000-000000001505"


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


@pytest.fixture
def configured(config_dir, library):
    save_settings(config_dir, Settings(library, 8765))
    make_model(library, "Home/Study/Cable Clip", keywords=["desk", "cable"])
    make_model(library, "Home/Kitchen/Lid rack")
    make_model(library, "Node Panel")
    return client_for(config_dir)


def section(page_text, css_class):
    start = page_text.index(f'class="{css_class}"')
    return page_text[start:page_text.index("</section>", start)]


@pytest.fixture
def members_web(config_dir, library):
    make_model(library, "Home/Hook", id=HOOK, files=("left.stl", "right.stl"), keywords=["wall"], description="Two hooks")
    for name in ("Cloud", "Rain"):
        make_model(library, f"Home/Shelf/{name}", keywords=["wall"])
    folder = put(make_group(library, "Home/Shelf", SHELF, description="Both"), "screw.stl")
    (folder / "notes.txt").write_text("x", encoding="utf-8")
    return client_for(config_dir, library, follow_redirects=False)


def trail(page_text):
    """TRL-01: the category in the top bar."""
    start = page_text.index('<nav class="trail"')
    return page_text[start:page_text.index("</nav>", start)]


@pytest.fixture
def slatwall_web(config_dir, library):
    make_group(library, "Home/Slatwall/Shelf", SHELF)
    make_model(library, "Home/Slatwall/Shelf/Cloud", id=CLOUD)
    make_model(library, "Home/Slatwall/Hook", id=HOOK, files=("a.stl", "b.stl"))
    make_model(library, "Loose", id=LOOSE)
    return client_for(config_dir, library, follow_redirects=False)


@pytest.fixture
def shelf_web(config_dir, library):
    make_model(library, "Home/Hook", id=HOOK, files=("left.stl", "right.stl"), keywords=["wall"], license="CC0",
               creator_name="Maker Max", description="Two hooks", source_urls=["https://example.org/x"])
    make_model(library, "Home/Clip", id=CLIP, files=("Clip.stl",))
    make_model(library, "Home/Empty", id=EMPTY, files=())
    make_model(library, "Home/Shelf/Cloud")
    make_group(library, "Home/Shelf", SHELF, description="All of them")
    (library / "Home/Shelf/screw.stl").write_bytes(b"solid x\nendsolid x\n")
    make_model(library, "Home/Rack/Bar")
    make_group(library, "Home/Rack", RACK, description="All of them")
    return client_for(config_dir, library, follow_redirects=False)


def title_row(page):
    return re.search(r'<div class="title-row">(.*?)</div>', page, re.DOTALL).group(1)


def group(page_text, key):
    """One group of the file list (DET-04): its tbody."""
    start = page_text.index(f'class="files-group files-{key}"')
    return page_text[start:page_text.index("</tbody>", start)]


def png(width: int = 2, height: int = 1) -> bytes:
    """A small valid PNG."""
    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + b"\xff\x00\x00" * width for _ in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def model(library, rel="Home/Shelf", files=(), images=(), **fields):
    directory = make_model(library, rel, id=fields.pop("id", ID), files=files, **fields)
    for name in images:
        (directory / name).write_bytes(png())
    return directory


@pytest.fixture
def rack(library):
    return make_model(library, "Home/Lid rack", id=ID, files=("lid.stl", "info.pdf", "setup.command"))


@pytest.fixture
def rack_client(config_dir, library, rack, opener):
    return client_for(config_dir, library, opener=opener)


@pytest.fixture
def gear_client(config_dir, library):
    make_group(library, "Workshop/Gear Kit", GROUP)
    make_model(library, "Workshop/Gear Kit/Core", id=CORE, files=("a.stl", "b.stl", "c.stl"))
    make_model(library, "Workshop/Gear Kit/Gear Set", id=GEARS, files=("gear.stl",))
    make_model(library, "Workshop/Gear Kit/Spare", id=EMPTY, files=())
    make_model(library, "Workshop/Gear Box", id=BOX, files=("box.scad", "lid.scad", "box.stl", "notes.txt"),
               file_info={"box.scad": {"part_name": "Box"}, "box.stl": {"part_name": "Box"},
                          "lid.scad": {"part_name": "Lid"}})
    return client_for(config_dir, library)


def member(page: str, member_id: str) -> str:
    match = re.search(rf'<details class="member" open data-member="{member_id}">(.*?)</details>', page, re.DOTALL)
    assert match, f"no expanded member section for {member_id}"
    return match.group(1)


def parts(library):
    return make_model(library, "Hook", id=HOOK, files=("a.stl", "b.stl", "c.FCStd"),
                      file_info={"a.stl": {"part_name": "body"}, "b.stl": {"part_name": "lid"}})


# --- the page (DET-01, DET-02, DET-02a, INE-21) -------------------------------------------------------------

def test_reachable_from_overview_by_uuid(client, full):
    """DET-01."""
    assert f'href="/models/{ID}"' in client.get("/").text
    assert client.get(f"/models/{ID}").status_code == 200


def test_the_page_of_an_unknown_model(client):
    assert client.get("/models/unknown").status_code == 404


def test_all_fields_are_shown(client, full):
    """DET-02."""
    text = client.get(f"/models/{ID}").text
    assert "Original title" not in text and "Pot Lid Rack" not in text  # not shown, kept in the file
    for expected in ("Lid rack", "Maker Max", "CC BY 4.0", "kitchen", "gift",
                     "https://www.printables.com/model/1", "lid.stl", ID,
                     timestamp("2026-01-02T08:30:00+00:00"), timestamp("2026-02-03T09:45:00+00:00")):
        assert html.escape(expected) in text, expected
    assert html.escape(timestamp("2026-03-01T10:00:00+00:00")) not in text  # from an older version


def test_empty_fields_say_not_set(client, library):
    """DET-02: fields without a value are visible as such."""
    make_model(library, "Hook", id=ID)
    info = section(client.get(f"/models/{ID}").text, "record-info")
    assert info.count("not set") == 3  # creator, license, source links; the thumbnail file is in "More information"
    assert "never" not in info


def test_rarely_needed_fields_are_collapsed(client, full):
    """DET-02a, AC-DET-02: closed by default, everything still in the page."""
    info = client.get(f"/models/{ID}").text
    start = info.index('<details class="more-info">')
    end = info.index("</details>", start)
    more, rest = info[start:end], info[:start] + info[end:]
    assert "<summary>More information</summary>" in more
    for name in ("Thumbnail file", "Added", "Changed", "ID"):
        assert f"<dt>{name}</dt>" in more and f"<dt>{name}</dt>" not in rest
    assert "Metadata fetched" not in info
    for name in ("Creator", "License", "Source links"):
        assert f"<dt>{name}</dt>" in rest


def test_timestamps_in_local_time():
    value = "2026-01-02T08:30:00+00:00"
    expected = datetime.fromisoformat(value).astimezone().strftime("%Y-%m-%d %H:%M")
    assert timestamp(value) == expected
    assert timestamp(datetime.fromisoformat(value)) == expected
    assert timestamp("garbage") == "garbage"
    assert timestamp(None) == ""


def test_viewing_changes_nothing(client, full, library):
    """OTH-04: loading the page never modifies files."""
    before = snapshot(library)
    client.get(f"/models/{ID}")
    assert snapshot(library) == before


@pytest.mark.parametrize("name", ["model", "group"])
def test_an_automatic_thumbnail_is_called_so(client, library, name):
    """AC-DET-02."""
    make_model(library, "Shelf/Hook", id=HOOK)
    (library / "Shelf/frame.stl").write_bytes(STL_BYTES)
    make_group(library, "Shelf", SHELF)
    page = client.get(PAGE if name == "model" else f"/groups/{SHELF}").text
    assert '<dt>Thumbnail file</dt><dd><span class="unset">automatic</span></dd>' in page


@pytest.mark.parametrize(("address", "folder"), [(f"/models/{HOOK}", "Hook"), (f"/groups/{SHELF}", "Shelf")])
def test_description_and_directory(members_web, library, address, folder):
    """AC-VIS-08, INE-21, DET-02a: "More information" ends the page; the directory is its last entry."""
    page = members_web.get(address).text
    assert page.index('class="details-main"') < page.index("description-block") < page.index('class="viewer')
    more = page[page.index('class="more-info"'):]
    assert "<section" not in more and "<table" not in more
    last = re.findall(r"<dt>([^<]*)</dt><dd>(.*?)</dd>", more, re.DOTALL)[-1]
    assert last == ("Folder", f"<code>{library}{os.sep}Home{os.sep}{folder}</code>")  # with \\ on Windows
    assert "Directory" not in page and "Added files are copied" not in page


# --- source links and description (DET-06, DET-10) ----------------------------------------------------------

def test_source_link_opens_in_new_tab(client, full):
    """DET-06."""
    text = client.get(f"/models/{ID}").text
    assert ('<a href="https://www.printables.com/model/1" target="_blank" rel="noopener noreferrer">'
            in text)


def test_non_web_source_link_is_not_clickable(client, full):
    """AC-DET-05: only http(s) links become links; a hand-edited javascript: URL stays text."""
    text = client.get(f"/models/{ID}").text
    assert 'href="javascript:' not in text
    assert "javascript:alert(1)" in text


def test_a_malformed_source_link_is_text(client, library):
    """AC-DET-05."""
    links = ["http://[x", "javascript:alert(1)", "https://example.org/a"]
    make_model(library, "Hook", id=HOOK, license="SDFL", source_urls=links)
    response = client.get(PAGE)
    assert response.status_code == 200
    links = response.text.split('<dd data-field="source_urls">')[1].split("</dd>")[0]
    assert "<div>http://[x</div>" in links and "<div>javascript:alert(1)</div>" in links
    assert re.findall('href="([^"]*)"', links) == ["https://example.org/a"]


def test_description_is_plain_text(client, full):
    """DET-10 AC-DET-04: HTML is shown as text; line breaks are kept (white-space in CSS, UI test)."""
    description = section(client.get(f"/models/{ID}").text, "description")
    assert "Line 1\nLine 2 &lt;b&gt;x&lt;/b&gt;" in description
    assert "<b>" not in description


# --- the category and the icons at the title (TRL-07, INE-11) -----------------------------------------------

def test_location_links_to_filtered_overview(client, full):
    """TRL-05, DEP-19."""
    location = trail(client.get(f"/models/{ID}").text)
    assert 'href="/?cat=Home"' in location
    assert 'href="/?cat=Home%2FKitchen"' in location  # DEP-05


def test_without_category(client, library):
    make_model(library, "Hook", id=ID)
    location = trail(client.get(f"/models/{ID}").text)
    assert "Uncategorized" in location  # DEP-03


def test_actions_at_the_title_are_icons(client, full):
    """TRL-07, DET-11, INE-11: icons with accessible names, no visible text."""
    page = client.get(f"/models/{ID}").text
    row = page[page.index('class="title-row"'):page.index("</div>", page.index('class="title-row"'))]
    assert "<h1>Lid rack</h1>" in row and "/edit" not in row and "<svg" in row
    assert 'aria-label="Add to a group" title="Add to a group"' in row  # TRL-07
    assert 'aria-label="Delete model" title="Delete model"' in row
    assert "category-pen" not in page
    assert ">Edit files</a>" not in page and ">Move</a>" not in page and ">Delete model</a>" not in page


def test_the_icons_at_the_title(slatwall_web):
    """TRL-07, INE-11: the edit icon is not among them; deleting last."""
    row = re.search(r'<div class="title-row">(.*?)</div>', slatwall_web.get(f"/models/{HOOK}").text, re.DOTALL).group(1)
    assert re.findall(r'aria-label="([^"]*)"', row) == ["Add to a group", "Split into models", "Delete model"]
    assert [int(w) for w in re.findall(r'<svg[^>]* width="(\d+)"', row)] == [16, 16, 16]
    member = slatwall_web.get(f"/models/{CLOUD}").text
    assert 'aria-label="Change group"' in re.search(r'<div class="title-row">(.*?)</div>', member, re.DOTALL).group(1)


@pytest.mark.parametrize(("address", "noun"), [(f"/models/{HOOK}", "model"), (f"/groups/{SHELF}", "group")])
def test_deleting_at_the_title(shelf_web, address, noun):
    """AC-DET-28, INE-11: the last icon; "Cancel" leads back to the details page."""
    links = re.findall(r'<a class="icon-link[^>]*>', title_row(shelf_web.get(address).text))
    assert f'href="{address}/delete"' in links[-1] and "data-dialog" in links[-1]
    assert f'aria-label="Delete {noun}" title="Delete {noun}"' in links[-1]
    assert re.search(rf'href="{address}" data-cancel', shelf_web.get(f"{address}/delete").text)


# --- the files (DET-04, DET-11, SUB-02) ---------------------------------------------------------------------

def test_files_grouped_by_category(client, full):
    """AC-DET-08 (DET-04): one table, a group per category, in the order CAD, printable, other."""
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
    """AC-DET-08 (DET-04): a slim group row with name and number of files."""
    text = client.get(f"/models/{ID}").text
    assert 'class="group-row"' in group(text, "cad")
    assert "CAD files · 1" in group(text, "cad")
    assert "Printable files · 2" in group(text, "printable")
    assert "Other files · 3" in group(text, "other")


def test_other_files_in_own_group(client, full):
    """DET-04, FIL-04; link files are listed too."""
    other = group(client.get(f"/models/{ID}").text, "other")
    for name in ("info.pdf", "parts.zip", "Printables.webloc"):
        assert name in other
    assert "PDF" in other and "ZIP" in other


def test_images_have_their_own_group_in_the_file_list(client, library):
    """AC-DET-08: between "Printable files" and "Other files"."""
    directory = model(library, files=("part.stl",), images=("photo.jpg",))
    (directory / "README.txt").write_text("read me", encoding="utf-8")
    page = client.get(f"/models/{ID}").text
    rows = re.findall(r'scope="rowgroup">([^<]*)</th>', page)
    assert rows == ["Printable files · 1", "Images · 1", "Other files · 1"]
    images = page.split("Images · 1", 1)[1].split("Other files", 1)[0]
    assert "photo.jpg" in images and "README.txt" not in images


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
    """AC-DET-10 (DET-11): "Edit files" and "Show folder" in the header line, above the table."""
    text = section(client.get(f"/models/{ID}").text, "file-list")
    header = text[:text.index("<table")]
    assert 'aria-label="Show folder in file manager"' in header
    assert 'aria-label="Edit files" title="Edit files"' in header and "Add files" not in header  # INE-26
    assert 'aria-label="Show folder in file manager" title="Show folder in file manager"' in header
    assert ">Show folder in file manager<" not in header
    assert header.count("<svg") == 3  # edit files, automatic thumbnail (PRV-15), show folder
    # the edit icon directly after the heading, the folder icon at the end
    assert header.index("</h2>") < header.index("Edit files") < header.index("reveal")


def test_show_folder_is_above_the_file_lists(rack_client):
    """DET-11: the folder button comes before the first file list."""
    page = rack_client.get(f"/models/{ID}").text
    assert page.index('aria-label="Show folder in file manager"') < page.index('<table class="files"')


def test_part_names_shown_when_present(client, full, library):
    """DET-02 (file_info); the part name column appears only when a part name exists.
    PRT-11: not for single-part models such as `full` (one STL, one 3MF)."""
    tray = "11111111-2222-3333-4444-555555555555"
    make_model(library, "Tray", id=tray, files=("left.stl", "right.stl"), file_info={"left.stl": {"part_name": "holder"}})
    make_model(library, "Hook", id="22222222-2222-3333-4444-555555555555", files=("a.stl", "b.stl"))
    client.post("/rescan")
    text = client.get(f"/models/{tray}").text
    assert "<th>Part</th>" in section(text, "file-list") and "holder" in group(text, "printable")
    assert "<th>Part</th>" not in client.get("/models/22222222-2222-3333-4444-555555555555").text
    assert "<th>Part</th>" not in client.get(f"/models/{ID}").text


def test_files_in_sub_folders_are_shown_and_served(library, config_dir):
    """AC-NAM-05, SUB-02."""
    directory = put_model(library, "Knight", "knight.stl", "Base/a b.stl", "docs/info.txt", id=ID)
    web = client_for(config_dir, library)
    page = web.get(f"/models/{ID}").text
    assert page.index("knight.stl</td>") < page.index("Base/a b.stl</td>")
    assert "?preview=Base/a%20b.stl" in page
    assert web.get(f"/models/{ID}/files/Base/a%20b.stl").content == STL_BYTES
    assert 'data-src="/models/' + ID + '/files/Base/a%20b.stl"' in web.get(f"/models/{ID}?preview=Base/a%20b.stl").text
    for bad in ("Base/none.stl", "../Knight/knight.stl", "Base/%2e%2e/knight.stl", "%2e%2e/Knight/knight.stl"):
        assert web.get(f"/models/{ID}/files/{bad}").status_code == 404
    web.post(f"/models/{ID}/thumbnail-file", data={"name": "Base/a b.stl"})
    assert read_sidecar(directory).preview_file == "Base/a b.stl"


def test_folder_is_left_out_of_the_name_while_the_part_repeats_it(library, config_dir):
    """AC-DET-09, SUB-02."""
    directory = put_model(library, "Knight", "a.stl", "Base/Large/b.stl", id=ID,
                      file_info={"Base/Large/b.stl": {"part_name": "Base / Large"}})
    web = client_for(config_dir, library)
    short = '<span title="Base/Large/b.stl">b.stl</span></td><td>Base / Large</td>'
    label = '<span class="viewer-name" title="Base/Large/b.stl">'
    page = web.get(f"/models/{ID}?preview=Base/Large/b.stl").text
    assert short in page and label + "b.stl</span>" in page
    assert short in web.get(f"/models/{ID}?group=part").text
    assert "<td>Base/Large/b.stl<" in web.get(f"/models/{ID}/edit").text
    for part in ("Foot", ""):
        record = read_sidecar(directory)
        record.file_info["Base/Large/b.stl"]["part_name"] = part
        write_sidecar(directory, record)
        page = client_for(config_dir, library).get(f"/models/{ID}?preview=Base/Large/b.stl").text
        assert "<td>Base/Large/b.stl</td>" in page and label + "Base/Large/b.stl</span>" in page


def test_headings_of_members_once(members_web):
    """INE-23."""
    page = members_web.get(f"/groups/{SHELF}").text
    members = page[page.index('<section class="members"'):]
    assert members.count('class="files member-headings" aria-hidden="true"') == 1
    assert members.count('<thead class="visually-hidden">') == 2


# --- collapsing (COL-01, COL-05, COL-06) --------------------------------------------------------------------

def test_member_sections_are_disclosures_with_title_link_and_count(gear_client):
    """COL-01, COL-05, COL-06: a disclosure per member, open, its title a link, its count shown."""
    page = gear_client.get(f"/groups/{GROUP}").text
    core = member(page, CORE)
    summary = re.search(r"<summary>(.*?)</summary>", core, re.DOTALL).group(1)
    assert f'<a href="/models/{CORE}">Core</a>' in summary
    assert "3 files" in summary
    assert "<table" in core.split("</summary>")[1]
    assert "1 file<" in member(page, GEARS)
    spare = member(page, EMPTY)
    assert "0 files" in spare and "No files." in spare


def test_members_carry_their_key_and_no_collapse_all(gear_client):
    """COL-05: the members name their group; there is no "Collapse all" or "Expand all"."""
    page = gear_client.get(f"/groups/{GROUP}").text
    members = re.search(r'<section class="members"[^>]*>', page).group(0)
    assert f'data-collapse-key="group:{GROUP}"' in members
    assert "Collapse all" not in page and "Expand all" not in page


@pytest.mark.parametrize("path", [f"/groups/{GROUP}", f"/models/{BOX}"])
def test_pages_load_the_section_script(gear_client, path):
    """COL-01, COL-05: the script is part of the group and model pages."""
    page = gear_client.get(path).text
    assert re.search(r'<script src="/static/sections\.js(\?[^"]*)?" defer></script>', page)


def test_section_script_is_served(gear_client):
    response = gear_client.get("/static/sections.js")
    assert response.status_code == 200
    assert "localStorage" in response.text


def test_file_sections_carry_their_keys(gear_client):
    """COL-01, COL-05: the table names the model and grouping; each section has a key."""
    page = gear_client.get(f"/models/{BOX}").text
    assert f'data-collapse-key="model:{BOX}:type"' in page
    keys = re.findall(r'<tbody class="files-group[^"]*" data-section="([^"]*)">', page)
    assert keys == ["cad", "printable", "other"]
    page = gear_client.get(f"/models/{BOX}?group=part").text
    assert f'data-collapse-key="model:{BOX}:part"' in page
    keys = re.findall(r'<tbody class="files-group[^"]*" data-section="([^"]*)">', page)
    assert keys == ["Box", "Lid", "Without part name"]


def test_file_sections_have_no_control_without_the_script(gear_client):
    """COL-06: the page as sent shows every section expanded and offers no control."""
    page = gear_client.get(f"/models/{BOX}").text
    assert "section-toggle" not in page
    assert "collapsed" not in re.findall(r'<tbody class="([^"]*)"', page)[0]


# --- what stays on the page (DET-18) ------------------------------------------------------------------------

def test_choosing_a_thumbnail_keeps_the_grouping(client, library):
    """AC-DET-14: with the form of the page, also back to the automatic choice."""
    parts(library)
    for address, label in ((f"{PAGE}?group=part&preview=b.stl", "Use b.stl as thumbnail"),
                           (f"{PAGE}?group=part&preview=b.stl", "Choose the thumbnail automatically")):
        page = client.get(address).text
        form = next(f for f in re.findall(r"<form.*?</form>", page, re.DOTALL) if f'aria-label="{label}' in f)
        data = dict(re.findall(r'<input type="hidden" name="(\w+)" value="([^"]*)">', form))
        response = client.post(f"{PAGE}/thumbnail-file", data=data, follow_redirects=False)
        assert response.headers["location"] == f"{PAGE}?preview=b.stl&group=part"
    assert "group=" not in client.post(f"{PAGE}/thumbnail-file", data={"name": "b.stl"}, follow_redirects=False).headers["location"]


def test_changing_the_grouping_keeps_the_file_in_the_view(client, library):
    """AC-DET-14."""
    parts(library)
    choice = client.get(f"{PAGE}?group=part&preview=b.stl").text.split('class="group-choice"')[1].split("</nav>")[0]
    assert re.findall('href="([^"]*)"', choice) == ["?group=type&amp;preview=b.stl", "?group=part&amp;preview=b.stl"]
