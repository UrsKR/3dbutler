"""Web tests for single-model and library-wide offline metadata extraction."""

import io
import zipfile
from pathlib import Path

from conftest import client_for, make_model

from threedbutler.sidecar import read_sidecar

MODEL_ID = "1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d"


def _write_3mf(path: Path, model_xml: str) -> Path:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("3D/3dmodel.model", model_xml)
    path.write_bytes(buf.getvalue())
    return path


def _makerworld_xml(designer: str = "3D-Druck Nienburg", license_name: str = "Standard Digital File License") -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        "<model>"
        f'<metadata name="Designer">{designer}</metadata>'
        f'<metadata name="License">{license_name}</metadata>'
        '<metadata name="Description">&amp;lt;p&amp;gt;Handy clip.&amp;lt;/p&amp;gt;</metadata>'
        '<metadata name="DesignModelId">1101226</metadata>'
        "<resources/>"
        "</model>"
    )


def test_detail_page_shows_extract_metadata_button(config_dir, library):
    make_model(library, "Tools/Cable Clip", id=MODEL_ID, files=("clip.stl",))
    client = client_for(config_dir, library)

    response = client.get(f"/models/{MODEL_ID}")

    assert response.status_code == 200
    assert f"/models/{MODEL_ID}/extract-metadata" in response.text
    assert "Read metadata from files" in response.text


def test_extract_metadata_route_fills_empty_fields_and_redirects(config_dir, library):
    model_dir = make_model(library, "Tools/Cable Clip", id=MODEL_ID, files=("clip.stl",))
    _write_3mf(model_dir / "clip.3mf", _makerworld_xml())
    client = client_for(config_dir, library)

    response = client.post(f"/models/{MODEL_ID}/extract-metadata", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"].startswith(f"/models/{MODEL_ID}?metadata=")

    followed = client.get(response.headers["location"])
    assert followed.status_code == 200
    assert "Added creator, license, description and 1 source link from files." in followed.text

    record = read_sidecar(model_dir)
    assert record.creator_name == "3D-Druck Nienburg"
    assert record.license == "Standard Digital File License"
    assert record.description == "Handy clip."
    assert record.source_urls == ["https://makerworld.com/models/1101226"]


def test_extract_metadata_route_reports_when_nothing_new_found(config_dir, library):
    make_model(library, "Tools/Plain Box", id=MODEL_ID, files=("box.stl",))
    client = client_for(config_dir, library)

    response = client.post(f"/models/{MODEL_ID}/extract-metadata", follow_redirects=True)

    assert response.status_code == 200
    assert "No new metadata found in the files." in response.text


def test_extract_metadata_route_preserves_existing_values(config_dir, library):
    model_dir = make_model(
        library,
        "Tools/Cable Clip",
        id=MODEL_ID,
        files=("clip.stl",),
        creator_name="Custom Creator",
        license="MIT",
        description="Already described",
    )
    _write_3mf(model_dir / "clip.3mf", _makerworld_xml())
    client = client_for(config_dir, library)

    response = client.post(f"/models/{MODEL_ID}/extract-metadata", follow_redirects=True)

    assert response.status_code == 200
    assert "Added 1 source link from files." in response.text
    record = read_sidecar(model_dir)
    assert record.creator_name == "Custom Creator"
    assert record.license == "MIT"
    assert record.description == "Already described"
    assert record.source_urls == ["https://makerworld.com/models/1101226"]


def test_settings_links_to_metadata_scan(config_dir, library):
    make_model(library, "Tools/Cable Clip", id=MODEL_ID, files=("clip.stl",))
    client = client_for(config_dir, library)

    response = client.get("/settings")

    assert response.status_code == 200
    assert "/metadata/scan" in response.text
    assert "Scan library" in response.text


def test_metadata_scan_lists_only_models_with_findings_and_skips_corrupt_files(config_dir, library):
    id1 = "11111111-1111-4111-8111-111111111111"
    id2 = "22222222-2222-4222-8222-222222222222"
    id3 = "33333333-3333-4333-8333-333333333333"

    dir1 = make_model(library, "Tools/Cable Clip", id=id1, files=("clip.stl",))
    _write_3mf(dir1 / "clip.3mf", _makerworld_xml())

    dir2 = make_model(library, "Tools/Helmet Stand - 6658298", id=id2, files=("stand.stl",))
    (dir2 / "stand.scad").write_text("// https://www.printables.com/model/909807\n", encoding="utf-8")

    dir3 = make_model(library, "Tools/Plain Box", id=id3, files=("box.stl",))
    (dir3 / "corrupt.3mf").write_bytes(b"broken zip bytes")

    client = client_for(config_dir, library)

    response = client.get("/metadata/scan")

    assert response.status_code == 200
    assert "Cable Clip" in response.text
    assert "3D-Druck Nienburg" in response.text
    assert "Helmet Stand - 6658298" in response.text
    assert "https://www.printables.com/model/909807" in response.text
    assert "https://www.thingiverse.com/thing:6658298" in response.text
    assert "Plain Box" not in response.text

    # Scan is strictly read-only: sidecars must remain unchanged.
    assert read_sidecar(dir1).creator_name is None
    assert read_sidecar(dir2).source_urls == []


def test_metadata_apply_updates_only_selected_models(config_dir, library):
    id1 = "11111111-1111-4111-8111-111111111111"
    id2 = "22222222-2222-4222-8222-222222222222"

    dir1 = make_model(library, "Tools/Cable Clip", id=id1, files=("clip.stl",))
    _write_3mf(dir1 / "clip.3mf", _makerworld_xml())

    dir2 = make_model(library, "Tools/Helmet Stand - 6658298", id=id2, files=("stand.stl",))

    client = client_for(config_dir, library)

    response = client.post("/metadata/apply", data={"model_id": [id1]}, follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == "/metadata/scan?updated=1"

    assert read_sidecar(dir1).creator_name == "3D-Druck Nienburg"
    assert read_sidecar(dir1).license == "Standard Digital File License"
    assert read_sidecar(dir2).source_urls == []

    followed = client.get(response.headers["location"])
    assert followed.status_code == 200
    assert "Updated 1 model." in followed.text
    assert "Cable Clip" not in followed.text
    assert "Helmet Stand - 6658298" in followed.text


def test_detail_page_shows_3mf_details_and_links_for_all_3mf_files(config_dir, library):
    model_dir = make_model(library, "Tools/Cable Clip", id=MODEL_ID, files=("plain.stl",))
    buf1 = io.BytesIO()
    with zipfile.ZipFile(buf1, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model><metadata name="Title">Clip V1</metadata>'
            '<metadata name="ProfileTitle">0.16mm layer</metadata>'
            '<metadata name="Application">BambuStudio-01.10</metadata>'
            '<metadata name="Designer">Alice</metadata></model>',
        )
        archive.writestr("Auxiliaries/Model Pictures/photo.webp", b"RIFFDATAWEBP")
    (model_dir / "a_first.3mf").write_bytes(buf1.getvalue())

    buf2 = io.BytesIO()
    with zipfile.ZipFile(buf2, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model><metadata name="Title">Clip V2</metadata>'
            '<metadata name="Designer">Bob</metadata></model>',
        )
    (model_dir / "b_second.3mf").write_bytes(buf2.getvalue())

    client = client_for(config_dir, library)

    # Even when the STL is selected in the 3D viewer, all 3MF files get anchor links and detail blocks.
    page = client.get(f"/models/{MODEL_ID}?preview=plain.stl")
    assert page.status_code == 200
    assert 'href="#threemf-details-1">3MF details</a>' in page.text
    assert 'href="#threemf-details-2">3MF details</a>' in page.text
    assert 'id="threemf-details-1"' in page.text
    assert 'id="threemf-details-2"' in page.text
    assert "3MF details: a_first.3mf" in page.text
    assert "Clip V1" in page.text
    assert "0.16mm layer" in page.text
    assert "BambuStudio-01.10" in page.text
    assert f"/models/{MODEL_ID}/3mf-image/a_first.3mf?entry=" in page.text
    assert "3MF details: b_second.3mf" in page.text
    assert "Clip V2" in page.text
    assert "Bob" in page.text


def test_3mf_image_route_serves_allowed_image_and_refuses_others(config_dir, library):
    model_dir = make_model(library, "Tools/Cable Clip", id=MODEL_ID, files=("plain.stl",))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("3D/3dmodel.model", "<model/>")
        archive.writestr("Auxiliaries/Model Pictures/photo.webp", b"RIFFDATAWEBP")
        archive.writestr("Metadata/pick_1.png", b"\x89PNG\r\n\x1a\npick")
    (model_dir / "clip.3mf").write_bytes(buf.getvalue())

    client = client_for(config_dir, library)

    ok = client.get(f"/models/{MODEL_ID}/3mf-image/clip.3mf", params={"entry": "Auxiliaries/Model Pictures/photo.webp"})
    assert ok.status_code == 200
    assert ok.headers["content-type"] == "image/webp"
    assert ok.content == b"RIFFDATAWEBP"

    # Disallowed archive entry (XML or internal pick image) must return 404.
    assert client.get(f"/models/{MODEL_ID}/3mf-image/clip.3mf", params={"entry": "3D/3dmodel.model"}).status_code == 404
    assert client.get(f"/models/{MODEL_ID}/3mf-image/clip.3mf", params={"entry": "Metadata/pick_1.png"}).status_code == 404
    assert client.get(f"/models/{MODEL_ID}/3mf-image/missing.3mf", params={"entry": "Auxiliaries/Model Pictures/photo.webp"}).status_code == 404
