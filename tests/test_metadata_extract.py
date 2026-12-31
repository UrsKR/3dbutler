"""Unit tests for offline metadata extraction (metadata_extract.py)."""

import io
import zipfile
from pathlib import Path

from conftest import make_model

from threedbutler.metadata_extract import (
    ExtractedMetadata,
    apply_metadata_update,
    extract_from_3mf,
    extract_from_folder_name,
    extract_from_text_file,
    extract_model_metadata,
    list_3mf_images,
    parse_zone_identifier,
    plan_metadata_update,
    read_3mf_details,
    read_3mf_image,
)
from threedbutler.sidecar import ModelRecord, read_sidecar


def _make_3mf(path: Path, model_xml: str) -> Path:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("3D/3dmodel.model", model_xml)
    path.write_bytes(buf.getvalue())
    return path


def test_extract_from_3mf_makerworld_double_escaped_html_and_hash_id(tmp_path):
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<model unit="millimeter">'
        '<metadata name="Designer">3D-Druck Nienburg</metadata>'
        '<metadata name="License">Standard Digital File License</metadata>'
        '<metadata name="Description">&amp;lt;p&amp;gt;Line 1&amp;lt;/p&amp;gt;'
        '&amp;lt;p&amp;gt;Line 2&amp;lt;/p&amp;gt;</metadata>'
        '<metadata name="DesignModelId">US491dc7329d4a52</metadata>'
        '<metadata name="DesignProfileId">37172066</metadata>'
        '<resources></resources>'
        "</model>"
    )
    path = _make_3mf(tmp_path / "cable.3mf", xml)

    result = extract_from_3mf(path)

    assert result.creator_name == "3D-Druck Nienburg"
    assert result.license == "Standard Digital File License"
    assert result.description == "Line 1\n\nLine 2"
    assert result.source_urls == []


def test_extract_from_3mf_triple_escaped_entities_and_nbsp(tmp_path):
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        "<model>"
        '<metadata name="Description">'
        "&amp;lt;p&amp;gt;Who doesn&amp;amp;#39;t know that you can&amp;amp;#39;t find it.&amp;lt;/p&amp;gt;"
        "&amp;lt;p&amp;gt;&amp;amp;nbsp;&amp;lt;/p&amp;gt;"
        "&amp;lt;p&amp;gt;Simply choose.&amp;lt;/p&amp;gt;"
        "</metadata>"
        "<resources/>"
        "</model>"
    )
    path = _make_3mf(tmp_path / "cable.3mf", xml)

    result = extract_from_3mf(path)

    assert result.description == "Who doesn't know that you can't find it.\n\nSimply choose."
    assert "&#39;" not in result.description
    assert "&nbsp;" not in result.description
    assert "\xa0" not in result.description


def test_extract_from_3mf_numeric_makerworld_id(tmp_path):
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        "<model>"
        '<metadata name="DesignModelId">1101226</metadata>'
        '<metadata name="DesignProfileId">1096527</metadata>'
        "<resources/>"
        "</model>"
    )
    path = _make_3mf(tmp_path / "clip.3mf", xml)

    result = extract_from_3mf(path)

    assert result.source_urls == ["https://makerworld.com/models/1101226#profileId-1096527"]


def test_extract_from_3mf_corrupt_or_empty_returns_empty(tmp_path):
    corrupt = tmp_path / "broken.3mf"
    corrupt.write_bytes(b"not a zip archive at all")
    assert extract_from_3mf(corrupt).is_empty()

    minimal = _make_3mf(
        tmp_path / "empty.3mf",
        '<model><metadata name="Designer"></metadata><metadata name="Copyright">[]</metadata></model>',
    )
    assert extract_from_3mf(minimal).is_empty()


def test_extract_from_text_file_filters_platforms_and_strips_punctuation(tmp_path):
    scad = tmp_path / "helmetstand.scad"
    scad.write_text(
        "/*\n"
        "On Printables: https://www.printables.com/model/909807.\n"
        "On Thingiverse: (https://www.thingiverse.com/thing:6658298)\n"
        "Wikipedia ref: https://en.wikipedia.org/wiki/Cephalic_index\n"
        "*/\n",
        encoding="utf-8",
    )

    result = extract_from_text_file(scad)

    assert result.source_urls == [
        "https://www.printables.com/model/909807",
        "https://www.thingiverse.com/thing:6658298",
    ]


def test_extract_from_text_file_handles_markdown_links(tmp_path):
    readme = tmp_path / "README.md"
    readme.write_text(
        "Customize here: [https://www.thingiverse.com/thing:7377000]"
        "(https://www.thingiverse.com/apps/customizer/run?thing_id=7377000)\n",
        encoding="utf-8",
    )

    result = extract_from_text_file(readme)

    assert result.source_urls == [
        "https://www.thingiverse.com/thing:7377000",
        "https://www.thingiverse.com/apps/customizer/run?thing_id=7377000",
    ]


def test_extract_from_folder_name_thingiverse_direct_and_files_subfolder(tmp_path):
    root = tmp_path / "library"
    direct = root / "Motorbike stand - 6658298"
    direct.mkdir(parents=True)
    assert extract_from_folder_name(direct, root=root).source_urls == [
        "https://www.thingiverse.com/thing:6658298"
    ]

    nested = direct / "files"
    nested.mkdir()
    assert extract_from_folder_name(nested, root=root).source_urls == [
        "https://www.thingiverse.com/thing:6658298"
    ]

    # Root boundary: must NOT inspect the library root name itself.
    root_with_id = tmp_path / "Collection - 6658298"
    files_at_root = root_with_id / "files"
    files_at_root.mkdir(parents=True)
    assert extract_from_folder_name(files_at_root, root=root_with_id).source_urls == []


def test_parse_zone_identifier_accepts_platform_and_rejects_cdn():
    zone = (
        "[ZoneTransfer]\r\n"
        "ZoneId=3\r\n"
        "ReferrerUrl=https://makerworld.com/de/models/1101226-mini-bag-clip\r\n"
        "HostUrl=https://cdn.example.com/file.3mf\r\n"
    )
    assert parse_zone_identifier(zone) == "https://makerworld.com/de/models/1101226-mini-bag-clip"

    other = "[ZoneTransfer]\nZoneId=3\nReferrerUrl=https://example.com/random\n"
    assert parse_zone_identifier(other) is None


def test_plan_metadata_update_fills_only_empty_fields_and_deduplicates_urls():
    record = ModelRecord.new("Clip")
    record.creator_name = "Me"
    record.license = None
    record.description = "Keep"
    record.source_urls = ["https://www.thingiverse.com/thing:6658298/"]

    extracted = ExtractedMetadata(
        creator_name="Other",
        license="CC BY 4.0",
        description="New",
        source_urls=[
            "https://thingiverse.com/thing:6658298",
            "https://www.printables.com/model/909807",
        ],
    )

    diff = plan_metadata_update(record, extracted)

    assert diff.creator_name is None
    assert diff.license == "CC BY 4.0"
    assert diff.description is None
    assert diff.added_urls == ["https://www.printables.com/model/909807"]


def test_apply_metadata_update_is_idempotent(library):
    model_dir = make_model(library, "Tools/Cable Clip", files=("clip.stl",), keywords=["auto-adopted"])
    _make_3mf(
        model_dir / "clip.3mf",
        '<model><metadata name="Designer">Alex</metadata>'
        '<metadata name="License">CC BY 4.0</metadata>'
        '<metadata name="DesignModelId">1101226</metadata></model>',
    )

    extracted = extract_model_metadata(model_dir, root=library)
    first = apply_metadata_update(model_dir, extracted)
    assert not first.is_empty()

    record = read_sidecar(model_dir)
    assert record.title == "Cable Clip"
    assert record.keywords == ["auto-adopted"]
    assert record.creator_name == "Alex"
    assert record.license == "CC BY 4.0"
    assert record.source_urls == ["https://makerworld.com/models/1101226"]

    second = apply_metadata_update(model_dir, extract_model_metadata(model_dir, root=library))
    assert second.is_empty()


def test_read_3mf_details_and_embedded_images(tmp_path):
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        "<model>"
        '<metadata name="Title">Cable Marker</metadata>'
        '<metadata name="ProfileTitle">Cable Marker - 6 Pieces</metadata>'
        '<metadata name="Designer">3D-Druck Nienburg</metadata>'
        '<metadata name="License">Standard Digital File License</metadata>'
        '<metadata name="Application">BambuStudio-01.10.02.73</metadata>'
        '<metadata name="CreationDate">2025-03-04</metadata>'
        '<metadata name="ModificationDate">2025-03-05</metadata>'
        '<metadata name="Description">&amp;lt;p&amp;gt;Keep cables tidy.&amp;lt;/p&amp;gt;</metadata>'
        '<metadata name="DesignModelId">1101226</metadata>'
        "<resources/>"
        "</model>"
    )
    path = tmp_path / "cable.3mf"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("3D/3dmodel.model", xml)
        archive.writestr("Auxiliaries/Model Pictures/photo1.webp", b"RIFF1234WEBP")
        archive.writestr("Auxiliaries/Profile Pictures/plate_1.webp", b"RIFF5678WEBP")
        archive.writestr("Auxiliaries/.thumbnails/thumbnail_small.png", b"\x89PNG\r\n\x1a\nthumb")
        archive.writestr("Metadata/plate_1.png", b"\x89PNG\r\n\x1a\nplate")
        archive.writestr("Metadata/plate_1_small.png", b"\x89PNG\r\n\x1a\nsmall")
        archive.writestr("Metadata/pick_1.png", b"\x89PNG\r\n\x1a\npick")
        archive.writestr("Metadata/top_1.png", b"\x89PNG\r\n\x1a\ntop")
    path.write_bytes(buf.getvalue())

    details = read_3mf_details(path)
    assert details is not None
    assert details.title == "Cable Marker"
    assert details.profile_title == "Cable Marker - 6 Pieces"
    assert details.creator_name == "3D-Druck Nienburg"
    assert details.license == "Standard Digital File License"
    assert details.application == "BambuStudio-01.10.02.73"
    assert details.created == "2025-03-04"
    assert details.modified == "2025-03-05"
    assert details.source_url == "https://makerworld.com/models/1101226"
    assert details.description == "Keep cables tidy."
    assert details.images == [
        "Auxiliaries/Model Pictures/photo1.webp",
        "Auxiliaries/Profile Pictures/plate_1.webp",
        "Metadata/plate_1.png",
    ]
    assert list_3mf_images(path) == details.images

    photo = read_3mf_image(path, "Auxiliaries/Model Pictures/photo1.webp")
    assert photo == (b"RIFF1234WEBP", "image/webp")
    assert read_3mf_image(path, "3D/3dmodel.model") is None
    assert read_3mf_image(path, "Metadata/pick_1.png") is None

