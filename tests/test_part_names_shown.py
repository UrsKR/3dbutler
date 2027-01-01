"""Part names in place of file names (specs/areas/file-names.md, PNF-01 to PNF-05)."""

import json
import re
from html import unescape

import pytest
from conftest import STL_BYTES, client_for, make_group, make_model, put, put_model
from meshes import fcstd

from threedbutler.filetypes import FileCategory
from threedbutler.library import FileEntry, model_files
from threedbutler.parts import shown_part_names

SHELF = "9a1e0c6e-0000-4000-8000-000000001601"
GROUP = "9a1e0c6e-0000-4000-8000-000000001602"
CORE = "9a1e0c6e-0000-4000-8000-000000001603"
GEARS = "9a1e0c6e-0000-4000-8000-000000001604"
SHELF_PARTS = {"bracket_final2.stl": {"part_name": "bracket"}, "bracket.FCStd": {"part_name": "bracket"},
               "shelf.stl": {"part_name": "shelf"}}


def entry(name, category=FileCategory.PRINTABLE):
    return FileEntry(name, category, 1, 0.0)


@pytest.fixture
def client(config_dir, library):
    shelf = make_model(library, "Home/Shelf", id=SHELF, files=("bracket_final2.stl", "shelf.stl"),
                       file_info=SHELF_PARTS)
    fcstd(shelf / "bracket.FCStd")
    (shelf / "README.md").write_text("Shelf", encoding="utf-8")
    group = make_group(library, "Workshop/Gear Kit", GROUP, file_info={"frame.stl": {"part_name": "frame"}, "kit.FCStd": {"part_name": "frame"},
                        "lid.stl": {"part_name": "lid"}})
    put(group, "frame.stl", "lid.stl")
    fcstd(group / "kit.FCStd")
    make_model(library, "Workshop/Gear Kit/Core", id=CORE, files=("core_v3.stl", "cover_final.stl"),
               file_info={"core_v3.stl": {"part_name": "core"}, "cover_final.stl": {"part_name": "cover"}})
    make_model(library, "Workshop/Gear Kit/Gear Set", id=GEARS, files=("gear_a.stl", "gear_b.stl"),
               file_info={"gear_a.stl": {"part_name": "gear a"}})
    return client_for(config_dir, library), shelf


def name_cells(html: str) -> list[str]:
    """The first cell of every file row, as HTML."""
    return [m for m in re.findall(r"<tr><td>(.*?)</td>", html, re.DOTALL)]


def named(part: str, file: str) -> str:
    return f'<span class="part-label" title="{file}">{part}</span>'


def add_named_pdf(shelf):
    (shelf / "manual.pdf").write_bytes(b"%PDF-1.4\n")
    sidecar = shelf / "3dbutler.json"
    data = json.loads(sidecar.read_text(encoding="utf-8"))
    data["file_info"]["manual.pdf"] = {"part_name": "manual"}
    sidecar.write_text(json.dumps(data), encoding="utf-8")


def group_section(page: str, member_id: str) -> str:
    return re.search(rf'data-member="{member_id}">(.*?)</details>', page, re.DOTALL).group(1)


# --- the condition (PNF-01) ---------------------------------------------------------------------------------

def test_all_cad_and_printable_named():
    files = [entry("a.stl"), entry("b.stl"), entry("a.FCStd", FileCategory.CAD), entry("notes.txt", FileCategory.OTHER)]
    info = {"a.stl": {"part_name": "arm"}, "b.stl": {"part_name": "base"}, "a.FCStd": {"part_name": "arm"},
            "notes.txt": {"part_name": "notes"}}
    assert shown_part_names(files, info) == {"a.stl": "arm", "b.stl": "base", "a.FCStd": "arm", "notes.txt": "notes"}


def test_other_files_count_only_when_named():
    """Q-207: other files need no part name; an other file with one shows it."""
    files = [entry("a.stl"), entry("b.stl"), entry("notes.txt", FileCategory.OTHER), entry("x.pdf", FileCategory.OTHER)]
    info = {"a.stl": {"part_name": "arm"}, "b.stl": {"part_name": "base"}, "x.pdf": {"part_name": " manual "}}
    assert shown_part_names(files, info) == {"a.stl": "arm", "b.stl": "base", "x.pdf": "manual"}
    assert shown_part_names(files, {"x.pdf": {"part_name": "manual"}}) == {}


def test_one_missing_name_shows_file_names():
    files = [entry("a.stl"), entry("b.stl")]
    assert shown_part_names(files, {"a.stl": {"part_name": "arm"}}) == {}
    assert shown_part_names(files, {"a.stl": {"part_name": "arm"}, "b.stl": {"part_name": "  "}}) == {}


def test_single_part_and_no_parts_show_file_names():
    """PRT-11 (Q-211): a single-part model never shows part names; neither does one without CAD or printable."""
    assert shown_part_names([entry("a.stl"), entry("a.FCStd", FileCategory.CAD)],
                            {"a.stl": {"part_name": "arm"}, "a.FCStd": {"part_name": "arm"}}) == {}
    assert shown_part_names([entry("notes.txt", FileCategory.OTHER)], {"notes.txt": {"part_name": "x"}}) == {}


def test_part_names_replace_file_names_only_when_unique(library):
    info = {"STL/d.stl": {"part_name": "STL"}, "Supported/d.stl": {"part_name": "Supported"}}
    directory = put_model(library, "Dragon", "STL/d.stl", "Supported/d.stl", file_info=info)
    assert shown_part_names(model_files(directory), info) == {"STL/d.stl": "STL", "Supported/d.stl": "Supported"}
    put(directory, "Supported/e.stl")
    info["Supported/e.stl"] = {"part_name": "supported"}
    assert shown_part_names(model_files(directory), info) == {}


# --- on the pages -------------------------------------------------------------------------------------------

def test_model_shows_part_names(client):
    """AC-NAM-08, PNF-01, PNF-03: part names with the file name as tooltip; a file without one by its file name."""
    http, _ = client
    cells = name_cells(http.get(f"/models/{SHELF}").text)
    assert named("bracket", "bracket.FCStd") in cells
    assert named("bracket", "bracket_final2.stl") in cells
    assert named("shelf", "shelf.stl") in cells
    assert "README.md" in cells


def test_other_file_with_part_name_shows_it(client):
    """AC-NAM-08 (PNF-01, Q-207): a PDF with a part name shows it; without the condition, its file name."""
    http, shelf = client
    add_named_pdf(shelf)
    cells = name_cells(http.get(f"/models/{SHELF}").text)
    assert named("manual", "manual.pdf") in cells and "README.md" in cells


def test_other_file_shows_file_name_without_the_condition(client):
    """AC-NAM-08 (Q-207): with an unnamed STL, the PDF shows its file name again."""
    http, shelf = client
    add_named_pdf(shelf)
    (shelf / "hook.stl").write_bytes(STL_BYTES)
    assert "manual.pdf" in name_cells(http.get(f"/models/{SHELF}").text)


def test_model_without_part_column_while_names_shown(client):
    """AC-NAM-08, PNF-04."""
    http, _ = client
    page = http.get(f"/models/{SHELF}").text
    assert "<th>Part</th>" not in page and 'class="col-part"' not in page
    assert re.search(r'<tr class="group-row"><th colspan="5"', page)


def test_one_unnamed_file_brings_file_names_back(client):
    """AC-NAM-08."""
    http, shelf = client
    (shelf / "hook.stl").write_bytes(STL_BYTES)
    page = http.get(f"/models/{SHELF}").text
    assert 'class="part-label"' not in page
    assert {"bracket_final2.stl", "bracket.FCStd", "shelf.stl", "hook.stl"} <= set(name_cells(page))
    assert "<th>Part</th>" in page


def test_actions_keep_the_file_name(client):
    """Considerations (tooltip and accessibility): the file's own actions name the file."""
    http, _ = client
    page = http.get(f"/models/{SHELF}").text
    assert 'aria-label="Preview bracket_final2.stl (current thumbnail)"' in page
    assert 'aria-label="Open bracket_final2.stl"' in page


def test_3d_view_uses_the_part_name(client):
    """AC-NAM-11, PNF-05. shelf.stl is made the thumbnail, so that the view offers the action for the bracket."""
    http, shelf = client
    sidecar = shelf / "3dbutler.json"
    sidecar.write_text(json.dumps(json.loads(sidecar.read_text(encoding="utf-8")) | {"preview_file": "shelf.stl"}),
                       encoding="utf-8")
    page = unescape(http.get(f"/models/{SHELF}?preview=bracket_final2.stl").text)
    assert '<span class="viewer-name" title="bracket_final2.stl">bracket</span>' in page
    assert 'aria-label="Use bracket as thumbnail"' in page
    assert 'data-name="bracket"' in page
    assert 'aria-label="3D view of bracket"' in page
    assert "Loading bracket…" in page
    assert 'data-src="/models/' + SHELF + '/files/bracket_final2.stl"' in page
    assert '<input type="hidden" name="name" value="bracket_final2.stl">' in page


def test_3d_view_keeps_the_file_name_without_part_names(client):
    http, shelf = client
    (shelf / "hook.stl").write_bytes(STL_BYTES)
    page = unescape(http.get(f"/models/{SHELF}?preview=bracket_final2.stl").text)
    assert '<span class="viewer-name" title="bracket_final2.stl">bracket_final2.stl</span>' in page


def test_group_members_decide_one_by_one(client):
    """AC-NAM-10, PNF-02 (Q-210)."""
    http, _ = client
    page = http.get(f"/groups/{GROUP}").text
    core = name_cells(group_section(page, CORE))
    assert named("core", "core_v3.stl") in core and named("cover", "cover_final.stl") in core
    gears = name_cells(group_section(page, GEARS))
    assert gears == ["gear_a.stl", "gear_b.stl"]


def test_group_own_files_like_a_member(client):
    """AC-NAM-10, PNF-02 (Q-284)."""
    http, _ = client
    page = http.get(f"/groups/{GROUP}").text
    own = page.split('aria-label="Files"', 1)[1].split('class="members"', 1)[0]
    cells = name_cells(own)
    assert named("frame", "frame.stl") in cells and named("frame", "kit.FCStd") in cells
    assert named("lid", "lid.stl") in cells


def test_group_3d_view_uses_the_member_part_name(client):
    """PNF-05 on the group page; a member's actions keep the file name."""
    http, _ = client
    page = unescape(http.get(f"/groups/{GROUP}?preview=Core/core_v3.stl").text)
    assert '<span class="viewer-name" title="Core/core_v3.stl">core</span>' in page
    assert 'aria-label="Use core as thumbnail"' in page
    assert 'aria-label="Open core_v3.stl"' in page
    page = unescape(http.get(f"/groups/{GROUP}?preview=Gear Set/gear_a.stl").text)
    assert '<span class="viewer-name" title="Gear Set/gear_a.stl">Gear Set/gear_a.stl</span>' in page
