"""Step 5a: groups, recognition and records (SPEC-014 GRP-01, GRP-08 to GRP-12, GRP-20, GRP-25, GRP-26;
AC-1 to AC-4, AC-11, AC-12, AC-16 rescan part, AC-17)."""

import json
import plistlib

import pytest
from conftest import STL_BYTES, make_model, snapshot
from fastapi.testclient import TestClient

from threedbutler import groups
from threedbutler.library import Library, ProblemKind, scan_library
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
LABEL = "auto-adopted"
GROUP_FILE = "3dbutler-group.json"


def folder(root, rel, *files):
    """A folder as the user drops it into the library: files, no sidecar."""
    directory = root / rel
    directory.mkdir(parents=True, exist_ok=True)
    for name in files:
        (directory / name).write_bytes(STL_BYTES)
    return directory


def make_group(root, rel, title=None, **fields):
    """A group folder with its record, as 3D Butler writes it (GRP-09)."""
    directory = root / rel
    directory.mkdir(parents=True, exist_ok=True)
    data = {"schema_version": 1, "id": fields.pop("id", f"group-{rel}"),
            "title": title or directory.name, "created_at": "2026-01-01T00:00:00+00:00",
            "updated_at": "2026-01-01T00:00:00+00:00", **fields}
    (directory / GROUP_FILE).write_text(json.dumps(data), encoding="utf-8")
    return directory


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def model_files(root):
    """The files other than records, unchanged by adoption (nothing is renamed, GRP-11)."""
    return {k: v for k, v in snapshot(root).items() if (root / k).is_file() and not k.endswith(".json")}


def kinds(problems):
    return sorted((p.kind.name, p.path.name) for p in problems)


def shelf(library):
    """G-1: Home/Skadis/Shelf with three member folders, no files of its own."""
    for name in ("4dot8mm Hooks Clearance", "5dot0mm Hooks Clearance", "Cloud"):
        folder(library, f"Home/Skadis/Shelf/{name}", "80 x 80 x 30mm.stl")
    return library / "Home" / "Skadis" / "Shelf"


def dummy13(library):
    """G-3: a group folder with a 3MF of its own."""
    group = folder(library, "Toys & Gaming/Miniatures/Dummy13", "dummy13.3mf")
    folder(group, "Core", "runner, frame.stl")
    folder(group, "Feminine Torso", "frame-chest-female.stl")
    folder(group, "Gym Equipment", "gym setup.stl")
    return group


@pytest.fixture
def client(config_dir, library):
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url=BASE)


def rescan(client, next_page="/"):
    return client.post("/rescan", data={"next": next_page})


# --- adoption (GRP-11, GRP-20, GRP-25) ----------------------------------------------------------

def test_group_adopted_with_its_members(library):
    """AC-1 (G-1): group record with the folder name, member sidecars like any candidate, nothing renamed."""
    group = shelf(library)
    files_before = model_files(library)
    lib = Library(library)
    report = lib.refresh(adopt=True)
    record = read_json(group / GROUP_FILE)
    assert record["title"] == "Shelf" and record["id"]
    assert set(record) >= {"schema_version", "id", "title", "created_at", "updated_at"}
    assert "keywords" not in record and "members" not in record  # GRP-09: nothing about the members
    for name in ("4dot8mm Hooks Clearance", "5dot0mm Hooks Clearance", "Cloud"):
        member = read_json(group / name / "3dbutler.json")
        assert member["title"] == name and member["keywords"] == [LABEL]
    assert not (group / "3dbutler.json").exists()
    assert model_files(library) == files_before
    assert len(report.adopted_groups) == 1 and len(report.adopted) == 3
    assert lib.problems == []


def test_group_with_own_files(library):
    """AC-2 (G-3): the 3MF in the group folder does not make it a model."""
    group = dummy13(library)
    lib = Library(library)
    lib.refresh(adopt=True)
    assert (group / GROUP_FILE).exists() and not (group / "3dbutler.json").exists()
    [entry] = lib.groups
    assert entry.record.title == "Dummy13"
    assert [f.name for f in entry.files] == ["dummy13.3mf"]  # the group record is not a file of it
    assert sorted(lib.get(i).record.title for i in entry.members) == ["Core", "Feminine Torso", "Gym Equipment"]
    assert lib.problems == []


def test_no_group_at_second_level(library):
    """AC-3: Home/Shelf could be a subcategory, so it stays nested."""
    folder(library, "Home/Shelf", "a.stl")
    folder(library, "Home/Shelf/Variant", "b.stl")
    before = snapshot(library)
    lib = Library(library)
    lib.refresh(adopt=True)
    assert snapshot(library) == before
    assert lib.groups == []
    assert kinds(lib.problems) == [("NESTED", "Shelf"), ("NESTED", "Variant")]


def test_member_link_files(library):
    """AC-4 (GRP-20, ADD-06): link files of a member go to that member; the group's own stay files."""
    group = dummy13(library)
    (group / "Gym Equipment" / "Printables.webloc").write_bytes(
        plistlib.dumps({"URL": "https://www.printables.com/model/2"}))
    (group / "Group.webloc").write_bytes(plistlib.dumps({"URL": "https://www.printables.com/model/1"}))
    lib = Library(library)
    lib.refresh(adopt=True)
    assert read_json(group / "Gym Equipment" / "3dbutler.json")["source_urls"] == ["https://www.printables.com/model/2"]
    assert read_json(group / "Core" / "3dbutler.json")["source_urls"] == []
    assert "source_urls" not in read_json(group / GROUP_FILE)
    assert "Group.webloc" in [f.name for f in lib.groups[0].files]


def test_folder_with_existing_models_becomes_a_group(library):
    """GRP-11: a folder whose sub-folders already are models (moved in by hand) is adopted as group."""
    make_model(library, "Home/Skadis/Shelf/Cloud")
    folder(library, "Home/Skadis/Shelf/Big", "big.stl")
    lib = Library(library)
    report = lib.refresh(adopt=True)
    assert len(report.adopted_groups) == 1 and len(report.adopted) == 1
    assert sorted(lib.get(i).record.title for i in lib.groups[0].members) == ["Big", "Cloud"]
    assert lib.problems == []


def test_new_member_in_existing_group(library):
    """GRP-10, GRP-11: a new folder in a group is adopted as a member; the group is not adopted again."""
    group = make_group(library, "Home/Skadis/Shelf")
    make_model(library, "Home/Skadis/Shelf/Cloud")
    folder(group, "Big", "big.stl")
    record_before = (group / GROUP_FILE).read_bytes()
    lib = Library(library)
    report = lib.refresh(adopt=True)
    assert report.adopted_groups == [] and len(report.adopted) == 1
    assert (group / GROUP_FILE).read_bytes() == record_before
    assert len(lib.groups[0].members) == 2


def test_reading_writes_nothing(library):
    """LIB-12: opening the library adopts no group."""
    shelf(library)
    before = snapshot(library)
    lib = Library(library)
    assert snapshot(library) == before
    assert lib.groups == [] and lib.models == []


def test_group_adoption_failure(library, monkeypatch):
    """ADD-07: a group that cannot be written is reported; its members are not adopted, others are."""
    group = shelf(library)
    folder(library, "Home/hook", "hook.stl")

    def fail(directory, record):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(groups, "write_group_record", fail)
    lib = Library(library)
    report = lib.refresh(adopt=True)
    assert [m.record.title for m in lib.models] == ["hook"]
    assert [(p.kind, p.path) for p in report.failed] == [(ProblemKind.ADOPTION_FAILED, group)]
    assert not any((group / name / "3dbutler.json").exists() for name in ("Cloud",))


# --- members (GRP-08, GRP-10, GRP-12) ------------------------------------------------------------

def test_members_take_the_groups_category(library):
    """GRP-08: the group level is not a category level."""
    group = make_group(library, "Home/Skadis/Shelf")
    make_model(library, "Home/Skadis/Shelf/Cloud")
    lib = Library(library)
    [member] = lib.models
    assert (member.category, member.subcategory) == ("Home", "Skadis")
    assert member.group == lib.groups[0].record.id
    assert lib.groups[0].directory == group
    assert (lib.groups[0].category, lib.groups[0].subcategory) == ("Home", "Skadis")
    tree = lib.category_tree()
    assert [(c.name, c.count, [(s.name, s.count) for s in c.subcategories]) for c in tree.categories] == \
        [("Home", 1, [("Skadis", 1)])]


def test_membership_follows_the_location(library):
    """AC-11 (GRP-10): moved out by hand, a member is a normal model; moved back, a member again."""
    group = make_group(library, "Home/Skadis/Shelf")
    make_model(library, "Home/Skadis/Shelf/Big")
    cloud = make_model(library, "Home/Skadis/Shelf/Cloud")
    outside = library / "Home" / "Skadis" / "Cloud"
    cloud.rename(outside)
    lib = Library(library)
    lib.refresh(adopt=True)
    moved = next(m for m in lib.models if m.record.title == "Cloud")
    assert moved.group is None and moved.directory == outside
    assert len(lib.groups[0].members) == 1
    outside.rename(group / "Cloud")
    lib.refresh(adopt=True)
    assert len(lib.groups[0].members) == 2
    assert next(m for m in lib.models if m.record.title == "Cloud").group == lib.groups[0].record.id


def test_group_inside_group_or_model_is_a_problem(library):
    """AC-12 (GRP-10, Q-115)."""
    make_group(library, "Home/Skadis/Shelf")
    make_model(library, "Home/Skadis/Shelf/Cloud")
    make_group(library, "Home/Skadis/Shelf/Inner")
    make_model(library, "Home/Desk")
    make_group(library, "Home/Desk/Inner group")
    lib = Library(library)
    assert kinds(lib.problems) == [("NESTED_GROUP", "Inner"), ("NESTED_GROUP", "Inner group")]
    assert [g.record.title for g in lib.groups] == ["Shelf"]
    assert len(lib.groups[0].members) == 1


def test_folder_inside_member_is_nested(library):
    """AC-12 (GRP-12): LIB-13 below a member; the rest of the group is adopted and shown."""
    group = shelf(library)
    folder(group, "Cloud/Variant", "v.stl")
    lib = Library(library)
    lib.refresh(adopt=True)
    assert (group / GROUP_FILE).exists()
    assert not (group / "Cloud" / "3dbutler.json").exists()  # as Home/Shelf with Variant (SPEC-004 AC-3)
    assert not (group / "Cloud" / "Variant" / "3dbutler.json").exists()
    assert kinds(lib.problems) == [("NESTED", "Cloud"), ("NESTED", "Variant")]
    assert len(lib.groups[0].members) == 2


def test_folder_inside_existing_member_is_nested(library):
    """GRP-12: below a member that already is a model, only the inner folder is reported."""
    make_group(library, "Home/Skadis/Shelf")
    make_model(library, "Home/Skadis/Shelf/Cloud")
    folder(library, "Home/Skadis/Shelf/Cloud/Variant", "v.stl")
    lib = Library(library)
    assert kinds(lib.problems) == [("NESTED", "Variant")]
    assert len(lib.groups[0].members) == 1


def test_model_at_third_level_with_sub_folders_stays_nested(library):
    """GRP-11: only a folder without sidecar becomes a group."""
    make_model(library, "Home/Skadis/Shelf")
    folder(library, "Home/Skadis/Shelf/Cloud", "c.stl")
    lib = Library(library)
    lib.refresh(adopt=True)
    assert lib.groups == []
    assert kinds(lib.problems) == [("NESTED", "Cloud")]


def test_group_candidate_inside_model_is_not_adopted(library):
    """GRP-11, LIB-13: a third-level folder inside a model is no group."""
    make_model(library, "Home/Desk")
    folder(library, "Home/Desk/Parts/Left", "l.stl")
    lib = Library(library)
    lib.refresh(adopt=True)
    assert lib.groups == [] and not (library / "Home" / "Desk" / "Parts" / GROUP_FILE).exists()
    assert kinds(lib.problems) == [("NESTED", "Left")]


def test_deeper_than_a_group_still_needs_sorting(library):
    """CAT-08 with GRP-11: a fourth-level folder whose parent has no model folders directly is too deep."""
    folder(library, "A/B/C/D/Model", "m.stl")
    lib = Library(library)
    lib.refresh(adopt=True)
    assert lib.groups == []
    assert kinds(lib.problems) == [("NEEDS_SORTING", "Model")]


def test_invalid_group_record(library):
    group = library / "Home" / "Skadis" / "Shelf"
    group.mkdir(parents=True)
    (group / GROUP_FILE).write_text("{", encoding="utf-8")
    assert kinds(scan_library(library).problems) == [("INVALID_SIDECAR", "Shelf")]


def test_group_id_shared_with_a_model(library):
    make_model(library, "Home/Desk", id="same")
    make_group(library, "Home/Skadis/Shelf", id="same")
    make_model(library, "Home/Skadis/Shelf/Cloud")
    assert ("DUPLICATE_ID", "Shelf") in kinds(scan_library(library).problems)


# --- empty groups (GRP-26) -----------------------------------------------------------------------

def test_empty_group_removed_on_rescan(library):
    """AC-16 (rescan part): the last member moved out by hand; the group folder and empty parents go."""
    group = make_group(library, "Home/Skadis/Shelf")
    cloud = make_model(library, "Home/Skadis/Shelf/Cloud")
    cloud.rename(library / "Home" / "Cloud")
    (group / ".DS_Store").write_bytes(b"x")  # system files do not count (LIB-19)
    lib = Library(library)
    report = lib.refresh(adopt=True)
    assert not (library / "Home" / "Skadis").exists()
    assert report.removed_groups == ["Shelf"]
    assert lib.groups == [] and lib.problems == []


def test_empty_group_not_removed_when_reading(library):
    """LIB-12: only the rescan button removes it."""
    group = make_group(library, "Home/Skadis/Shelf")
    Library(library)
    assert (group / GROUP_FILE).exists()


def test_group_without_members_but_own_files(library):
    """AC-17: kept, and reported."""
    group = make_group(library, "Toys & Gaming/Miniatures/Dummy13")
    (group / "dummy13.3mf").write_bytes(STL_BYTES)
    lib = Library(library)
    report = lib.refresh(adopt=True)
    assert (group / "dummy13.3mf").exists() and (group / GROUP_FILE).exists()
    assert report.removed_groups == []
    assert kinds(lib.problems) == [("GROUP_WITHOUT_MEMBERS", "Dummy13")]
    assert ProblemKind.GROUP_WITHOUT_MEMBERS.value == "Group without members"


# --- rescan report (GRP-25) ----------------------------------------------------------------------

def test_report_counts_groups(client, library):
    """AC-1: "1 group and 3 models were adopted"."""
    shelf(library)
    page = rescan(client)
    assert "1 group and 3 models were adopted" in page.text
    assert page.url.query == b"rescanned=1" or "rescanned=1" in str(page.url)


def test_report_group_only(client, library):
    """NFR-11: a group whose members already had sidecars."""
    make_model(library, "Home/Skadis/Shelf/Cloud")
    assert "1 group was adopted." in rescan(client).text


def test_report_names_removed_groups(client, library):
    """GRP-26: the report names removed groups."""
    make_group(library, "Home/Skadis/Shelf")
    make_model(library, "Home/Desk")
    page = rescan(client).text
    assert "1 empty group was removed: Shelf" in page


def test_adopted_group_is_one_card(client, library):
    """Since step 5c (GRP-04): the adopted group is one card; its members have none of their own."""
    shelf(library)
    rescan(client)
    page = client.get("/").text
    assert ">Shelf<" in page and ">Cloud<" not in page and "1 group" in page
