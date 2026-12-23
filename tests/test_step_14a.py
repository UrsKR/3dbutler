"""Step 14a: STEP files (SPEC-021 STE-01 to STE-04, AC-1 to AC-4; Q-271, Q-272)."""

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler.filetypes import (
    FileCategory,
    classify,
    filter_types,
    format_name,
    model_types_text,
    type_key,
)
from threedbutler.library import Library
from threedbutler.preview import can_be_thumbnail, is_previewable
from threedbutler.renaming import plan_rename
from threedbutler.settings import Settings, save_settings
from threedbutler.sidecar import read_sidecar
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e14"
STEP_TEXT = "ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION((''),'2;1');\nENDSEC;\nDATA;\nENDSEC;\nEND-ISO-10303-21;\n"


@pytest.mark.parametrize("name", ["bracket.step", "bracket.STEP", "bracket.stp", "bracket.STP"])
def test_step_is_a_cad_file(name):
    """STE-01, Q-271: both extensions, case ignored, one type."""
    assert classify(name) is FileCategory.CAD
    assert format_name(name) == "STEP CAD exchange"
    assert type_key(name) == "step"


def test_no_preview():
    """STE-03, Q-272."""
    assert not is_previewable("bracket.step") and not can_be_thumbnail("bracket.stp")


def test_one_filter_entry():
    """STE-04, Q-271."""
    keys = [key for key, _ in filter_types()]
    assert keys.count("step") == 1 and "stp" not in keys
    assert ("step", "STEP") in filter_types()
    assert "STEP" in model_types_text() and "STP" not in model_types_text()


def test_folder_with_only_a_step_file_is_adopted(library):
    """AC-1."""
    folder = library / "Workshop" / "Bracket"
    folder.mkdir(parents=True)
    (folder / "bracket.STP").write_text(STEP_TEXT, encoding="utf-8")
    lib = Library(library)
    assert len(lib.refresh(adopt=True).adopted) == 1
    assert read_sidecar(folder).title == "Bracket"
    assert [f.category for f in lib.models[0].files] == [FileCategory.CAD]


def test_filter_by_step(library):
    """AC-4: .step and .stp both match the one entry."""
    make_model(library, "A", files=("a.step",))
    make_model(library, "B", files=("b.stp", "b.stl"))
    make_model(library, "C", files=("c.stl",))
    found = sorted(m.record.title for m in Library(library).search(file_types=["step"]))
    assert found == ["A", "B"]


def test_card_and_details(config_dir, library):
    """AC-3, STE-02: placeholder on the card; the details page lists the file as CAD file with "Open"."""
    make_model(library, "Workshop/Bracket", id=ID, files=("bracket.step",))
    save_settings(config_dir, Settings(library))
    client = TestClient(create_app(config_dir), base_url=BASE)
    overview = client.get("/").text
    card = overview.split(f'data-model-id="{ID}"', 1)[1].split("</article>", 1)[0]
    assert "data-thumb-source" not in card
    details = client.get(f"/models/{ID}").text
    assert "STEP CAD exchange" in details
    assert 'aria-label="Open bracket.step"' in details


def test_rename_warns_about_cad_files(library):
    """STE-01, LIB-14a: renaming treats STEP as a CAD file."""
    directory = make_model(library, "Workshop/Bracket", files=("bracket.step",))
    plan = plan_rename(directory, read_sidecar(directory), "Angle bracket")
    assert plan.cad_affected
