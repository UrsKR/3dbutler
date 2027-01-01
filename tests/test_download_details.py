"""Creator, source link, license and description from the files of a download (SPEC-019)."""

import html
import io
import json
import re
import zipfile
from pathlib import Path

import pytest
from conftest import STL_BYTES, client_for, make_group, make_model, put, sidecar, snapshot
from downloads import (
    BY_NC_SA,
    CC0,
    PAGE,
    SITE,
    THING,
    license_text,
    makerworld,
    pdf,
    printables,
    readme,
)

from threedbutler import download_details
from threedbutler.bulk_import import BulkJob, preview_bulk
from threedbutler.download_details import Finding, fill, read
from threedbutler.folder_fixes import create_member_folders
from threedbutler.importer import UploadedFile, import_model
from threedbutler.sample import add_sample
from threedbutler.sidecar import ModelRecord
from threedbutler.splitting import propose_split, split_model, stamp

NOTHING = Finding()
TITLE = "Pen Tray (with a Lid)"
PDF_SENTENCE = "A tray for pens, which also holds rulers."
EMPTY = {"description": "", "creator_name": None, "license": None, "source_urls": []}
FROM_PDF = {"description": f"{PDF_SENTENCE}\n(from tray.pdf)", "creator_name": "Maker Max", "license": "CC BY-NC-SA 4.0",
            "source_urls": [PAGE]}


def found(name: str, data: bytes) -> Finding:
    return read(name, io.BytesIO(data))


def fields(folder: Path) -> dict:
    return {key: value for key, value in sidecar(folder).items() if key in EMPTY}


def files(folder: Path, **contents: bytes) -> Path:
    """A folder with a model file and these files; "__" in a name stands for the dot."""
    put(folder, "tray.stl")
    for name, data in contents.items():
        (folder / name.replace("__", ".")).write_bytes(data)
    return folder


def add(library, source: Path, **values) -> Path:
    return import_model(library, "Pen Tray", [UploadedFile.from_model(source, p.name) for p in source.iterdir()], **values)


def import_all(library, downloads, answers=None) -> None:
    rows = [r for r in preview_bulk(library, downloads, answers=answers or {}).rows if r.imports]
    job = BulkJob(library, rows, "auto-adopted")
    job.run()


@pytest.fixture
def http(config_dir, library):
    return client_for(config_dir, library)


# --- Thingiverse ------------------------------------------------------------------------------------------------

def test_a_readme_of_thingiverse():
    """RDM-01, RDM-04."""
    assert found("README.txt", readme()) == Finding("Maker Max", THING, None, "A tray for pens.", "README.txt")


def test_a_readme_without_a_summary():
    """RDM-04."""
    assert found("README.txt", readme(summary="")) == Finding("Maker Max", THING, None, None, "README.txt")


def test_the_creator_follows_the_last_by():
    """AC-RDM-5 (RDM-01)."""
    assert found("README.txt", readme(title="Tray by the window")).creator == "Maker Max"


def test_a_license_file_of_thingiverse():
    """RDM-01, RDM-07."""
    assert found("LICENSE.txt", license_text()) == Finding("Maker Max", license="Creative Commons - Attribution",
                                                           file="LICENSE.txt")
    assert found("LICENSE.txt", license_text(name="Some Terms")).license is None
    assert found("LICENSE.txt", license_text(creator="Max, Moritz")).creator == "Max, Moritz"


@pytest.mark.parametrize(("summary", "sentence"), [
    ("Is it good? Yes.", "Is it good?"),
    ("Version 1.5 fits, e.g. for pens! More", "Version 1.5 fits, e.g. for pens!"),
    ("No end here", "No end here"),
    ("Two\nlines  long. Next.", "Two lines long."),
    ("He said “stop.” Then", "He said “stop.”"),
    ("One end.", "One end."),
])
def test_the_first_sentence(summary, sentence):
    """RDM-04."""
    assert found("README.txt", readme(summary=summary)).sentence == sentence


# --- Printables -------------------------------------------------------------------------------------------------

def test_a_pdf_of_printables_under_any_name():
    """AC-RDM-2 (RDM-01)."""
    assert found("About.PDF", printables()) == Finding("Maker Max", PAGE, "CC BY-NC-SA 4.0", PDF_SENTENCE, "About.PDF",
                                                       TITLE)


def test_the_pdf_of_an_older_design():
    """RDM-01: another address of the creator, other text before the summary, and CC0."""
    page = "https://printables.com/model/5-pen-tray-with-a-lid"
    result = found("a.pdf", printables(author="https://www.printables.com/social/12/about", page=page, license_link=CC0,
                                       first=("5.46 hrs", "12 pcs"), summary=("Tray",)))
    assert result == Finding("Maker Max", page, "CC0 1.0", "Tray", "a.pdf", TITLE)


@pytest.mark.parametrize("creator", [("Maker", "Max"), ("Maker Max",)])
def test_the_creator_over_several_lines(creator):
    """RDM-01."""
    assert found("a.pdf", printables(creator=creator)).creator == "Maker Max"


def test_a_title_that_differs_from_the_address():
    """RDM-01: the address of the creator says which line it is; otherwise, nothing wrong is taken over."""
    assert found("a.pdf", printables(title=("Another", "title"))).creator == "Maker Max"
    result = found("a.pdf", printables(title=("Another", "title"), author="https://www.printables.com/social/12/about"))
    assert (result.creator, result.link) == (None, PAGE)


def test_links_in_the_text_of_the_pdf_do_not_count():
    """RDM-01."""
    links = ("https://www.printables.com/model/9-other", "http://creativecommons.org/licenses/by/3.0/")
    result = found("a.pdf", printables(text_links=links, license_link=None))
    assert (result.link, result.license) == (PAGE, None)
    assert found("a.pdf", printables(text_links=links)).license == "CC BY-NC-SA 4.0"


def test_an_unknown_license_link():
    """RDM-07."""
    assert found("a.pdf", printables(license_link="https://example.org/terms")).license is None
    assert found("a.pdf", printables(license_link="https://creativecommons.org/licenses/by-xx/4.0/")).license is None


# --- MakerWorld -------------------------------------------------------------------------------------------------

def test_a_3mf_file_of_makerworld():
    """AC-RDM-3 (RDM-01, RDM-09)."""
    assert found("tray.3mf", makerworld()) == Finding("Maker Max", SITE, "Standard Digital File License", "A tray for pens.",
                                                      "tray.3mf")


@pytest.mark.parametrize("missing", ["account", "designer"])
def test_another_3mf_file(missing):
    """AC-RDM-3: a slicer writes the entries, too, and the account of a user who is signed in, but no creator."""
    assert found("tray.3mf", makerworld(**{missing: ""})) == NOTHING


def test_the_advertisement_is_not_the_description():
    """RDM-01; also if the text is escaped twice."""
    ad = "<boostme><boosttitle>Boost Me</boosttitle><boostcontent>Please boost!<br></boostcontent></boostme>"
    text = ad + "<p><strong>Pens &amp; more.&nbsp;</strong><br></p><p>Next.</p>"
    assert found("a.3mf", makerworld(description=text)).sentence == "Pens & more."
    twice = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    assert found("a.3mf", makerworld(description=twice)).sentence == "Pens & more."
    assert found("a.3mf", makerworld(description=ad)).sentence is None


def test_only_the_beginning_of_a_large_3mf_file_is_read(monkeypatch):
    """The mesh is not needed (technical notes)."""
    monkeypatch.setattr(download_details, "CHUNK", 1024)
    monkeypatch.setattr(download_details, "MODEL_HEAD", 4096)
    assert found("a.3mf", makerworld(inside="<object/>" * 5000)).creator == "Maker Max"
    assert found("a.3mf", makerworld(description="x" * 9000)).sentence is None


def test_the_title_of_makerworld():
    """RDM-11."""
    assert found("a.3mf", makerworld(Title="Pen  Tray V2")).title == "Pen Tray V2"
    assert found("a.3mf", makerworld(Title="Mine", account="")) == NOTHING


@pytest.mark.parametrize(("written", "license"), [
    ("MakerWorld Exclusive License", "MakerWorld Exclusive License"), ("BY-NC-SA", "CC BY-NC-SA"), ("BY", "CC BY"),
    ("CC BY 4.0", "CC BY 4.0"), ("Some Other Terms", "Some Other Terms"), ("", None)])
def test_the_license_of_makerworld(written, license):
    """AC-RDM-12 (RDM-13)."""
    assert found("a.3mf", makerworld(license=written)).license == license


def test_headings_are_no_sentences():
    """AC-RDM-12 (RDM-14)."""
    text = "<h2><strong>About</strong></h2><p>A tray for pens. More.</p>"
    assert found("a.3mf", makerworld(description=text)).sentence == "A tray for pens."
    assert found("a.3mf", makerworld(description="<h2>Only this</h2>")).sentence == "Only this"


# --- what is no such file (RDM-07) ------------------------------------------------------------------------------

def _zip_without_model() -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        archive.writestr("other.txt", "x")
    return out.getvalue()


@pytest.mark.parametrize(("name", "data"), [
    ("a.pdf", pdf([(["Summary", "Text.", "A > B"], [PAGE])], title="Manual")),
    ("a.pdf", b"%PDF-1.7 damaged"),
    ("a.pdf", printables()[:900]),
    ("a.pdf", b""),
    ("README.txt", b"Print it with 0.2 mm.\nSummary:\nText."),
    ("LICENSE.txt", b"All rights reserved."),
    ("notes.txt", readme()),
    ("README.txt", b"\xff\xfe\x00"),
    ("a.3mf", b"PK damaged"),
    ("a.3mf", _zip_without_model()),
    ("tray.stl", STL_BYTES),
])
def test_other_files_say_nothing(name, data):
    """AC-RDM-7 (RDM-07)."""
    assert found(name, data) == NOTHING


@pytest.mark.parametrize("link", ["javascript:alert(1)", "https://", "ftp://example.org/x"])
def test_other_links_say_nothing(link):
    """AC-RDM-7 (RDM-07)."""
    assert found("README.txt", readme(link=link)).link is None


def test_a_file_that_is_too_large_is_not_read(monkeypatch):
    monkeypatch.setitem(download_details.LARGEST, ".pdf", 100)
    assert found("a.pdf", printables()) == NOTHING


def test_damaged_files_do_not_stop_adding(library, tmp_path):
    """AC-RDM-7."""
    source = files(tmp_path / "Tray", a__pdf=b"%PDF-1.7 damaged", b__3mf=b"PK damaged", README__txt=b"Hello.")
    folder = add(library, source)
    assert fields(folder) == EMPTY
    assert (folder / "a.pdf").read_bytes() == b"%PDF-1.7 damaged"


# --- adding and adopting (RDM-02 to RDM-06, RDM-08) -------------------------------------------------------------

def test_a_download_of_thingiverse_is_added(library, tmp_path):
    """AC-RDM-1 (RDM-01, RDM-02, RDM-04, RDM-08)."""
    source = files(tmp_path / "Tray", README__txt=readme(), LICENSE__txt=license_text())
    folder = add(library, source)
    assert fields(folder) == {"description": "A tray for pens.\n(from README.txt)", "creator_name": "Maker Max",
                              "license": "Creative Commons - Attribution", "source_urls": [THING]}
    assert (folder / "README.txt").read_bytes() == readme()


def test_add_model_fills_the_empty_fields(http, library):
    """AC-RDM-4 (RDM-02, RDM-05)."""
    def send(title, **values):
        http.post("/models", data={"title": title, "category": "Home", **values},
                  files=[("files", ("tray.stl", STL_BYTES)), ("files", ("tray.pdf", printables()))])
        return fields(library / "Home" / title)

    assert send("Empty") == FROM_PDF
    assert send("Typed", description="Mine", source_urls="https://example.org/tray") == FROM_PDF | {
        "description": "Mine", "source_urls": ["https://example.org/tray"]}


def test_add_folder_fills_the_empty_fields(http, library, tmp_path):
    """AC-RDM-4 (RDM-02)."""
    source = files(tmp_path / "Tray", tray__pdf=printables())
    before = snapshot(source)
    http.post("/models/import-folder", data={"path": str(source), "previewed": str(source), "title": "Tray", "category": "Home"})
    assert fields(library / "Home/Tray") == FROM_PDF
    assert snapshot(source) == before


def test_the_record_of_a_folder_counts(library, tmp_path):
    """AC-RDM-4 (RDM-03, RDM-05): as with link files."""
    make_model(tmp_path / "Downloads", "Tray", creator_name="Max")
    files(tmp_path / "Downloads/Tray", tray__pdf=printables())
    import_all(library, tmp_path / "Downloads")
    assert fields(next(library.rglob("Tray"))) == EMPTY | {"creator_name": "Max"}


def test_only_empty_fields_are_filled():
    """RDM-05."""
    record = ModelRecord.new("Tray")
    record.creator_name, record.license = "Mine", "CC BY 4.0"
    fill(record, [Finding("Maker Max", PAGE, "CC0 1.0", "A tray.", "a.pdf")])
    assert (record.creator_name, record.license) == ("Mine", "CC BY 4.0")
    assert (record.source_urls, record.description) == ([PAGE], "A tray.\n(from a.pdf)")


def test_a_link_file_counts_more_than_the_link_in_a_file(library, tmp_path):
    """RDM-05."""
    source = files(tmp_path / "Tray", tray__pdf=printables(), page__url=b"[InternetShortcut]\nURL=https://example.org/tray\n")
    assert fields(add(library, source)) == FROM_PDF | {"source_urls": ["https://example.org/tray"]}


def test_a_rescan_fills_the_empty_fields(http, library):
    """AC-RDM-4 (RDM-02, RDM-08)."""
    folder = files(library / "Home/Tray", tray__pdf=printables())
    http.post("/rescan", data={"next": "/"})
    assert fields(folder) == FROM_PDF
    assert (folder / "tray.pdf").read_bytes() == printables()


def test_files_that_contradict_each_other(library, tmp_path):
    """AC-RDM-6 (RDM-06)."""
    source = files(tmp_path / "Tray", a__3mf=makerworld(), b__3mf=makerworld(designer="Jo Example", description="Other."))
    assert fields(add(library, source)) == EMPTY | {"license": "Standard Digital File License", "source_urls": [SITE]}


def test_the_same_sentence_in_two_files_names_the_first(library, tmp_path):
    """RDM-04, RDM-06."""
    source = files(tmp_path / "Tray", b__3mf=makerworld(), a__3mf=makerworld())
    assert fields(add(library, source))["description"] == "A tray for pens.\n(from a.3mf)"


def test_models_of_the_library_are_left_as_they_are(config_dir, library):
    """AC-RDM-8 (RDM-03)."""
    ident = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e19"
    folder = make_model(library, "Home/Tray", id=ident, **EMPTY)
    (folder / "tray.pdf").write_bytes(printables())
    before = fields(folder)
    client = client_for(config_dir, library)
    client.get("/")
    client.post("/rescan", data={"next": "/"})
    assert client.post(f"/models/{ident}/files", files=[("files", ("README.txt", readme()))]).status_code == 200
    assert (folder / "README.txt").is_file()
    assert fields(folder) == before == EMPTY


def test_the_sample_model_stays_as_it_is(library):
    """GDE-08."""
    assert fields(add_sample(library))["source_urls"] == ["https://www.3dbenchy.com/"]


# --- Thingiverse's own folders (RDM-12) -------------------------------------------------------------------------

FROM_THING = {"description": "A tray for pens.\n(from README.txt)", "creator_name": "Maker Max",
              "license": "Creative Commons - Attribution", "source_urls": [THING]}


def thing(folder: Path, models="files", *names) -> Path:
    put(folder, *(f"{models}/{name}" for name in names or ["tray.stl"]), "images/tray.png")
    (folder / "README.txt").write_bytes(readme())
    (folder / "LICENSE.txt").write_bytes(license_text())
    return folder


def only_model(library) -> Path:
    [record] = library.rglob("3dbutler.json")
    return record.parent


@pytest.mark.parametrize("name", ["files", "Files"])
def test_a_download_with_the_folders_of_thingiverse(library, tmp_path, name):
    """AC-RDM-11 (RDM-12)."""
    thing(tmp_path / "Downloads/Pen Tray", name)
    import_all(library, tmp_path / "Downloads/Pen Tray")
    assert fields(only_model(library)) == FROM_THING


def test_the_folder_with_the_model_files_itself(http, library, tmp_path):
    """RDM-12: chosen in "Add folder / archive", with the question about known models (RDM-10)."""
    source = thing(tmp_path / "Pen Tray") / "files"
    http.post("/models/import-folder", data={"path": str(source), "previewed": str(source), "title": "Tray", "category": "Home"})
    assert fields(library / "Home/Tray") == FROM_THING
    assert "same source link" in asks(http, source)


def test_a_rescan_reads_the_texts_beside_the_folder(http, library):
    """AC-RDM-11 (RDM-12)."""
    thing(library / "Pen Tray")
    http.post("/rescan", data={"next": "/"})
    assert fields(only_model(library)) == FROM_THING


def test_several_models_from_a_download_of_thingiverse(library, tmp_path):
    """AC-RDM-11 (RDM-12): imported, and in the library."""
    thing(tmp_path / "Downloads/Pen Tray", "files", "cat.stl", "dog.stl")
    import_all(library, tmp_path / "Downloads/Pen Tray", {"files": "several"})
    folder = thing(library / "Pets", "files", "cow.stl", "pig.stl") / "files"
    split_model(folder, propose_split(folder), stamp(folder), "auto-adopted")
    found = {record.parent.name: fields(record.parent) for record in library.rglob("3dbutler.json")}
    assert found == dict.fromkeys(["cat", "dog", "cow", "pig"], FROM_THING)


def test_texts_beside_another_folder_do_not_count(library, tmp_path):
    """AC-RDM-11 (RDM-12); nor does a PDF beside the folder "files"."""
    thing(tmp_path / "Downloads/Pen Tray", "parts")
    put(tmp_path / "Downloads/Lamp", "files/lamp.stl")
    (tmp_path / "Downloads/Lamp/lamp.pdf").write_bytes(printables())
    import_all(library, tmp_path / "Downloads")
    assert [fields(record.parent) for record in library.rglob("3dbutler.json")] == [EMPTY, EMPTY]


def test_a_record_counts_more_than_the_texts_beside_the_folder(library, tmp_path):
    """RDM-03, RDM-12."""
    thing(tmp_path / "Downloads/Pen Tray")
    make_model(tmp_path / "Downloads/Pen Tray", "files", creator_name="Mine")
    import_all(library, tmp_path / "Downloads")
    assert fields(only_model(library)) == EMPTY | {"creator_name": "Mine"}


# --- the title (RDM-11) ------------------------------------------------------------------------------------------

@pytest.mark.parametrize(("lines", "title"), [
    (("Pen Tray", "(with a Lid)"), TITLE),
    (("Pen Tray (with", "a Lid)"), TITLE),
    (("Snap-", "fit tray -", "small"), "Snap-fit tray - small"),
])
def test_the_title_over_several_lines(lines, title):
    """RDM-11: the address or, if it differs, the creator's account says where it begins."""
    slug = re.sub(r"[^a-z]+", "-", title.lower()).strip("-")
    assert found("a.pdf", printables(title=lines, page=f"https://www.printables.com/model/7-{slug}")).title == title
    assert found("a.pdf", printables(title=lines, page="https://www.printables.com/model/7-renamed")).title == title


def test_no_title_if_it_is_unclear_where_it_begins():
    """RDM-11."""
    assert found("a.pdf", printables(title=("Other",), author="https://www.printables.com/social/12/about")).title is None


def shown_title(page) -> str:
    return html.unescape(re.search(r'<input id="title" name="title" value="([^"]*)"', page.text)[1])


def folder_page(http, path):
    return http.get("/models/import-folder", params={"path": str(path)})


def test_the_title_field_of_add_folder(http, tmp_path):
    """AC-RDM-10 (RDM-11)."""
    folder = files(tmp_path / "77-pen-tray_model_files", tray__pdf=printables())
    assert shown_title(folder_page(http, folder)) == TITLE
    with zipfile.ZipFile(tmp_path / "77-pen-tray.zip", "w") as archive:
        for path in folder.iterdir():
            archive.write(path, path.name)
    assert shown_title(folder_page(http, tmp_path / "77-pen-tray.zip")) == TITLE
    typed = http.get("/models/import-folder", params={"path": str(folder), "previewed": str(folder), "title": "Mine", "category": ""})
    assert shown_title(typed) == "Mine"


def test_the_title_field_of_an_unclear_folder(http, tmp_path):
    """RDM-11 (CLN-18): the folder is asked about."""
    folder = files(tmp_path / "77-pen-tray_model_files", tray__pdf=printables())
    put(folder, "Lid/lid.stl")
    page = folder_page(http, folder)
    assert 'name="answer"' in page.text and shown_title(page) == TITLE


def test_other_titles_count_more_or_as_before(http, tmp_path):
    """AC-RDM-10 (RDM-11): a record, and PDFs that contradict each other."""
    make_model(tmp_path / "Downloads", "Tray", title="Recorded")
    assert shown_title(folder_page(http, files(tmp_path / "Downloads/Tray", tray__pdf=printables()))) == "Recorded"
    other = printables(title=("Lamp",), page="https://www.printables.com/model/8-lamp")
    assert shown_title(folder_page(http, files(tmp_path / "Two", a__pdf=printables(), b__pdf=other))) == "Two"


def test_the_title_field_with_a_file_of_makerworld(http, tmp_path):
    """AC-RDM-12 (RDM-11)."""
    data = makerworld(Title="Pen Tray V2")
    assert shown_title(folder_page(http, files(tmp_path / "x+1", a__3mf=data, b__3mf=data))) == "Pen Tray V2"
    assert http.post("/models/new/found", files=[("files", ("a.3mf", data))]).json() == {"title": "Pen Tray V2", "link": SITE}


def test_the_titles_in_a_list(library, tmp_path):
    """AC-RDM-10 (RDM-11)."""
    files(tmp_path / "Downloads/77-pen-tray_model_files", tray__pdf=printables())
    files(tmp_path / "Downloads/Other")
    assert [r.title for r in preview_bulk(library, tmp_path / "Downloads").rows] == [TITLE, "Other"]
    import_all(library, tmp_path / "Downloads")
    assert sidecar(next(library.rglob(TITLE)))["title"] == TITLE


def test_the_title_for_add_model(http):
    """RDM-11: what the page asks when files are chosen."""
    def ask(*uploads):
        return http.post("/models/new/found", files=[("files", (f"{n}.pdf", data)) for n, data in enumerate(uploads)]).json()

    assert ask(printables()) == {"title": TITLE, "link": PAGE}
    assert ask(b"%PDF damaged") == {"title": "", "link": ""}


@pytest.mark.parametrize(("sent", "links"), [
    ({}, [SITE]), ({"source_proposed": SITE}, []), ({"source_proposed": SITE, "source_urls": SITE}, [SITE]),
    ({"source_proposed": SITE, "source_urls": "https://a.example/1"}, ["https://a.example/1"])])
def test_a_removed_source_link_stays_away(http, library, sent, links):
    """AC-RDM-13 (RDM-15): the other fields are filled all the same."""
    http.post("/models", data={"title": "Tray", **sent}, files=[("files", ("a.3mf", makerworld()))])
    record = sidecar(next(library.rglob("Tray")))
    assert record["source_urls"] == links and record["creator_name"] == "Maker Max"


def test_the_proposed_link_after_a_refusal(http):
    """AC-RDM-13 (RDM-15): the page still knows that the link was removed."""
    page = http.post("/models", data={"title": "", "source_proposed": SITE}, files=[("files", ("a.3mf", makerworld()))])
    assert page.status_code == 400 and f'name="source_proposed" value="{SITE}"' in page.text


# --- several models from one folder -----------------------------------------------------------------------------

def bundle(folder: Path) -> Path:
    put(folder, "cat.stl")
    (folder / "dog.3mf").write_bytes(makerworld(designer="Jo Example"))
    (folder / "LICENSE.txt").write_bytes(license_text(creator="Maker Max"))
    return folder


def check_bundle(home: Path) -> None:
    """A README, a PDF or a license file counts for each model, as a link file does (ADD-06), a 3MF file only for its own."""
    cat, dog = fields(home / "cat"), fields(home / "dog")
    assert (cat["creator_name"], cat["license"], cat["source_urls"]) == ("Maker Max", "Creative Commons - Attribution", [])
    assert (dog["creator_name"], dog["license"], dog["source_urls"]) == (None, None, [SITE])  # they contradict each other
    assert (cat["description"], dog["description"]) == ("", "A tray for pens.\n(from dog.3mf)")


def test_several_models_from_a_folder(library, tmp_path):
    """RDM-02."""
    bundle(tmp_path / "Downloads/Pets")
    import_all(library, tmp_path / "Downloads", {"Pets": "several"})
    check_bundle(next(library.rglob("cat")).parent)


def test_several_models_from_a_folder_of_the_library(library):
    """RDM-02: a folder without a record is adopted as several models."""
    folder = bundle(library / "Pets")
    split_model(folder, propose_split(folder), stamp(folder), "auto-adopted")
    check_bundle(folder)


def test_a_split_model_keeps_its_details(library):
    """RDM-03."""
    folder = make_model(library, "Pets", files=("cat.stl",), creator_name="Mine")
    bundle(folder)
    split_model(folder, propose_split(folder), stamp(folder))
    assert fields(folder / "dog") == EMPTY | {"creator_name": "Mine"}


def test_members_of_a_group(library, tmp_path):
    """RDM-02: imported, and from the group's own files."""
    group = tmp_path / "Downloads/Set"
    make_group(tmp_path / "Downloads", "Set")
    files(group / "Tray", tray__pdf=printables())
    import_all(library, tmp_path / "Downloads")
    assert fields(next(library.rglob(TITLE))) == FROM_PDF
    own = make_group(library, "Own")
    (own / "tray.3mf").write_bytes(makerworld())
    assert fields(create_member_folders(own)[0])["creator_name"] == "Maker Max"


# --- in the library already (RDM-10) ----------------------------------------------------------------------------

def asks(http, folder) -> str:
    return http.post("/models/import-folder/known", data={"path": str(folder), "previewed": str(folder), "title": "New",
                                                          "category": ""}).text


def test_a_link_that_was_found_is_compared(http, library, tmp_path):
    """AC-RDM-9 (RDM-10)."""
    make_model(library, "Home/Known tray", files=("other.stl",), source_urls=[PAGE])
    http.post("/rescan", data={"next": "/"})
    assert "same source link" in asks(http, files(tmp_path / "Tray", x__pdf=printables()))
    page = http.post("/models/new/known", data={"title": "New", "file": [json.dumps(("new.stl", 5))]},
                     files=[("files", ("x.pdf", printables()))]).text
    assert "Known tray" in page and "same source link" in page


def test_the_address_of_a_website_is_not_compared(http, library, tmp_path):
    """AC-RDM-9 (RDM-10)."""
    make_model(library, "Home/Known tray", files=("other.stl",), source_urls=[SITE])
    http.post("/rescan", data={"next": "/"})
    (tmp_path / "Tray").mkdir()
    (tmp_path / "Tray/new.3mf").write_bytes(makerworld())
    assert asks(http, tmp_path / "Tray") == ""
    for address in (SITE, f"{SITE}/", "http://www.makerworld.com"):
        assert http.post("/models/new/known", data={"title": "New", "source_urls": address}).text == ""


def test_the_question_uses_the_links_the_model_will_have(http, library, tmp_path):
    """RDM-05, RDM-10: a link file counts more, so the link of the PDF is not taken over."""
    make_model(library, "Home/Known tray", files=("other.stl",), source_urls=[PAGE])
    http.post("/rescan", data={"next": "/"})
    link = b"[InternetShortcut]\nURL=https://example.org/tray\n"
    assert asks(http, files(tmp_path / "Tray", x__pdf=printables(), page__url=link)) == ""
    assert http.post("/models/new/known", data={"title": "New", "source_urls": "https://example.org/tray"},
                     files=[("files", ("x.pdf", printables()))]).text == ""


def test_the_licenses_of_creative_commons():
    """RDM-01: every kind and version that 3D Butler recognizes."""
    for kind in ("by", "by-sa", "by-nc", "by-nc-sa", "by-nd", "by-nc-nd"):
        link = BY_NC_SA.replace("by-nc-sa", kind)
        assert found("a.pdf", printables(license_link=link)).license == f"CC {kind.upper()} 4.0"
    assert found("a.pdf", printables(license_link="https://creativecommons.org/publicdomain/zero/1.0/")).license == "CC0 1.0"
