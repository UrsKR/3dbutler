"""File types: kinds of files, folders that become models, the filter (specs/areas/file-types.md, FIL-02, OTH-05)."""

import zipfile

import pytest
from conftest import client_for, make_group, make_model, put, rename_entry, save_field
from meshes import gcode

from threedbutler.filetypes import (
    FileCategory,
    classify,
    filter_types,
    format_name,
    is_image,
    is_model_file,
    model_types_text,
    type_key,
    type_label,
)
from threedbutler.library import Library
from threedbutler.preview import (
    can_be_thumbnail,
    is_previewable,
)
from threedbutler.sidecar import read_sidecar

STEP_TEXT = "ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION((''),'2;1');\nENDSEC;\nDATA;\nENDSEC;\nEND-ISO-10303-21;\n"
KIT = "7a1d2c3e-13ab-4c0d-9e2f-3a1b0c9d8e22"
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e14"


@pytest.fixture
def lib(library):
    make_model(library, "Home/A", files=("a.stl", "info.pdf"))
    make_model(library, "Home/B", files=("b.3mf",))
    make_model(library, "C", files=("c.FCStd", "Printables.webloc"))
    return Library(library)


def write(directory, name, text):
    directory.mkdir(parents=True, exist_ok=True)
    (directory / name).write_text(text, encoding="utf-8")
    return directory / name


def titles(models):
    return sorted(m.record.title for m in models)


# --- kinds of files (FIL-02) --------------------------------------------------------------------------------

@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("a.FCStd", FileCategory.CAD),
        ("a.fcstd", FileCategory.CAD),
        ("b.3MF", FileCategory.PRINTABLE),
        ("c.stl", FileCategory.PRINTABLE),
        ("C.STL", FileCategory.PRINTABLE),
        ("d.pdf", FileCategory.OTHER),
        ("e.obj", FileCategory.PRINTABLE),  # FIL-02, OTH-05
        ("f.webloc", FileCategory.OTHER),
        ("README", FileCategory.OTHER),
    ],
)
def test_classify(name, expected):
    """FIL-02 AC-TYP-01."""
    assert classify(name) is expected


def test_is_model_file():
    assert is_model_file("x.stl")
    assert is_model_file("x.FCStd")
    assert not is_model_file("x.pdf")


@pytest.mark.parametrize("name", ["a.obj", "B.OBJ", "c.Obj"])
def test_obj_is_printable(name):
    assert classify(name) is FileCategory.PRINTABLE
    assert is_model_file(name)


def test_obj_names():
    assert format_name("a.obj") == "Wavefront OBJ"
    assert type_key("a.OBJ") == "obj"
    assert type_label("obj") == "OBJ"


def test_mtl_stays_other_file():
    assert classify("a.mtl") is FileCategory.OTHER


def test_model_types_text():
    """The texts naming the model file types follow the registry (OVR-08, FIX-01)."""
    assert model_types_text().startswith("FCStd, 3MF, STL, OBJ")  # the later types follow


@pytest.mark.parametrize(("name", "label", "key"), [
    ("box.scad", "OpenSCAD source", "scad"),
    ("Box.SCAD", "OpenSCAD source", "scad"),
    ("box.f3d", "Autodesk Fusion archive", "f3d"),
    ("box.F3D", "Autodesk Fusion archive", "f3d"),
    ("box.f3z", "Autodesk Fusion archive with references", "f3z"),
])
def test_openscad_and_fusion_are_cad_types(name, label, key):
    assert classify(name) is FileCategory.CAD
    assert format_name(name) == label
    assert type_key(name) == key
    assert not is_previewable(name)


@pytest.mark.parametrize("name", ["bracket.step", "bracket.STEP", "bracket.stp", "bracket.STP"])
def test_step_is_a_cad_file(name):
    """FIL-02, OTH-05, Q-271: both extensions, case ignored, one type."""
    assert classify(name) is FileCategory.CAD
    assert format_name(name) == "STEP CAD exchange"
    assert type_key(name) == "step"


@pytest.mark.parametrize(("name", "label"), [
    ("clip.gcode", "G-code"), ("Clip.GCODE", "G-code"), ("clip.bgcode", "Binary G-code"),
])
def test_gcode_is_printable(name, label):
    """FIL-02, OTH-05, Q-273."""
    assert classify(name) is FileCategory.PRINTABLE
    assert format_name(name) == label
    assert type_key(name) == "gcode"
    assert not is_previewable(name) and not can_be_thumbnail(name)


# --- a folder with one model file is a model (OTH-05) -------------------------------------------------------

def test_folder_with_only_a_freecad_file_is_adopted(library):
    """A CAD file is a model file as well (OTH-05)."""
    put(library / "Tools/Clamp", "clamp.FCStd")
    lib = Library(library)
    lib.refresh(adopt=True)
    assert [m.record.title for m in lib.models] == ["Clamp"]


def test_folder_with_only_an_obj_file_is_adopted(library):
    """AC-TYP-03."""
    shelf = put(library / "Home" / "Shelf", "shelf.obj")
    lib = Library(library)
    report = lib.refresh(adopt=True)
    assert len(report.adopted) == 1
    assert read_sidecar(shelf).title == "Shelf"
    assert [m.record.title for m in lib.models] == ["Shelf"]
    assert lib.problems == []


@pytest.mark.parametrize("name", ["box.scad", "box.f3d", "box.f3z"])
def test_folder_with_only_an_openscad_or_fusion_file_is_adopted(library, name):
    box = put(library / "Home" / "Box", name)
    lib = Library(library)
    assert len(lib.refresh(adopt=True).adopted) == 1
    assert read_sidecar(box).title == "Box"
    assert lib.problems == []


def test_folder_with_only_a_step_file_is_adopted(library):
    """AC-TYP-03."""
    folder = library / "Workshop" / "Bracket"
    folder.mkdir(parents=True)
    (folder / "bracket.STP").write_text(STEP_TEXT, encoding="utf-8")
    lib = Library(library)
    assert len(lib.refresh(adopt=True).adopted) == 1
    assert read_sidecar(folder).title == "Bracket"
    assert [f.category for f in lib.models[0].files] == [FileCategory.CAD]


def test_folder_with_only_gcode_is_adopted(library):
    """AC-TYP-03."""
    folder = library / "Desk" / "Clip"
    write(folder, "clip.gcode", gcode())
    lib = Library(library)
    assert len(lib.refresh(adopt=True).adopted) == 1
    assert read_sidecar(folder).title == "Clip"
    assert [f.category for f in lib.models[0].files] == [FileCategory.PRINTABLE]


# --- the filter of the overview (FIL-02) --------------------------------------------------------------------

def test_filter_offers_obj_after_the_others():
    """FIL-02, OVR-08: in the order of the types."""
    assert filter_types()[:4] == [("fcstd", "FCStd"), ("3mf", "3MF"), ("stl", "STL"), ("obj", "OBJ")]


def test_filter_by_obj(library):
    make_model(library, "A", files=("a.obj",))
    make_model(library, "B", files=("b.stl",))
    make_model(library, "C", files=("c.obj", "c.3mf"))
    lib = Library(library)
    assert sorted(m.record.title for m in lib.search(file_types=["obj"])) == ["A", "C"]
    assert ("obj", "OBJ", 2) in lib.file_type_counts()


def test_filter_offers_openscad_and_fusion():
    """FIL-02, OVR-08: added after the earlier types."""
    assert filter_types()[:7] == [("fcstd", "FCStd"), ("3mf", "3MF"), ("stl", "STL"), ("obj", "OBJ"),
                                  ("scad", "SCAD"), ("f3d", "F3D"), ("f3z", "F3Z")]
    # STEP and G-code were added after them
    assert model_types_text() == "FCStd, 3MF, STL, OBJ, SCAD, F3D, F3Z, STEP or G-code"


def test_filter_by_openscad_and_fusion(library):
    make_model(library, "A", files=("a.scad",))
    make_model(library, "B", files=("b.f3d", "b.stl"))
    make_model(library, "C", files=("c.f3z",))
    lib = Library(library)
    assert [m.record.title for m in lib.search(file_types=["scad"])] == ["A"]
    assert [m.record.title for m in lib.search(file_types=["f3d"])] == ["B"]
    assert [m.record.title for m in lib.search(file_types=["f3z"])] == ["C"]


def test_one_filter_entry_for_step():
    """FIL-02, OVR-08, Q-271."""
    keys = [key for key, _ in filter_types()]
    assert keys.count("step") == 1 and "stp" not in keys
    assert ("step", "STEP") in filter_types()
    assert "STEP" in model_types_text() and "STP" not in model_types_text()


def test_filter_by_step(library):
    """AC-TYP-02: .step and .stp both match the one entry."""
    make_model(library, "A", files=("a.step",))
    make_model(library, "B", files=("b.stp", "b.stl"))
    make_model(library, "C", files=("c.stl",))
    found = sorted(m.record.title for m in Library(library).search(file_types=["step"]))
    assert found == ["A", "B"]


def test_one_filter_entry_for_gcode():
    """FIL-02, OVR-08."""
    keys = [key for key, _ in filter_types()]
    assert keys.count("gcode") == 1 and "bgcode" not in keys
    assert ("gcode", "G-code") in filter_types()


def test_filter_by_gcode(library):
    """AC-TYP-02: .gcode and .bgcode match the one entry."""
    make_model(library, "A", files=("a.gcode",))
    make_model(library, "B", files=("b.bgcode", "b.stl"))
    make_model(library, "C", files=("c.stl",))
    assert sorted(m.record.title for m in Library(library).search(file_types=["gcode"])) == ["A", "B"]


def test_image_files_have_a_filter_of_their_own(library):
    """AC-TYP-02."""
    make_model(library, "A", files=("a.stl", "photo.JPG"))
    make_model(library, "B", files=("b.stl", "photo.webp", "info.pdf"))
    make_model(library, "C", files=("c.stl", "drawing.svg"))
    make_model(library, "D", files=("d.stl",))
    index = Library(library)
    found = {key: [m.record.title for m in index.search(file_types=[key])] for key in ("image", "other")}
    assert found == {"image": ["A", "B"], "other": ["B", "C"]}


def test_image_files_in_the_sidebar(client, library):
    """AC-TYP-02: before "Other files", with the number of models."""
    make_model(library, "A", files=("a.stl", "photo.jpg", "photo.png"))
    make_group(library, "Home/Kit", KIT)
    make_model(library, "Home/Kit/Part", files=("part.stl", "view.jpeg"))
    client.post("/rescan", data={"next": "/"})
    page = client.get("/").text
    assert "Image files" in page and "Other files" not in page
    shown = client.get("/", params={"ft": "image"}).text
    assert ">A<" in shown and ">Kit<" in shown


def test_other_files_filter(lib):
    """FIL-02, OVR-08: models with at least one other file; link files are other files."""
    assert titles(lib.search(file_types=["other"])) == ["A", "C"]


def test_an_archive_is_left_as_it_is(client, library):
    """AC-TYP-04: neither changed nor unpacked when the model is edited."""
    folder = make_model(library, "Kit", id=ID, files=("kit.stl",))
    with zipfile.ZipFile(folder / "parts.zip", "w") as archive:
        archive.writestr("inner.stl", "solid x\nendsolid x\n")
    before = (folder / "parts.zip").read_bytes()
    assert save_field(client, f"/models/{ID}", "description", "New").status_code == 200
    client.post(f"/models/{ID}/files", files=[("files", ("more.stl", b"x"))])
    assert sorted(p.name for p in folder.iterdir()) == ["3dbutler.json", "kit.stl", "more.stl", "parts.zip"]
    assert (folder / "parts.zip").read_bytes() == before
    assert rename_entry(client, f"/models/{ID}", "Set").status_code == 303
    assert [p.read_bytes() for p in (library / "Set").rglob("*.zip")] == [before]
    assert not list(library.rglob("inner.stl"))


def test_other_files_combines_with_or(lib):
    """FIL-02, OVR-08 (Q-058): one of the selected types."""
    assert titles(lib.search(file_types=["other", "3mf"])) == ["A", "B", "C"]


def test_other_files_count_is_offered_last(lib):
    counts = lib.file_type_counts()
    assert counts[-1] == ("other", "Other files", 2)
    assert [key for key, _, _ in counts] == ["fcstd", "3mf", "stl", "obj", "scad", "f3d", "f3z", "step",
                                                "gcode", "image", "archive", "other"]


def test_type_keys_for_display_unchanged(lib):
    """The file types shown per model stay the supported types only."""
    assert lib.search(text="A")[0].type_keys == ["stl"]


def test_other_files_filter_in_overview(config_dir, library):
    make_model(library, "Home/A", files=("a.stl", "info.pdf"))
    make_model(library, "Home/B", files=("b.3mf",))
    client = client_for(config_dir, library)
    page = client.get("/")
    assert "ft=other" in page.text and "Other files" in page.text
    filtered = client.get("/", params={"ft": "other"})
    assert 'id="model-count">1 model<' in filtered.text


def test_other_files_filter_hidden_without_other_files(config_dir, library):
    """As for the other types, an entry with 0 models is not offered."""
    make_model(library, "Home/B", files=("b.3mf",))
    assert "ft=other" not in client_for(config_dir, library).get("/").text


# --- on the pages (PRV-03, FIL-10) --------------------------------------------------------------------------

def test_a_step_file_on_the_card_and_the_page(config_dir, library):
    """AC-PRV-08, FIL-10: placeholder on the card; the details page lists the file as CAD file with "Open"."""
    make_model(library, "Workshop/Bracket", id=ID, files=("bracket.step",))
    client = client_for(config_dir, library)
    overview = client.get("/").text
    card = overview.split(f'data-model-id="{ID}"', 1)[1].split("</article>", 1)[0]
    assert "data-thumb-source" not in card
    details = client.get(f"/models/{ID}").text
    assert "STEP CAD exchange" in details
    assert 'aria-label="Open bracket.step"' in details


# --- images (FIL-02) ----------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", ["a.jpg", "a.JPEG", "a.png", "a.webp", "photo.Jpg"])
def test_images(name):
    assert is_image(name)
    assert not is_model_file(name)  # an image alone does not make a model folder


@pytest.mark.parametrize("name", ["a.gif", "a.heic", "a.stl", "a.pdf", "jpg"])
def test_not_images(name):
    assert not is_image(name)
