"""Groups: what they are and how they are shown (specs/areas/groups.md)."""

import html
import json
import plistlib
import re

import pytest
from conftest import (
    GROUP_FILE,
    STL_BYTES,
    client_for,
    make_group,
    make_model,
    put,
    rename_entry,
    save_field,
    snapshot,
)

from threedbutler.groups import read_group_record
from threedbutler.library import Library, ProblemKind, scan_library
from threedbutler.sidecar import read_sidecar

GROUP = "9a1e0c6e-0000-4000-8000-000000001803"
KIT = "9a1e0c6e-0000-4000-8000-000000000a01"
CLIP = "9a1e0c6e-0000-4000-8000-000000000a02"
G_DUMMY = "9a1e0c6e-0000-4000-8000-00000000d013"
G_SHELF = "9a1e0c6e-0000-4000-8000-0000000005e1"
CORE = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
GYM = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e72"
CLOUD = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e73"
G_KIT = "9a1e0c6e-0000-4000-8000-0000000018e2"
HOOK = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b18e1"
PEG = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b18e3"
LOOSE = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b18e4"
PANEL_TIP = "Keywords of a group come from its members; edit them on the members' pages."


def shelf(library):
    """G-1: Home/Slatwall/Shelf with three member folders, no files of its own."""
    for name in ("4mm Hooks Spacer", "5mm Hooks Spacer", "Cloud"):
        put(library / f"Home/Slatwall/Shelf/{name}", "80 x 80 x 30mm.stl")
    return library / "Home" / "Slatwall" / "Shelf"


def droid7(library):
    """G-3: a group folder with a 3MF of its own."""
    group = put(library / "Toys & Gaming/Miniatures/Droid7", "droid7.3mf")
    put(group / "Core", "parts, frame.stl")
    put(group / "Fitted Torso", "frame-chest-a.stl")
    put(group / "Gear Set", "gear setup.stl")
    return group


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def kinds(problems):
    return sorted((p.kind.name, p.path.name) for p in problems)


@pytest.fixture
def both(library, web):
    """The model "Clip" with a group record copied into its folder."""
    directory = make_model(library, "Home/Clip", id=CLIP, title="Clip", files=("clip.stl", "lid.stl"))
    make_group(library, "Home/Clip", KIT, title="Kit")
    return directory


def only_the_model(web, directory):
    """The library shows one card, and the group record is as it was."""
    assert [card.id for card in web.app.state.butler.library().cards] == [CLIP]
    assert json.loads((directory / "3dbutler-group.json").read_text(encoding="utf-8"))["title"] == "Kit"
    assert "description" not in json.loads((directory / "3dbutler-group.json").read_text(encoding="utf-8"))


def stamp_of(web):
    return web.get(f"/models/{CLIP}/fields/title").json()["fingerprint"]


def rescan(client, next_page="/"):
    return client.post("/rescan", data={"next": next_page})


@pytest.fixture
def edit_collection(library):
    """G-3 (Droid7 with an own file) and G-1 (Shelf, members only)."""
    dummy = make_group(library, "Toys & Gaming/Miniatures/Droid7", G_DUMMY, description="Print the 3MF.")
    (dummy / "droid7_v2.3mf").write_bytes(b"3mf")
    make_model(library, "Toys & Gaming/Miniatures/Droid7/Core", id=CORE, files=("frame.stl",))
    make_model(library, "Toys & Gaming/Miniatures/Droid7/Gear Set", id=GYM, files=("gear setup.stl",))
    make_group(library, "Home/Slatwall/Shelf", G_SHELF)
    make_model(library, "Home/Slatwall/Shelf/Cloud", id=CLOUD, files=("Cloud 80 x 80.stl",))
    make_model(library, "Home/Slatwall/Shelf/Hooks", files=("hooks.stl",))
    make_model(library, "Home/Slatwall/Hook", files=("hook.stl",))
    return library


@pytest.fixture
def edit_client(config_dir, edit_collection):
    return client_for(config_dir, edit_collection)


def cards(page):
    return re.findall(r'<span class="title">([^<]*)</span>', page)


@pytest.fixture
def collection(library):
    """G-3 and G-1 as adopted groups, and two ordinary models."""
    dummy = make_group(library, "Toys & Gaming/Miniatures/Droid7", G_DUMMY, description="Print the 3MF.")
    (dummy / "droid7.3mf").write_bytes(b"3mf")
    make_model(library, "Toys & Gaming/Miniatures/Droid7/Core", id=CORE, files=("parts, frame.stl",),
               keywords=["auto-adopted"], updated_at="2026-03-01T00:00:00+00:00")
    make_model(library, "Toys & Gaming/Miniatures/Droid7/Fitted Torso", files=("frame.stl", "guide.pdf"),
               keywords=["auto-adopted"], creator_name="Lucky")
    make_model(library, "Toys & Gaming/Miniatures/Droid7/Gear Set", id=GYM, files=("gear setup.stl",),
               keywords=["auto-adopted"], creator_name="Polish guy", license="CC BY",
               source_urls=["https://www.printables.com/model/2"])
    make_group(library, "Home/Slatwall/Shelf", G_SHELF)
    for name in ("Cloud", "4mm Hooks Spacer", "5mm Hooks Spacer"):
        make_model(library, f"Home/Slatwall/Shelf/{name}", files=(f"{name} 80 x 80.stl",))
    make_model(library, "Home/Slatwall/Hook", files=("hook.stl",))
    make_model(library, "Home/Kitchen/Lid rack", files=("lid.3mf",), updated_at="2026-02-01T00:00:00+00:00")
    return library


@pytest.fixture
def collection_client(config_dir, collection, opener):
    return client_for(config_dir, collection, opener=opener)


@pytest.fixture
def slatwall(library):
    """AC-CAT-12 to AC-CAT-14, AC-GRP-05: "Hook" in Home / Slatwall; group "Shelf" there with "Cloud" (wall) and "Peg" (gift);
    group "Kit" in Workshop; "Loose" in the library folder; a "hook" folder in Garden for a clash."""
    make_model(library, "Home/Slatwall/Hook", id=HOOK)
    make_group(library, "Home/Slatwall/Shelf", G_SHELF)
    make_model(library, "Home/Slatwall/Shelf/Cloud", id=CLOUD, keywords=["wall"])
    make_model(library, "Home/Slatwall/Shelf/Peg", id=PEG, keywords=["gift", "Wall"])
    make_group(library, "Workshop/Kit", G_KIT)
    make_model(library, "Workshop/Kit/Part")
    make_model(library, "Loose", id=LOOSE)
    make_model(library, "Garden/hook")
    return library


@pytest.fixture
def http(config_dir, slatwall):
    return client_for(config_dir, slatwall)


def page_text(response):
    return html.unescape(response.text)


def chips(page):  # TRL-05: in place of the pen icon
    return re.search(r'<div class="category-path"[^>]*>', page).group(0)


# --- the place decides (GRP-01, GRP-10, GRP-20) -------------------------------------------------------------

def test_rescan_adopts_no_group(library):
    """GRP-01 (Q-291): the folders G-1 and G-3 get no group record."""
    group = shelf(library)
    droid = droid7(library)
    lib = Library(library)
    report = lib.refresh(adopt=True)
    assert not (group / GROUP_FILE).exists() and not (droid / GROUP_FILE).exists()
    assert lib.groups == []
    assert len(report.adopted) == 3  # the Shelf folder is a category level; Droid7 and its folders are nested


def test_no_group_at_second_level(library):
    """GRP-01: Home/Shelf could be a level; it does not become a group."""
    put(library / "Home/Shelf", "a.stl")
    put(library / "Home/Shelf/Variant", "b.stl")
    before = snapshot(library)
    lib = Library(library)
    lib.refresh(adopt=True)
    assert snapshot(library) == before
    assert lib.groups == []
    assert lib.problems == [] and [q.path.name for q in lib.questions] == ["Shelf"]  # CLN-01


def test_member_link_files(library):
    """GRP-20, ADD-06: link files of a member go to that member; the group's own stay files."""
    group = droid7(library)
    make_group(library, "Toys & Gaming/Miniatures/Droid7")
    (group / "Gear Set" / "Printables.webloc").write_bytes(
        plistlib.dumps({"URL": "https://www.printables.com/model/2"}))
    (group / "Group.webloc").write_bytes(plistlib.dumps({"URL": "https://www.printables.com/model/1"}))
    lib = Library(library)
    lib.refresh(adopt=True)
    assert read_json(group / "Gear Set" / "3dbutler.json")["source_urls"] == ["https://www.printables.com/model/2"]
    assert read_json(group / "Core" / "3dbutler.json")["source_urls"] == []
    assert "source_urls" not in read_json(group / GROUP_FILE)
    assert "Group.webloc" in [f.name for f in lib.groups[0].files]


def test_new_member_in_existing_group(library):
    """GRP-10: a new folder in a group is adopted as a member; the group is not adopted again."""
    group = make_group(library, "Home/Slatwall/Shelf")
    make_model(library, "Home/Slatwall/Shelf/Cloud")
    put(group / "Big", "big.stl")
    record_before = (group / GROUP_FILE).read_bytes()
    lib = Library(library)
    report = lib.refresh(adopt=True)
    assert len(report.adopted) == 1
    assert (group / GROUP_FILE).read_bytes() == record_before
    assert len(lib.groups[0].members) == 2


def test_reading_writes_nothing(library):
    """LIB-12: opening the library adopts no group."""
    shelf(library)
    before = snapshot(library)
    lib = Library(library)
    assert snapshot(library) == before
    assert lib.groups == [] and lib.models == []


def test_members_take_the_groups_category(library):
    """GRP-01: the group level is not a category level."""
    group = make_group(library, "Home/Slatwall/Shelf")
    make_model(library, "Home/Slatwall/Shelf/Cloud")
    lib = Library(library)
    [member] = lib.models
    assert (member.category, member.subcategory) == ("Home", "Slatwall")
    assert member.group == lib.groups[0].record.id
    assert lib.groups[0].directory == group
    assert (lib.groups[0].category, lib.groups[0].subcategory) == ("Home", "Slatwall")
    tree = lib.category_tree()
    assert [(c.name, c.count, [(s.name, s.count) for s in c.children]) for c in tree.categories] == \
        [("Home", 1, [("Slatwall", 1)])]


def test_membership_follows_the_location(library):
    """AC-GRP-06 (GRP-10): moved out by hand, a member is a normal model; moved back, a member again."""
    group = make_group(library, "Home/Slatwall/Shelf")
    make_model(library, "Home/Slatwall/Shelf/Big")
    cloud = make_model(library, "Home/Slatwall/Shelf/Cloud")
    outside = library / "Home" / "Slatwall" / "Cloud"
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


def test_group_record_at_fourth_level(library):
    """DEP-04, GRP-01: a group record makes a group at any depth; members take its path."""
    make_group(library, "Home/Kitchen/Drawers/Knob set", GROUP)
    make_model(library, "Home/Kitchen/Drawers/Knob set/Round knob")
    lib = Library(library)
    assert not lib.problems
    [group] = lib.groups
    assert group.path == ("Home", "Kitchen", "Drawers")
    assert [m.title for m in group.member_models] == ["Round knob"]
    assert group.member_models[0].path == ("Home", "Kitchen", "Drawers")
    assert [c.title for c in lib.cards] == ["Knob set"]


def test_group_record_directly_in_root(library):
    """DEP-04: a group at the first level has no category path."""
    make_group(library, "Starter set", GROUP)
    make_model(library, "Starter set/Base")
    lib = Library(library)
    assert not lib.problems
    assert lib.groups[0].path == ()


# --- groups and models inside each other (GRP-09, GRP-12) ---------------------------------------------------

def test_group_inside_group_or_model_is_a_problem(library):
    """AC-GRP-07 (GRP-10, Q-115)."""
    make_group(library, "Home/Slatwall/Shelf")
    make_model(library, "Home/Slatwall/Shelf/Cloud")
    make_group(library, "Home/Slatwall/Shelf/Inner")
    make_model(library, "Home/Desk")
    make_group(library, "Home/Desk/Inner group")
    lib = Library(library)
    assert kinds(lib.problems) == [("NESTED_GROUP", "Inner"), ("NESTED_GROUP", "Inner group")]
    assert [g.record.title for g in lib.groups] == ["Shelf"]
    assert len(lib.groups[0].members) == 1


def test_folder_inside_member_is_nested(library):
    """AC-GRP-07 (GRP-12): LIB-13 below a member; the rest of the group is adopted and shown."""
    group = shelf(library)
    make_group(library, "Home/Slatwall/Shelf")
    put(group / "Cloud/Variant", "v.stl")
    lib = Library(library)
    lib.refresh(adopt=True)
    assert (group / GROUP_FILE).exists()
    assert not (group / "Cloud" / "3dbutler.json").exists()  # as Home/Shelf with Variant (AC-SRT-19)
    assert not (group / "Cloud" / "Variant" / "3dbutler.json").exists()
    assert lib.problems == [] and [q.path.name for q in lib.questions] == ["Cloud"]  # CLN-01
    assert len(lib.groups[0].members) == 2


def test_folder_inside_existing_member_belongs_to_it(library):
    """SUB-01, GRP-12: below a member that already is a model."""
    make_group(library, "Home/Slatwall/Shelf")
    make_model(library, "Home/Slatwall/Shelf/Cloud")
    put(library / "Home/Slatwall/Shelf/Cloud/Variant", "v.stl")
    lib = Library(library)
    assert lib.problems == []
    assert "Cloud/Variant/v.stl" in [f.name for f in lib.groups[0].member_files]
    assert len(lib.groups[0].members) == 1


def test_model_at_third_level_with_sub_folders_stays_a_model(library):
    """GRP-01, SUB-01: a folder with the record of a model stays a model."""
    make_model(library, "Home/Slatwall/Shelf")
    put(library / "Home/Slatwall/Shelf/Cloud", "c.stl")
    lib = Library(library)
    lib.refresh(adopt=True)
    assert lib.groups == []
    assert lib.problems == [] and len(lib.models) == 1  # SUB-01


def test_group_candidate_inside_model_is_not_adopted(library):
    """SUB-01, LIB-13: a third-level folder inside a model is no group."""
    make_model(library, "Home/Desk")
    put(library / "Home/Desk/Parts/Left", "l.stl")
    lib = Library(library)
    lib.refresh(adopt=True)
    assert lib.groups == [] and not (library / "Home" / "Desk" / "Parts" / GROUP_FILE).exists()
    assert lib.problems == []  # SUB-01


def test_invalid_group_record(library):
    group = library / "Home" / "Slatwall" / "Shelf"
    group.mkdir(parents=True)
    (group / GROUP_FILE).write_text("{", encoding="utf-8")
    assert kinds(scan_library(library).problems) == [("INVALID_SIDECAR", "Shelf")]


def test_group_id_shared_with_a_model(library):
    make_model(library, "Home/Desk", id="same")
    make_group(library, "Home/Slatwall/Shelf", id="same")
    make_model(library, "Home/Slatwall/Shelf/Cloud")
    assert ("DUPLICATE_ID", "Shelf") in kinds(scan_library(library).problems)


def test_group_inside_a_group_is_still_reported(library):
    """DEP-04, GRP-10 (Q-115): no nesting of groups."""
    make_group(library, "Toys/Set", GROUP)
    make_model(library, "Toys/Set/Member")
    make_group(library, "Toys/Set/Inner", "9a1e0c6e-0000-4000-8000-000000001804")
    make_model(library, "Toys/Set/Inner/Part")
    lib = Library(library)
    assert [p.kind for p in lib.problems if p.path.name == "Inner"] == [ProblemKind.NESTED_GROUP]


def test_own_files_and_model_subfolders_are_reported_nested(library):
    """Q-291: a folder with own model files and model sub-folders is no group; it is asked about
    (CLN-01)."""
    folder = library / "Toys" / "Figures" / "Robot"
    (folder / "Arm").mkdir(parents=True)
    (folder / "robot.3mf").write_bytes(b"3mf")
    (folder / "Arm" / "arm.stl").write_bytes(STL_BYTES)
    lib = Library(library)
    report = lib.refresh(adopt=True)
    assert not report.adopted and not lib.groups
    assert not lib.problems and [q.path.name for q in lib.questions] == ["Robot"]


# --- a folder with the records of a model and a group is a model (GRP-09, Q-496) ----------------------------

def test_a_field_is_saved_in_the_record_of_the_model(web, both):
    answer = web.post(f"/models/{CLIP}/fields/description", data={"value": "Holds", "fingerprint": stamp_of(web)})
    assert answer.json()["saved"]
    assert read_sidecar(both).description == "Holds"
    only_the_model(web, both)


def test_part_names_are_saved_in_the_record_of_the_model(web, both):
    web.post(f"/models/{CLIP}/edit", data={"fingerprint": stamp_of(web), "part_file": ["clip.stl", "lid.stl"],
                                           "part_name": ["Clip", "Lid"]})
    assert read_sidecar(both).file_info["lid.stl"] == {"part_name": "Lid"}
    only_the_model(web, both)


def test_renaming_changes_the_record_of_the_model(web, both):
    page = web.get(f"/models/{CLIP}/rename", params={"title": "Hook", "fingerprint": stamp_of(web)}).text
    signature = re.search(r'name="signature" value="([^"]*)"', page)[1]
    web.post(f"/models/{CLIP}/rename", data={"title": "Hook", "fingerprint": stamp_of(web),
                                             "signature": html.unescape(signature)})
    assert read_sidecar(both.parent / "Hook").title == "Hook"
    only_the_model(web, both.parent / "Hook")


def test_a_model_with_both_records_can_become_a_member(library, web, both):
    answer = web.post(f"/models/{CLIP}/group", data={"target": "new-group", "group_title": "Fasteners"})
    assert answer.status_code == 303
    group, = web.app.state.butler.library().groups
    assert (group.title, group.members) == ("Fasteners", [CLIP])


# --- empty groups (GRP-26) ----------------------------------------------------------------------------------

def test_empty_group_removed_on_rescan(library):
    """AC-GRP-08 (rescan part): the last member moved out by hand; the group folder and empty parents go."""
    group = make_group(library, "Home/Slatwall/Shelf")
    cloud = make_model(library, "Home/Slatwall/Shelf/Cloud")
    cloud.rename(library / "Home" / "Cloud")
    (group / ".DS_Store").write_bytes(b"x")  # system files do not count (LIB-19)
    lib = Library(library)
    report = lib.refresh(adopt=True)
    assert not (library / "Home" / "Slatwall").exists()
    assert report.removed_groups == ["Shelf"]
    assert lib.groups == [] and lib.problems == []


def test_empty_group_not_removed_when_reading(library):
    """LIB-12: only the rescan button removes it."""
    group = make_group(library, "Home/Slatwall/Shelf")
    Library(library)
    assert (group / GROUP_FILE).exists()


def test_group_without_members_but_own_files(library):
    """AC-GRP-09: kept, and reported."""
    group = make_group(library, "Toys & Gaming/Miniatures/Droid7")
    (group / "droid7.3mf").write_bytes(STL_BYTES)
    lib = Library(library)
    report = lib.refresh(adopt=True)
    assert (group / "droid7.3mf").exists() and (group / GROUP_FILE).exists()
    assert report.removed_groups == []
    assert kinds(lib.problems) == [("GROUP_WITHOUT_MEMBERS", "Droid7")]
    assert ProblemKind.GROUP_WITHOUT_MEMBERS.value == "Group without members"


def test_report_names_removed_groups(client, library):
    """GRP-26: the report names removed groups."""
    make_group(library, "Home/Slatwall/Shelf")
    make_model(library, "Home/Desk")
    page = rescan(client).text
    assert "1 empty group was removed: Shelf" in page


def test_deleting_last_member_removes_empty_group(edit_client, edit_collection):
    """AC-GRP-08: Shelf with one member and no own files; deleting that member removes Shelf/."""
    hooks = next(m.id for m in Library(edit_collection).get_group(G_SHELF).member_models if m.title == "Hooks")
    edit_client.post(f"/models/{hooks}/delete", data={"choice": "all"})
    assert (edit_collection / "Home/Slatwall/Shelf").is_dir()
    response = edit_client.post(f"/models/{CLOUD}/delete", data={"choice": "all"}, follow_redirects=False)
    assert response.status_code == 303
    assert not (edit_collection / "Home/Slatwall/Shelf").exists()
    assert (edit_collection / "Home/Slatwall/Hook").is_dir()
    page = html.unescape(edit_client.get(response.headers["location"]).text)
    assert "“Cloud” was deleted with its files." in page
    assert "The empty group “Shelf” was removed." in page
    assert cards(page) == ["Droid7", "Hook"]
    assert edit_client.get(f"/groups/{G_SHELF}").status_code == 404


def test_deleting_all_members_keeps_group_with_own_files(edit_client, edit_collection):
    """AC-GRP-09: Droid7 keeps its 3MF and is reported as "Group without members"."""
    for member in (CORE, GYM):
        edit_client.post(f"/models/{member}/delete", data={"choice": "all"})
    group = edit_collection / "Toys & Gaming/Miniatures/Droid7"
    assert (group / "droid7_v2.3mf").is_file() and (group / GROUP_FILE).is_file()
    page = edit_client.get("/").text
    assert "Group without members" in page and "Droid7" in cards(page)


def test_deleting_last_own_file_of_memberless_group_removes_it(edit_client, edit_collection):
    """GRP-26 (Q-128): nothing left after a deletion in the app."""
    for member in (CORE, GYM):
        edit_client.post(f"/models/{member}/delete", data={"choice": "all"})
    response = edit_client.post(f"/groups/{G_DUMMY}/delete-file", data={"name": "droid7_v2.3mf"},
                           follow_redirects=False)
    assert response.status_code == 303
    assert not (edit_collection / "Toys & Gaming").exists()
    page = html.unescape(edit_client.get(response.headers["location"]).text)
    assert "The empty group “Droid7” was removed." in page


# --- on the overview (GRP-04) -------------------------------------------------------------------------------

def test_group_is_one_card(collection_client):
    """AC-GRP-01: one card per group, marked, with its number of members; no card for a member."""
    page = collection_client.get("/").text
    assert cards(page) == ["Droid7", "Hook", "Lid rack", "Shelf"]
    assert f'href="/groups/{G_DUMMY}"' in page
    card = page[page.index(f'data-model-id="{G_DUMMY}"'):]
    card = card[:card.index("</article>")]
    assert "Group · 3 members" in card
    assert '<li class="chip">auto-adopted</li>' in card  # the keywords of its members


def test_counts_count_cards(collection_client):
    """GRP-04 (Q-130): a group counts once."""
    page = collection_client.get("/").text
    assert '<span id="model-count">2 models and 2 groups</span>' in page
    assert re.search(r'All models <span class="count">4</span>', page)
    assert re.search(r'Home <span class="count">3</span>', page)  # Hook, Lid rack, Shelf
    assert re.search(r'Slatwall <span class="count">2</span>', page)  # Hook, Shelf
    assert re.search(r'STL <span class="count">3</span>', page)  # Droid7, Hook, Shelf
    assert re.search(r'3MF <span class="count">2</span>', page)  # Droid7 (own file), Lid rack
    assert re.search(r'auto-adopted <span class="count">1</span>', page)  # Droid7 (Q-420)
    assert '<span id="model-count">1 group</span>' in collection_client.get("/", params={"q": "Shelf"}).text


def test_search_by_member(collection_client):
    """AC-GRP-02: a member's title or creator finds its group, once."""
    assert cards(collection_client.get("/", params={"q": "Fitted Torso"}).text) == ["Droid7"]
    assert cards(collection_client.get("/", params={"q": "polish"}).text) == ["Droid7"]
    assert cards(collection_client.get("/", params={"q": "torso frame"}).text) == []


def test_filters_on_groups(collection_client):
    """GRP-04: category, file type and keyword filters treat a group like a model."""
    assert cards(collection_client.get("/", params={"cat": "Home/Slatwall"}).text) == ["Hook", "Shelf"]
    assert cards(collection_client.get("/", params={"ft": "3mf"}).text) == ["Droid7", "Lid rack"]
    assert cards(collection_client.get("/", params={"ft": "other"}).text) == ["Droid7"]  # guide.pdf of a member
    assert cards(collection_client.get("/", params={"kw": "auto-adopted"}).text) == ["Droid7"]


def test_sorting_by_latest_change(collection_client):
    """AC-GRP-03, GRP-04: the group's date is the latest change of the group or any member."""
    assert cards(collection_client.get("/", params={"sort": "modified"}).text)[:2] == ["Droid7", "Lid rack"]


def test_groups_in_the_list_view(collection_client):
    page = collection_client.get("/", params={"view": "list"}).text
    assert f'href="/groups/{G_SHELF}"' in page and "Group · 3 members" in page


def test_adopted_members_show_their_group(collection_client, collection):
    """ADD-09 with GRP-04: "Show them" lists the group of adopted members."""
    member = collection / "Home" / "Slatwall" / "Shelf" / "Big"
    member.mkdir()
    (member / "big.stl").write_bytes(b"x")
    collection_client.post("/rescan", data={"next": "/"})
    assert cards(collection_client.get("/", params={"adopted": "last"}).text) == ["Shelf"]


# --- the page of a group (GRP-13) ---------------------------------------------------------------------------

def test_group_page(collection_client):
    """AC-GRP-04: own files first, then one section per member, each linking to the member's page."""
    page = collection_client.get(f"/groups/{G_DUMMY}").text
    assert "<h1>Droid7</h1>" in page and "Print the 3MF." in page
    assert "Toys &amp; Gaming" in page and "Miniatures" in page
    order = [page.index(text) for text in ("droid7.3mf", ">Core<", ">Fitted Torso<", ">Gear Set<")]
    assert order == sorted(order)
    assert f'href="/models/{CORE}"' in page
    assert 'data-src="/groups/' + G_DUMMY + '/files/droid7.3mf"' in page  # the 3D view starts with GRP-14


def test_member_section_shows_no_origin(collection_client):
    """AC-GRP-04: creator, licence and source links are on the member's page, not the group's."""
    page = collection_client.get(f"/groups/{G_DUMMY}").text
    section = page[page.index(">Gear Set<"):]
    assert "Polish guy" not in section and "CC BY" not in section and "printables.com/model/2" not in section
    assert "Polish guy" in collection_client.get(f"/models/{GYM}").text


def test_preview_of_a_member_file(collection_client):
    page = collection_client.get(f"/groups/{G_DUMMY}", params={"preview": "Core/parts, frame.stl"}).text
    assert f'data-src="/groups/{G_DUMMY}/files/Core/parts%2C%20frame.stl"' in page


def test_open_and_show_folder(collection_client, collection, opener):
    """FIL-09, FIL-10 on the group page: open a file of the group or a member; show the group folder."""
    group = collection / "Toys & Gaming" / "Miniatures" / "Droid7"
    collection_client.post(f"/groups/{G_DUMMY}/file-action", data={"action": "open", "name": "Fitted Torso/guide.pdf"})
    collection_client.post(f"/groups/{G_DUMMY}/file-action", data={"action": "reveal", "name": ""})
    assert opener.calls == [("open", group / "Fitted Torso" / "guide.pdf"), ("reveal", group)]
    response = collection_client.post(f"/groups/{G_DUMMY}/file-action", data={"action": "open", "name": "../x.stl"})
    assert response.status_code == 404


def test_group_page_offers_the_category_but_no_move(http):
    """DEP-16, GRP-17."""
    page = page_text(http.get(f"/groups/{G_SHELF}"))
    button = chips(page)
    assert f'data-edit-category="/groups/{G_SHELF}/category"' in button
    assert f'data-describe="group={G_SHELF}"' in button
    assert '/move"' not in page and "/group\"" not in page


def test_group_page_shows_category_and_keywords_as_a_model_page(http):
    """AC-GRP-05 (GRP-13, INE-21): the category and the members' keywords, not editable."""
    page = page_text(http.get(f"/groups/{G_SHELF}"))
    keywords = page.split('class="model-keywords"')[1].split("</div>\n  </div>")[0]
    assert ">Home / Slatwall</div>" in keywords  # TRL-05
    block = re.search(r'<div class="card-keywords group-keywords"[^>]*>', keywords).group(0)
    assert f'title="{PANEL_TIP}"' in block
    assert re.findall(r'<li class="chip keyword"[^>]*>([^<]*)</li>', keywords) == ["wall", "gift"]
    assert "data-edit-keywords" not in keywords


def test_group_page_links_to_edit_and_move(edit_client):
    page = edit_client.get(f"/groups/{G_DUMMY}").text
    assert f'href="/groups/{G_DUMMY}/edit"' in page
    assert f'data-edit-category="/groups/{G_DUMMY}/category"' in page  # DEP-16, GRP-17


def test_description_of_a_group(edit_client, edit_collection):
    assert save_field(edit_client, f"/groups/{G_DUMMY}", "description", "Print the 3MF first.").status_code == 200
    record = read_group_record(edit_collection / "Toys & Gaming/Miniatures/Droid7")
    assert record.description == "Print the 3MF first."
    assert "Print the 3MF first." in edit_client.get(f"/groups/{G_DUMMY}").text


# --- the page of a member (GRP-15) --------------------------------------------------------------------------

def test_member_page_links_its_group(collection_client):
    page = collection_client.get(f"/models/{GYM}").text
    assert "Member of" not in page and f'href="/groups/{G_DUMMY}"' in page  # TRL-02: in the trail
    assert f'/models/{GYM}/category' in page  # MEM-03, DEP-16
    assert "Toys &amp; Gaming" in page


def test_member_title_change_stays_in_the_group(collection_client, collection):
    """AC-GRP-10."""
    assert rename_entry(collection_client, f"/models/{CORE}", "Core parts").status_code == 303
    group = collection / "Toys & Gaming" / "Miniatures" / "Droid7"
    assert (group / "Core parts" / "3dbutler.json").exists() and not (group / "Core").exists()
    assert f'href="/groups/{G_DUMMY}"' in collection_client.get(f"/models/{CORE}").text
    assert cards(collection_client.get("/").text) == ["Droid7", "Hook", "Lid rack", "Shelf"]
