"""Step 5e: long names of other files in single-part models (SPEC-001 LIB-14 exception, AC-23; SPEC-034 AC-8;
Q-131)."""

import json

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler.groups import read_group_record
from threedbutler.renaming import apply_rename, plan_rename
from threedbutler.settings import Settings, save_settings
from threedbutler.sidecar import read_sidecar
from threedbutler.tidying import plan_tidy, tidy_names

BASE = "http://127.0.0.1:8765"
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
LINK = "gym equipment for lucky_dummy 13 by maker _ Printables.com.webloc"


def plan_for(directory, title):
    plan = plan_rename(directory, read_sidecar(directory), title)
    return {f.old: (f.new, f.part_after) for f in plan.files}


@pytest.fixture
def gym(library):
    """AC-23: a single-part model with a long link file, a README and two long-named PDFs."""
    directory = make_model(library, "Toys/Gym Equipment", id=ID,
                           files=("gym.stl", LINK, "README.txt", "a long name.pdf", "b long name.pdf"))
    return directory


def test_rename_single_part_model(gym):
    """AC-23: only the lone multi-word other file becomes `<title>.<extension>`, without part name."""
    assert plan_for(gym, "Gym Set") == {
        "gym.stl": ("Gym Set.stl", None),
        LINK: ("Gym Set.webloc", None),
        "README.txt": ("Gym Set - README.txt", "README"),  # single word: rule as before
        "a long name.pdf": ("Gym Set - a long name.pdf", "a long name"),  # two PDFs share the extension
        "b long name.pdf": ("Gym Set - b long name.pdf", "b long name"),
    }


def test_rename_carried_out(gym):
    """AC-23: the files on disk and the part names in the sidecar."""
    record = read_sidecar(gym)
    new = apply_rename(plan_rename(gym, record, "Gym Set"), record)
    assert sorted(p.name for p in new.iterdir()) == [
        "3dbutler.json", "Gym Set - README.txt", "Gym Set - a long name.pdf", "Gym Set - b long name.pdf",
        "Gym Set.stl", "Gym Set.webloc"]
    info = read_sidecar(new).file_info
    assert "Gym Set.webloc" not in info
    assert info["Gym Set - README.txt"] == {"part_name": "README"}


def test_tidy_gives_the_same_names(gym):
    """AC-23: tidying with the title unchanged gives the same names with "Gym Equipment"."""
    plan = plan_tidy(gym, read_sidecar(gym))
    assert {f.old: f.new for f in plan.files}[LINK] == "Gym Equipment.webloc"
    assert {f.old: f.new for f in plan.files}["README.txt"] == "Gym Equipment - README.txt"


def test_long_stored_part_name_is_dropped(library):
    """AC-23: a long part name left by an earlier rename gives `<title>.<extension>` and is dropped."""
    old = "Gym Equipment - gym equipment for lucky_dummy 13 by maker _ Printables.com.webloc"
    directory = make_model(library, "Toys/Gym Equipment", files=("gym.stl", old),
                           file_info={old: {"part_name": "gym equipment for lucky_dummy 13 by maker _ Printables.com"}})
    record = read_sidecar(directory)
    apply_rename(plan_tidy(directory, record), record)
    assert (directory / "Gym Equipment.webloc").is_file()
    assert read_sidecar(directory).file_info == {}


def test_single_word_part_name_keeps_the_rule(library):
    """SPEC-001 AC-14 still holds: `info.pdf` in single-part "Clip" becomes "Cable Clip - info.pdf"."""
    directory = make_model(library, "Home/Clip", files=("clip_v2.FCStd", "info.pdf"))
    assert plan_for(directory, "Cable Clip")["info.pdf"] == ("Cable Clip - info.pdf", "info")


def test_name_equal_to_title_stays_title(library):
    directory = make_model(library, "Home/Clip", files=("clip.stl", "Clip.pdf"))
    assert plan_for(directory, "Cable Clip")["Clip.pdf"] == ("Cable Clip.pdf", None)


@pytest.mark.parametrize("stem", ["notes-v2", "notes_v2", "notes.v2", "two words"])
def test_every_separator_makes_several_words(library, stem):
    directory = make_model(library, "Home/Clip", files=("clip.stl", f"{stem}.txt"))
    assert plan_for(directory, "Clip")[f"{stem}.txt"] == ("Clip.txt", None)


def test_extension_case_is_ignored(library):
    """Two link files `.webloc` and `.WEBLOC` share the extension: rule as before."""
    directory = make_model(library, "Home/Clip", files=("clip.stl", "first link.webloc", "second link.WEBLOC"))
    names = plan_for(directory, "Clip")
    assert names["first link.webloc"] == ("Clip - first link.webloc", "first link")
    assert names["second link.WEBLOC"] == ("Clip - second link.WEBLOC", "second link")


def test_multi_part_models_are_unchanged(library):
    """Q-131: multi-part models can use part names, so the exception does not apply."""
    directory = make_model(library, "Home/Shelf", files=("left.stl", "right.stl", LINK))
    assert plan_for(directory, "Shelf")[LINK] == (
        "Shelf - gym equipment for lucky_dummy 13 by maker _ Printables.com.webloc",
        "gym equipment for lucky_dummy 13 by maker _ Printables.com")


def test_group_files_are_unchanged(library):
    """A group's own files are never single-part (SPEC-014 GRP-16)."""
    directory = library / "Toys/Dummy13"
    directory.mkdir(parents=True)
    (directory / "3dbutler-group.json").write_text(json.dumps(
        {"schema_version": 1, "id": "g1", "title": "Dummy13", "created_at": "", "updated_at": ""}))
    (directory / "dummy13.3mf").write_bytes(b"3mf")
    (directory / LINK).write_bytes(b"link")
    plan = plan_rename(directory, read_group_record(directory), "Dummy13")
    assert {f.old: f.new for f in plan.files}[LINK].startswith("Dummy13 - gym equipment")


# --- in the app (SPEC-034 AC-8) ----------------------------------------------------------------------

@pytest.fixture
def client(config_dir, library):
    make_model(library, "Toys/Gym Equipment", id=ID, files=("gym.stl", LINK))
    save_settings(config_dir, Settings(library))
    from threedbutler.web.app import create_app

    return TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url=BASE)


def test_tidy_offered_with_the_short_name(client, library):
    """AC-8: "Tidy file names" on the edit page, "Tidy name" in the webloc row with `Gym Equipment.webloc`."""
    assert f'href="/models/{ID}/tidy"' in client.get(f"/models/{ID}/edit").text
    directory = library / "Toys/Gym Equipment"
    assert tidy_names(directory, read_sidecar(directory))[LINK] == "Gym Equipment.webloc"
    assert "Gym Equipment.webloc" in client.get(f"/models/{ID}").text
    page = client.get(f"/models/{ID}/tidy").text
    marker = 'name="signature" value="'
    start = page.index(marker) + len(marker)
    response = client.post(f"/models/{ID}/tidy", data={"signature": page[start:page.index('"', start)]},
                           follow_redirects=False)
    assert response.status_code == 303
    assert sorted(p.name for p in directory.iterdir()) == ["3dbutler.json", "Gym Equipment.stl",
                                                           "Gym Equipment.webloc"]


def test_tidy_single_file(client, library):
    """AC-8 via the per-file "Tidy name"."""
    response = client.post(f"/models/{ID}/tidy-file", data={"name": LINK, "new_name": "Gym Equipment.webloc"},
                           follow_redirects=False)
    assert response.status_code == 303
    assert (library / "Toys/Gym Equipment/Gym Equipment.webloc").is_file()
    assert (library / "Toys/Gym Equipment/gym.stl").is_file()
