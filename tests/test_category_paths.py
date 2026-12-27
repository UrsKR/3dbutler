"""Typing the path of a category, and what is refused (specs/areas/categories.md, DEP-06, DEP-13, DEP-15, CAT-13, CAT-15)."""

import io

import pytest
from conftest import STL_BYTES, client_for, make_group, make_model, snapshot

from threedbutler.categories import relocation_status
from threedbutler.category_paths import PathRefused, describe_path, parse_levels
from threedbutler.ignoring import ignore_folder
from threedbutler.importer import UploadedFile, import_model
from threedbutler.moving import move_status

RACK = "9a1e0c6e-0000-4000-8000-000000001811"
HANDLE = "9a1e0c6e-0000-4000-8000-000000001841"
GROUP = "9a1e0c6e-0000-4000-8000-000000001842"
DRAWERS = ("Home", "Kitchen", "Drawers")
G_SHELF = "9a1e0c6e-0000-4000-8000-0000000018e1"
G_KIT = "9a1e0c6e-0000-4000-8000-0000000018e2"
HOOK = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b18e1"
CLOUD = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b18e2"
PEG = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b18e3"
LOOSE = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b18e4"
REFUSED = [("Old", "Ignored folder in path"), ("old / Wall", "Ignored folder in path"),
           (".attic", "Hidden folder in path"), (".attic / Wall", "Hidden folder in path")]


@pytest.fixture
def kitchen(library):
    """AC-CAT-08: "Lid rack" and "Pot stand" in Home / Kitchen."""
    make_model(library, "Home/Kitchen/Lid rack", id=RACK)
    make_model(library, "Home/Kitchen/Pot stand")
    return library


@pytest.fixture
def http(config_dir, kitchen):
    return client_for(config_dir, kitchen)


@pytest.fixture
def deep(library):
    """AC-CAT-17: "Handle" and two more in Home / Kitchen / Drawers; "Lid rack" in Home / Kitchen; a group "Set" in
    Home, a file notes.txt in Home."""
    make_model(library, "Home/Kitchen/Drawers/Handle", id=HANDLE)
    make_model(library, "Home/Kitchen/Drawers/Knob")
    make_model(library, "Home/Kitchen/Drawers/Small/Pull")
    make_model(library, "Home/Kitchen/Lid rack")
    make_model(library, "Kitchen/Drawers/Old handle")
    make_group(library, "Home/Set", GROUP)
    make_model(library, "Home/Set/Part")
    (library / "Home" / "notes.txt").write_text("a file", encoding="utf-8")
    return library


@pytest.fixture
def deep_http(config_dir, deep):
    return client_for(config_dir, deep)


@pytest.fixture
def shelf(library):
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
def shelf_http(config_dir, shelf):
    return client_for(config_dir, shelf)


@pytest.fixture
def web(config_dir, library):
    return client_for(config_dir, library, follow_redirects=False, raise_server_exceptions=False)


def write(path, text="x"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture
def out_of_sight(library):
    """An ignored folder "Old" and a hidden one ".attic"."""
    write(library / "Old" / "x.stl")
    ignore_folder(library / "Old")
    write(library / ".attic" / "n.txt")


# --- the text of a path (DEP-06, CAT-13) --------------------------------------------------------------------

def test_parse_levels():
    """DEP-06: levels separated by "/", spaces around them ignored; empty means the root."""
    assert parse_levels(" Home /Kitchen/ Lids ") == ("Home", "Kitchen", "Lids")
    assert parse_levels("") == () and parse_levels("   ") == ()


@pytest.mark.parametrize("text", ["Home //Kitchen", "/Home", "Home/", "Home / / Kitchen"])
def test_empty_level_is_refused(text):
    """CAT-09, CAT-13: an empty level is refused with a message."""
    with pytest.raises(PathRefused, match="empty level"):
        parse_levels(text)


# --- what the line below the field says (DEP-13) ------------------------------------------------------------

def test_describe_existing_and_new_levels(kitchen):
    """DEP-13: existing levels in their spelling, the rest as new."""
    assert describe_path(kitchen, "home / kitchen / Lids") == ("Existing: Home / Kitchen. New: Lids.", None)
    assert describe_path(kitchen, "Home / Kitchen") == ("Existing: Home / Kitchen.", None)
    assert describe_path(kitchen, "Garden / Tools") == ("New: Garden / Tools.", None)
    assert describe_path(kitchen, "") == ("Uncategorized: directly in the library folder.", None)


def test_describe_refusals(kitchen):
    """DEP-13: a path that would be refused is named with the reason."""
    text, error = describe_path(kitchen, "Home / Kitchen / Lid rack")
    assert text == "" and error == "Home / Kitchen / Lid rack is a model folder, not a category."
    assert "empty level" in describe_path(kitchen, "Home // Kitchen")[1]


def test_describe_endpoint(http):
    """DEP-13: the page asks while the user types."""
    data = http.get("/categories/describe", params={"path": "home / Kitchen / Lids"}).json()
    assert data == {"text": "Existing: Home / Kitchen. New: Lids.", "error": None}
    data = http.get("/categories/describe", params={"path": "Home / Kitchen / Pot stand"}).json()
    assert data["error"] == "Home / Kitchen / Pot stand is a model folder, not a category."


# --- what the line in the category panel says (DEP-15) ------------------------------------------------------

def test_operation_only(deep):
    """AC-CAT-17: only what saving will do."""
    assert relocation_status(deep, DRAWERS, "Home / Kitchen / Drawers") == ("No change", None)
    assert relocation_status(deep, DRAWERS, "Home / Kitchen / Drawer parts") == ("Rename", None)
    assert relocation_status(deep, DRAWERS, "home / kitchen / drawers") == ("Rename", None)  # change of case
    assert relocation_status(deep, DRAWERS, "Home / Drawers") == ("Move", None)
    assert relocation_status(deep, DRAWERS, "Archive / Drawer parts") == ("Move", None)
    assert relocation_status(deep, DRAWERS, "Drawers") == ("Move", None)


@pytest.mark.parametrize("path, reason", [
    ("Home / Kitchen / Lid rack", "Already exists"),  # a model folder; a level is merged with
    ("", "Empty path"),
    ("  ", "Empty path"),
    ("Home // Drawers", "Empty level"),
    ("Home / Kitchen / Lid rack / Drawers", "Model folder in path"),
    ("Home / Set / Drawers", "Group folder in path"),
    ("Home / notes.txt / Drawers", "File in path"),
    ("Home / ...", "Unusable name"),
    ("... / Drawers", "Unusable name"),
])
def test_short_reasons(deep, path, reason):
    """AC-CAT-17, DEP-15: a short reason instead of the long one of the forms."""
    assert relocation_status(deep, DRAWERS, path) == ("", reason)


def test_level_removed_meanwhile(deep):
    """DEP-15: "No longer exists"."""
    assert relocation_status(deep, ("Home", "Garage"), "Home / Car") == ("", "No longer exists")


def test_describe_endpoint_for_a_level(deep_http):
    """DEP-15: the panel asks with the level it renames or moves."""
    get = lambda path: deep_http.get("/categories/describe", params={"path": path, "level": "Home/Kitchen/Drawers"}).json()
    assert get("Home / Drawers") == {"text": "Move", "error": None}
    assert get("Home / Kitchen / Drawers / Inner") == {"text": "Move", "error": None}  # DEP-20: inserts
    assert get("Kitchen / Drawers") == {"text": "Merge", "error": None}  # DEP-22
    assert deep_http.get("/categories/describe", params={"path": "Home / Car", "level": "Home/Garage"}).json() == {
        "text": "", "error": "No longer exists"}


def test_forms_keep_the_long_line(deep_http):
    """DEP-13 (Q-299): without a level, the line is that of the other forms."""
    assert deep_http.get("/categories/describe", params={"path": "Home / Attic"}).json() == {
        "text": "Existing: Home. New: Attic.", "error": None}


def test_status_of_a_model(shelf):
    hook = shelf / "Home" / "Slatwall" / "Hook"
    assert move_status(shelf, hook, "Home / Slatwall") == ("No change", None)
    assert move_status(shelf, hook, "home / slatwall") == ("No change", None)
    assert move_status(shelf, hook, "Workshop / Wall") == ("Move", None)
    assert move_status(shelf, hook, "") == ("Move", None)  # Uncategorized (DEP-06)
    assert move_status(shelf, hook, "Garden") == ("", "Already exists")
    assert move_status(shelf, hook, "Home / Slatwall / Shelf") == ("", "Group folder in path")
    assert move_status(shelf, hook, "Loose / Hooks") == ("", "Model folder in path")
    assert move_status(shelf, hook, "Home // Wall") == ("", "Empty level")
    assert move_status(shelf, hook, "Home / ...") == ("", "Unusable name")
    assert move_status(shelf, shelf / "Home" / "Gone", "Home") == ("", "No longer exists")


def test_status_of_a_member(shelf):
    """DEP-16 (Q-302): the group's path is "No change"; another path leaves the group."""
    cloud = shelf / "Home" / "Slatwall" / "Shelf" / "Cloud"
    group = cloud.parent
    assert move_status(shelf, cloud, "Home / Slatwall", group) == ("No change", None)
    assert move_status(shelf, cloud, "HOME / Slatwall", group) == ("No change", None)
    assert move_status(shelf, cloud, "Workshop", group) == ("Leave group", None)
    assert move_status(shelf, cloud, "", group) == ("Leave group", None)


def test_status_of_a_group(shelf):
    group = shelf / "Home" / "Slatwall" / "Shelf"
    assert move_status(shelf, group, "Home / Slatwall") == ("No change", None)
    assert move_status(shelf, group, "Workshop") == ("Move", None)
    assert move_status(shelf, group, "Home / Slatwall / Shelf / Inner") == ("", "Group folder in path")


def test_describe_endpoint_for_models_and_groups(shelf_http):
    get = lambda **params: shelf_http.get("/categories/describe", params=params).json()
    assert get(path="Workshop", model=HOOK) == {"text": "Move", "error": None}
    assert get(path="Workshop", model=CLOUD) == {"text": "Leave group", "error": None, "warning": True}  # TRL-11
    assert get(path="Home / Slatwall", model=CLOUD) == {"text": "No change", "error": None}
    assert get(path="Home", group=G_SHELF) == {"text": "Move", "error": None}
    assert get(path="Home", model="unknown") == {"text": "", "error": "No longer exists"}
    assert get(path="Home", group="unknown") == {"text": "", "error": "No longer exists"}


# --- adding a model (DEP-06, CAT-13) ------------------------------------------------------------------------

def test_new_model_in_a_deeper_level(http, kitchen):
    """DEP-06: New model with one path field."""
    response = http.post("/models", data={"title": "Lid", "category": "Home / Kitchen / Lids"},
                         files={"files": ("lid.stl", STL_BYTES)}, follow_redirects=False)
    assert response.status_code == 303
    assert (kitchen / "Home" / "Kitchen" / "Lids" / "Lid" / "lid.stl").is_file()
    page = http.get("/models/new").text
    assert 'name="subcategory"' not in page and 'list="category-paths"' in page


def test_import_model_refuses_a_model_folder_as_level(kitchen):
    """DEP-13 (server side): nothing is created inside a model folder."""
    with pytest.raises(ValueError, match="model folder"):
        import_model(kitchen, "Lid", [UploadedFile("lid.stl", io.BytesIO(STL_BYTES))],
                     category="Home / Kitchen / Lid rack")
    assert sorted(p.name for p in (kitchen / "Home" / "Kitchen" / "Lid rack").iterdir()) == ["3dbutler.json",
                                                                                             "model.stl"]


# --- ignored and hidden folders are no target (CAT-15) ------------------------------------------------------

@pytest.mark.parametrize("path, reason", REFUSED)
@pytest.mark.parametrize("kind", ["model", "group"])
def test_no_move_out_of_sight(web, library, out_of_sight, kind, path, reason):
    """AC-CAT-22."""
    if kind == "group":
        make_group(library, "Home/Kit", HOOK)
        make_model(library, "Home/Kit/Part")
    else:
        make_model(library, "Home/Hook", id=HOOK)
    before = snapshot(library)
    assert web.get("/categories/describe", params={"path": path, kind: HOOK}).json()["error"] == reason
    answer = web.post(f"/{kind}s/{HOOK}/category", data={"new_path": path})
    assert answer.status_code == 400 and answer.json()["error"]
    assert snapshot(library) == before


@pytest.mark.parametrize("path, reason", [("Old", "Ignored folder in path"), ("Old / Kitchen", "Ignored folder in path"),
                                          (".attic / Kitchen", "Hidden folder in path")])
def test_no_level_out_of_sight(web, library, out_of_sight, path, reason):
    """AC-CAT-22 for a level."""
    make_model(library, "Home/Kitchen/Hook", id=HOOK)
    before = snapshot(library)
    assert web.get("/categories/describe", params={"path": path, "level": "Home/Kitchen"}).json()["error"] == reason
    assert web.post("/categories/rename", data={"cat": "Home/Kitchen", "new_path": path}).status_code == 400
    assert snapshot(library) == before


@pytest.mark.parametrize("path, words", [("Old / Wall", "ignored"), (".attic", "hidden")])
def test_no_new_model_out_of_sight(web, library, out_of_sight, path, words):
    """AC-CAT-22 for adding: the form says so while typing, and saving is refused."""
    before = snapshot(library)
    assert words in web.get("/categories/describe", params={"path": path}).json()["error"]
    answer = web.post("/models", data={"title": "Clip", "category": path},
                      files=[("files", ("clip.stl", b"solid", "model/stl"))])
    assert answer.status_code == 400 and words in answer.text
    assert snapshot(library) == before
