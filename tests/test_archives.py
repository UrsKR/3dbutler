"""ZIP archives in the folders of models and groups (specs/areas/file-types.md)."""

import io
import re
import stat
import time
import zipfile
from html import unescape
from pathlib import Path

import pytest
from conftest import STL_BYTES, client_for, make_group, make_model, snapshot

from threedbutler import preview
from threedbutler.library import Library

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e90"
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e45"
KNIGHT = "Knight/knight.stl"
README = "Knight/README.txt"
PNG = b"\x89PNG\r\n\x1a\n" + b"p" * 20


def pack(archive: Path, *names, content=STL_BYTES) -> Path:
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as target:
        for name in names:
            info = zipfile.ZipInfo("x", (2001, 9, 9, 1, 46, 40))
            info.filename = name  # as it is, also with "\\" on Windows
            info.compress_type = zipfile.ZIP_DEFLATED
            target.writestr(info, PNG if name.endswith(".png") else content)
    return archive


def change_entries(archive: Path, offset_local: int, offset_central: int, value: int, only: bytes = b"") -> None:
    """Write a number into the headers of the files, e.g. the mark for a password, which zipfile cannot write."""
    data = bytearray(archive.read_bytes())
    for signature, offset, name_at in ((b"PK\x03\x04", offset_local, 30), (b"PK\x01\x02", offset_central, 46)):
        for found in re.finditer(re.escape(signature), bytes(data)):
            if bytes(data[found.start() + name_at:]).startswith(only):
                data[found.start() + offset] = value
    archive.write_bytes(data)


def lock(archive: Path, only: str = "") -> None:
    change_entries(archive, 6, 8, 1, only.encode())


@pytest.fixture
def model(library):
    return make_model(library, "Home/Rewards", id=ID)


@pytest.fixture
def web(config_dir, library, model):
    return client_for(config_dir, library)


def page(web, preview=None, kind="models", id=ID) -> str:
    answer = web.get(f"/{kind}/{id}", params={"preview": preview} if preview else {})
    assert answer.status_code == 200
    return answer.text


def file_row(text: str, name="rewards.zip") -> str:
    """The cells of the archive itself, without its list."""
    return next(r for r in re.findall(r"<tr>.*?</tr>", text, re.DOTALL) if f"<td>{name}</td>" in r)


def listed(text: str) -> list[list[str]]:
    """Path, format and size of the files in the list of an archive."""
    rows = re.findall(r"<tr data-archived>(.*?)</tr>", text, re.DOTALL)
    return [[unescape(re.sub(r"<[^>]*>", "", cell)).strip() for cell in re.findall(r"<td.*?</td>", row, re.DOTALL)[:3]] for row in rows]


def previews(text: str) -> list[str]:
    return [unescape(name) for name in re.findall(r'aria-label="Preview ([^"]*?)(?: \(current thumbnail\))?"', text)]


# --- the list (ZIP-01, ZIP-07) ------------------------------------------------------------------------------

def test_the_files_in_an_archive(web, library, model):
    """AC-TYP-16 (ZIP-01, ZIP-08)."""
    pack(model / "rewards.zip", KNIGHT, README)
    before = snapshot(library)
    text = page(web)
    assert re.search(r'<button[^>]*aria-expanded="false"[^>]*>2 files</button>', file_row(text))
    assert re.search(r'<tr class="archive-files"[^>]* hidden>', text)
    size = f"{len(STL_BYTES)} bytes"
    assert listed(text) == [[KNIGHT, "Stereolithography", size], [README, "TXT", size]]
    assert snapshot(library) == before


def test_one_file(web, model):
    """AC-TYP-21 (ZIP-07, NFR-11)."""
    pack(model / "rewards.zip", "a.stl", ".DS_Store", "__MACOSX/._a.stl", "__MACOSX/a.stl", ".git/x.stl", "sub/Thumbs.db")
    assert ">1 file</button>" in file_row(page(web))


def test_folders_and_links_are_not_listed(web, model):
    with zipfile.ZipFile(model / "rewards.zip", "w") as target:
        target.writestr("Knight/", b"")
        link = zipfile.ZipInfo("link.stl")
        link.create_system, link.external_attr = 3, (stat.S_IFLNK | 0o777) << 16
        target.writestr(link, "/etc/passwd")
        target.writestr(KNIGHT, STL_BYTES)
    assert [row[0] for row in listed(page(web))] == [KNIGHT]


def test_sorted_by_path(web, model):
    """ZIP-01: ignoring case, as in the file list; some programs on Windows separate folders with "\\"."""
    pack(model / "rewards.zip", "b.stl", "Zoo\\z.stl", "A.stl", "../../c.stl")
    assert [row[0] for row in listed(page(web))] == ["A.stl", "b.stl", "c.stl", "Zoo/z.stl"]


def test_an_empty_archive(web, model):
    pack(model / "rewards.zip")
    row = file_row(page(web))
    assert "0 files" in row and "aria-expanded" not in row


def test_only_zip_archives_have_a_list(web, model):
    (model / "rewards.rar").write_bytes(b"Rar!")
    assert "archive" not in file_row(page(web), "rewards.rar")


def test_names_are_shown_as_text(web, model):
    name = "<b>&\"'#?%.stl"
    pack(model / "rewards.zip", name)
    text = page(web)
    assert [row[0] for row in listed(text)] == [name] and "<b>" not in text
    source = shown_source(page(web, f"rewards.zip/{name}"))
    assert web.get(source).content == STL_BYTES


def test_an_archive_in_a_sub_folder(web, model):
    """SUB-02."""
    (model / "More").mkdir()
    pack(model / "More" / "rewards.zip", KNIGHT, content=b"knight")
    assert web.get(shown_source(page(web, f"More/rewards.zip/{KNIGHT}"))).content == b"knight"


# --- "Preview" (ZIP-02) -------------------------------------------------------------------------------------

def shown_source(text: str) -> str:
    return unescape(re.search(r'<section class="viewer"[^>]*data-src="([^"]*)"', text).group(1))


def test_preview(web, library, model):
    """AC-TYP-17 (ZIP-02, ZIP-08)."""
    pack(model / "rewards.zip", KNIGHT, README, "photo.png", "part.gcode", "inner.zip", content=STL_BYTES + b"knight")
    before = snapshot(library)
    text = page(web)
    assert previews(text) == ["model.stl", KNIGHT, "photo.png"]
    links = [unescape(x) for x in re.findall(r'preview-link[^"]*" href="([^"]*)"', text)]
    text = web.get(f"/models/{ID}{links[1]}").text
    assert f'data-name="{KNIGHT}"' in text and 'data-format="stl"' in text and 'data-on-demand="false"' in text
    file = web.get(shown_source(text))
    assert file.content == STL_BYTES + b"knight" and file.headers["content-type"] == "application/octet-stream"
    assert snapshot(library) == before


def test_the_list_stays_open_for_the_shown_file(web, model):
    """ZIP-01, PRV-11: of the shown file only."""
    pack(model / "more.zip", KNIGHT)
    pack(model / "rewards.zip", KNIGHT)
    text = page(web, f"rewards.zip/{KNIGHT}")
    assert 'aria-expanded="true"' in file_row(text) and 'aria-expanded="false"' in file_row(text, "more.zip")
    assert len(re.findall(r'<tr class="archive-files"[^>]* hidden>', text)) == 1
    assert text.count('aria-current="true" aria-label="Preview') == 1


def test_an_image(web, model):
    """ZIP-02, IMG-05."""
    pack(model / "rewards.zip", "photo.png")
    text = page(web, "rewards.zip/photo.png")
    source = re.search(r'<img src="([^"]*)" alt="photo.png">', text).group(1)
    answer = web.get(source)
    assert answer.content == PNG and answer.headers["content-type"] == "image/png"


def test_no_other_actions(web, model):
    """ZIP-02: no "Open" and not as thumbnail."""
    pack(model / "rewards.zip", KNIGHT)
    text = page(web, f"rewards.zip/{KNIGHT}")
    assert 'aria-label="Open rewards.zip"' in text and f'aria-label="Open {KNIGHT}"' not in text
    assert f"Use {KNIGHT} as thumbnail" not in text
    for action, data in (("thumbnail-file", {}), ("file-action", {"action": "open"})):
        assert web.post(f"/models/{ID}/{action}", data={"name": f"rewards.zip/{KNIGHT}", **data}).status_code in (400, 404)


def test_a_large_file(web, model, monkeypatch):
    """AC-TYP-18 (ZIP-02, PRV-07): the size when unpacked counts."""
    monkeypatch.setattr(preview, "PREVIEW_LIMIT", 100_000)
    pack(model / "rewards.zip", KNIGHT, content=b"\0" * 400_000)
    assert (model / "rewards.zip").stat().st_size < 100_000
    text = page(web, f"rewards.zip/{KNIGHT}")
    assert 'data-on-demand="true"' in text and "Show preview (390.6 KB)" in text


def test_the_page_keeps_the_shown_file(web, model):
    """DET-18: also after the thumbnail was chosen automatically."""
    pack(model / "rewards.zip", KNIGHT)
    web.post(f"/models/{ID}/thumbnail-file", data={"name": "model.stl"})
    text = page(web, f"rewards.zip/{KNIGHT}")
    assert f'name="shown" value="rewards.zip/{KNIGHT}"' in text
    text = web.post(f"/models/{ID}/thumbnail-file", data={"name": "", "shown": f"rewards.zip/{KNIGHT}"}).text
    assert f'data-name="{KNIGHT}"' in text


def test_the_grouping_keeps_the_shown_file(web, library):
    """DET-18."""
    other = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e91"
    directory = make_model(library, "Lamp", id=other, files=("a.stl", "b.stl"),
                           file_info={"a.stl": {"part_name": "Base"}, "b.stl": {"part_name": "Shade"}})
    pack(directory / "rewards.zip", KNIGHT)
    web.post("/rescan")
    assert 'href="?group=part&amp;preview=rewards.zip/Knight/knight.stl"' in page(web, f"rewards.zip/{KNIGHT}", id=other)


@pytest.mark.parametrize("name", ["rewards.zip/none.stl", f"other.zip/{KNIGHT}", f"rewards.zip/{README}", "rewards.zip/",
                                  "rewards.zip/../model.stl"])
def test_what_cannot_be_shown(web, model, name):
    """The page shows its usual file, and the address gives nothing."""
    pack(model / "rewards.zip", KNIGHT, README)
    assert 'data-name="model.stl"' in page(web, name)
    assert web.get(f"/models/{ID}/files/{name.replace('..', '%2e%2e')}").status_code == 404


def test_the_page_of_a_group(web, library, config_dir):
    """ZIP-01, ZIP-02: for the group's own files and those of its members."""
    group = make_group(library, "Shelf", id=SHELF)
    member = make_model(group, "Hook")
    pack(group / "own.zip", "frame.stl")
    pack(member / "rewards.zip", KNIGHT, README)
    web = client_for(config_dir, library)
    text = page(web, kind="groups", id=SHELF)
    assert ">1 file</button>" in file_row(text, "own.zip") and ">2 files</button>" in file_row(text)
    text = page(web, f"Hook/rewards.zip/{KNIGHT}", "groups", SHELF)
    assert f'data-name="{KNIGHT}"' in text and "as thumbnail" not in text.split('class="viewer-bar"')[1].split("</section>")[0]
    assert web.get(shown_source(text)).content == STL_BYTES


# --- what cannot be read (ZIP-05) ---------------------------------------------------------------------------

@pytest.mark.parametrize("spoil", [lambda data: data[:len(data) // 2], lambda data: b"", lambda data: b"no archive" * 50])
def test_a_damaged_archive(web, model, spoil):
    """AC-TYP-19 (ZIP-05)."""
    archive = pack(model / "rewards.zip", KNIGHT, README)
    archive.write_bytes(spoil(archive.read_bytes()))
    text = page(web)
    assert "cannot be read" in file_row(text) and "archive-files" not in text


def test_files_with_a_password(web, model):
    """AC-TYP-19 (ZIP-05): only those files are concerned."""
    lock(pack(model / "rewards.zip", KNIGHT, README, "free.stl"), only="Knight")
    text = page(web)
    assert len(listed(text)) == 3 and previews(text) == ["model.stl", "free.stl"]
    assert "2 files have a password and cannot be shown." in text
    assert 'data-name="model.stl"' in page(web, f"rewards.zip/{KNIGHT}")
    assert web.get(f"/models/{ID}/files/rewards.zip/{KNIGHT}").status_code == 404


def test_files_packed_in_another_way(web, model):
    """ZIP-05: e.g. with "Deflate64", which Python cannot unpack."""
    change_entries(pack(model / "rewards.zip", KNIGHT), 8, 10, 9)
    text = page(web)
    assert previews(text) == ["model.stl"]
    assert "1 file is packed in a way that 3D Butler cannot read." in text


def test_no_reason_where_all_is_well(web, model):
    pack(model / "rewards.zip", KNIGHT)
    text = page(web)
    assert "password" not in text and "packed in a way" not in text


def test_a_file_that_is_damaged_inside(web, model):
    """ZIP-05, IMG-06: known before anything of it is sent."""
    archive = pack(model / "rewards.zip", KNIGHT, content=bytes(range(256)) * 2000)
    data = bytearray(archive.read_bytes())
    data[200:220] = b"\xff" * 20
    archive.write_bytes(data)
    assert ">1 file</button>" in file_row(page(web))
    assert web.get(f"/models/{ID}/files/rewards.zip/{KNIGHT}").status_code == 422


# --- large archives (ZIP-06) --------------------------------------------------------------------------------

def test_a_large_archive(web, model, monkeypatch):
    """AC-TYP-20 (ZIP-06): 3,000 files within a second, and only a small part of the archive is read."""
    archive = pack(model / "rewards.zip", *(f"Set {i % 30}/part {i}.stl" for i in range(3000)), content=bytes(2000) * 2)
    with zipfile.ZipFile(archive, "a", zipfile.ZIP_STORED) as target:
        target.writestr("large.bin", bytes(40_000_000))
    read, opened = [], io.open

    class Counted(io.FileIO):
        def readinto(self, buffer):
            count = super().readinto(buffer)
            read.append(count)
            return count

    monkeypatch.setattr(io, "open", lambda file, mode="r", *args, **more: io.BufferedReader(Counted(file)) if str(file) == str(archive)
                        else opened(file, mode, *args, **more))
    start = time.monotonic()
    text = page(web)
    assert time.monotonic() - start < 1 and len(listed(text)) == 3001
    assert 0 < sum(read) < 2_000_000


# --- the filter of the overview (ZIP-09) --------------------------------------------------------------------

def test_the_filter(library):
    """AC-TYP-22 (ZIP-09)."""
    for title, name in (("A", "rewards.zip"), ("B", "parts.RAR"), ("C", "x.7z"), ("D", "notes.pdf")):
        (make_model(library, title) / name).write_bytes(b"x")
    index = Library(library)
    found = {key: sorted(m.record.title for m in index.search(file_types=[key])) for key in ("archive", "other")}
    assert found == {"archive": ["A", "B", "C"], "other": ["D"]}


def test_archives_are_offered_after_images(library, config_dir):
    """ZIP-09, OVR-08."""
    (make_model(library, "A", files=("a.stl", "photo.png", "notes.pdf")) / "rewards.zip").write_bytes(b"x")
    text = client_for(config_dir, library).get("/").text
    places = [text.index(label) for label in ("Image files", "Archives", "Other files")]
    assert places == sorted(places)
