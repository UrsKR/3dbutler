"""Integration tests for automatic offline metadata extraction during model imports."""

import io
import zipfile

from threedbutler.folder_import import import_folder
from threedbutler.importer import UploadedFile, import_model
from threedbutler.sidecar import read_sidecar


def _makerworld_3mf_bytes() -> bytes:
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        "<model>"
        '<metadata name="Designer">3D-Druck Nienburg</metadata>'
        '<metadata name="License">Standard Digital File License</metadata>'
        '<metadata name="Description">&amp;lt;p&amp;gt;Useful clip.&amp;lt;/p&amp;gt;</metadata>'
        '<metadata name="DesignModelId">1101226</metadata>'
        "<resources/>"
        "</model>"
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("3D/3dmodel.model", xml)
    return buf.getvalue()


def test_import_model_extracts_3mf_metadata_into_empty_fields(library):
    model_dir = import_model(
        library,
        "Cable Clip",
        [UploadedFile("clip.3mf", io.BytesIO(_makerworld_3mf_bytes()))],
    )

    record = read_sidecar(model_dir)
    assert record.title == "Cable Clip"
    assert record.creator_name == "3D-Druck Nienburg"
    assert record.license == "Standard Digital File License"
    assert record.description == "Useful clip."
    assert record.source_urls == ["https://makerworld.com/models/1101226"]


def test_import_model_does_not_override_user_description_or_urls(library):
    model_dir = import_model(
        library,
        "Cable Clip",
        [UploadedFile("clip.3mf", io.BytesIO(_makerworld_3mf_bytes()))],
        description="My own note",
        source_urls=["https://example.com/mine"],
    )

    record = read_sidecar(model_dir)
    assert record.description == "My own note"
    assert record.source_urls == [
        "https://example.com/mine",
        "https://makerworld.com/models/1101226",
    ]
    assert record.creator_name == "3D-Druck Nienburg"
    assert record.license == "Standard Digital File License"


def test_import_folder_extracts_scad_urls_and_thingiverse_folder_id(library, tmp_path):
    source = tmp_path / "external" / "Helmet Stand - 6658298"
    source.mkdir(parents=True)
    (source / "helmetstand.stl").write_bytes(b"solid test\nendsolid test\n")
    (source / "helmetstand.scad").write_text(
        "// On Printables: https://www.printables.com/model/909807\n",
        encoding="utf-8",
    )

    model_dir = import_folder(library, source, title="Helmet Stand")

    record = read_sidecar(model_dir)
    assert record.title == "Helmet Stand"
    assert "https://www.printables.com/model/909807" in record.source_urls
    assert "https://www.thingiverse.com/thing:6658298" in record.source_urls
