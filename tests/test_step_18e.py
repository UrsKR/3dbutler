"""Step 18e: the category in place on the details pages and the overview's cards, and the grouping page
(SPEC-048 DEP-16 to DEP-19, DEP-21; AC-14 to AC-19, AC-21). The panels in the browser: tests/ui/test_ui_18e.py."""

import html
import json
import re

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler.library import Library
from threedbutler.moving import move_status
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
G_SHELF = "9a1e0c6e-0000-4000-8000-0000000018e1"
G_KIT = "9a1e0c6e-0000-4000-8000-0000000018e2"
HOOK = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b18e1"
CLOUD = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b18e2"
PEG = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b18e3"
LOOSE = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b18e4"
PANEL_TIP = "Keywords of a group come from its members; edit them on the members' pages."


def make_group(root, rel, id_):
    directory = root / rel
    directory.mkdir(parents=True)
    (directory / "3dbutler-group.json").write_text(json.dumps({
        "schema_version": 1, "id": id_, "title": directory.name, "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00"}), encoding="utf-8")
    return directory


@pytest.fixture
def shelf(library):
    """AC-14 to AC-16, AC-21: "Hook" in Home / Slatwall; group "Shelf" there with "Cloud" (wall) and "Peg" (gift);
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
def http(config_dir, shelf):
    save_settings(config_dir, Settings(shelf))
    return TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url=BASE)


def page_text(response):
    return html.unescape(response.text)


# --- the line (DEP-16 with DEP-15) -------------------------------------------------------------------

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
    """Q-302: the group's path is "No change"; another path leaves the group."""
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


def test_describe_endpoint_for_models_and_groups(http):
    get = lambda **params: http.get("/categories/describe", params=params).json()
    assert get(path="Workshop", model=HOOK) == {"text": "Move", "error": None}
    assert get(path="Workshop", model=CLOUD) == {"text": "Leave group", "error": None, "warning": True}  # SPEC-062 TRL-11
    assert get(path="Home / Slatwall", model=CLOUD) == {"text": "No change", "error": None}
    assert get(path="Home", group=G_SHELF) == {"text": "Move", "error": None}
    assert get(path="Home", model="unknown") == {"text": "", "error": "No longer exists"}
    assert get(path="Home", group="unknown") == {"text": "", "error": "No longer exists"}


# --- saving (DEP-16) ---------------------------------------------------------------------------------

def test_move_a_model(http, shelf):
    """AC-14: the answer gives the new path; the index follows without a rescan."""
    response = http.post(f"/models/{HOOK}/category", data={"new_path": "workshop / Wall"})
    assert response.status_code == 200
    assert response.json() == {"path": "Workshop / Wall", "url": f"/models/{HOOK}"}
    assert (shelf / "Workshop" / "Wall" / "Hook").is_dir()
    assert not (shelf / "Home" / "Slatwall" / "Hook").exists()
    assert http.app.state.butler.library().get(HOOK).path == ("Workshop", "Wall")


def test_move_to_uncategorized(http, shelf):
    response = http.post(f"/models/{HOOK}/category", data={"new_path": ""})
    assert response.json() == {"path": "", "url": f"/models/{HOOK}"}
    assert (shelf / "Hook").is_dir()


def test_unchanged_path_moves_nothing(http, shelf):
    response = http.post(f"/models/{CLOUD}/category", data={"new_path": "Home / Slatwall"})
    assert response.json() == {"path": "Home / Slatwall", "url": f"/models/{CLOUD}"}
    assert (shelf / "Home" / "Slatwall" / "Shelf" / "Cloud").is_dir()
    assert http.app.state.butler.library().get(CLOUD).group == G_SHELF


def test_member_leaves_its_group(http, shelf):
    """AC-15: the model leaves the group; the group keeps its other member."""
    response = http.post(f"/models/{CLOUD}/category", data={"new_path": "Workshop"})
    assert response.json() == {"path": "Workshop", "url": f"/models/{CLOUD}"}
    assert (shelf / "Workshop" / "Cloud").is_dir()
    lib = http.app.state.butler.library()
    assert lib.get(CLOUD).group is None
    assert [m.record.title for m in lib.get_group(G_SHELF).member_models] == ["Peg"]
    assert f"/groups/{G_SHELF}" not in page_text(http.get(f"/models/{CLOUD}"))


def test_last_member_leaving_removes_the_group(http, shelf):
    """GRP-26: the page then says the empty group was removed."""
    http.post(f"/models/{CLOUD}/category", data={"new_path": "Workshop"})
    response = http.post(f"/models/{PEG}/category", data={"new_path": "Workshop"})
    assert response.json() == {"path": "Workshop", "url": f"/models/{PEG}?group_removed=Shelf"}
    assert not (shelf / "Home" / "Slatwall" / "Shelf").exists()
    assert http.app.state.butler.library().get_group(G_SHELF) is None


def test_move_a_group_with_its_members(http, shelf):
    """AC-16."""
    response = http.post(f"/groups/{G_SHELF}/category", data={"new_path": "Workshop"})
    assert response.json() == {"path": "Workshop", "url": f"/groups/{G_SHELF}"}
    assert (shelf / "Workshop" / "Shelf" / "Cloud").is_dir() and (shelf / "Workshop" / "Shelf" / "Peg").is_dir()
    lib = http.app.state.butler.library()
    assert lib.get_group(G_SHELF).path == ("Workshop",) and len(lib.get_group(G_SHELF).member_models) == 2
    assert Library(shelf).get(CLOUD).path == ("Workshop",)


def test_refusal_when_saving(http, shelf):
    response = http.post(f"/models/{HOOK}/category", data={"new_path": "Garden"})
    assert response.status_code == 400 and "already exists" in response.json()["error"]
    assert (shelf / "Home" / "Slatwall" / "Hook").is_dir()
    response = http.post(f"/groups/{G_SHELF}/category", data={"new_path": "Workshop / Kit"})
    assert response.status_code == 400 and "group folder" in response.json()["error"]


def test_unknown_model_or_group(http):
    assert http.post("/models/unknown/category", data={"new_path": "Home"}).status_code == 404
    assert http.post("/groups/unknown/category", data={"new_path": "Home"}).status_code == 404


# --- the details pages (DEP-16 to DEP-18, DEP-21) ----------------------------------------------------

def chips(page):  # SPEC-062 TRL-05: in place of the pen icon
    return re.search(r'<div class="category-chips"[^>]*>', page).group(0)


def test_model_page_offers_category_and_grouping(http):
    """DEP-16, DEP-17, AC-17."""
    page = page_text(http.get(f"/models/{HOOK}"))
    button = chips(page)
    assert f'data-edit-category="/models/{HOOK}/category"' in button
    assert f'data-describe="model={HOOK}"' in button and 'data-path="Home / Slatwall"' in button
    assert 'data-title="Hook"' in button
    assert f'href="/models/{HOOK}/group" aria-label="Add to a group"' in page
    assert '/move"' not in page
    member = page_text(http.get(f"/models/{CLOUD}"))
    assert f'href="/models/{CLOUD}/group" aria-label="Change group"' in member
    assert 'data-path="Home / Slatwall"' in chips(member)


def test_group_page_offers_the_category_but_no_move(http):
    """DEP-16, DEP-18."""
    page = page_text(http.get(f"/groups/{G_SHELF}"))
    button = chips(page)
    assert f'data-edit-category="/groups/{G_SHELF}/category"' in button
    assert f'data-describe="group={G_SHELF}"' in button
    assert '/move"' not in page and "/group\"" not in page


def test_group_page_shows_category_and_keywords_as_a_model_page(http):
    """AC-21 (DEP-21): the levels as marked chips and the members' keywords, not editable."""
    page = page_text(http.get(f"/groups/{G_SHELF}"))
    keywords = page.split('class="model-keywords"')[1].split("</div>\n  </div>")[0]
    assert '<li class="chip category" title="category">Home</li>' in keywords
    assert '<li class="chip subcategory" title="subcategory">Slatwall</li>' in keywords
    block = re.search(r'<div class="card-keywords group-keywords"[^>]*>', keywords).group(0)
    assert f'title="{PANEL_TIP}"' in block
    assert re.findall(r'<li class="chip keyword"[^>]*>([^<]*)</li>', keywords) == ["wall", "gift"]
    assert "data-edit-keywords" not in keywords


def test_old_move_addresses_are_gone(http):
    """Q-304."""
    assert http.get(f"/models/{HOOK}/move").status_code == 404
    assert http.post(f"/models/{HOOK}/move", data={"category": "Workshop"}).status_code == 404
    assert http.get(f"/groups/{G_SHELF}/move").status_code == 404
    assert http.post(f"/groups/{G_SHELF}/move", data={"category": "Workshop"}).status_code == 404


# --- the grouping page (DEP-17) ----------------------------------------------------------------------

def test_grouping_page_has_only_the_group_targets(http):
    page = page_text(http.get(f"/models/{HOOK}/group"))
    assert "<h1>Group Hook</h1>" in page and "<title>Group Hook - 3D Butler</title>" in page
    assert 'value="group"' in page and 'value="new-group"' in page
    assert 'value="category"' not in page and "data-path-field" not in page
    assert http.get("/models/unknown/group").status_code == 404


def test_grouping_page_moves_into_a_group(http, shelf):
    response = http.post(f"/models/{HOOK}/group", data={"target": "group", "group": G_SHELF}, follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == f"/models/{HOOK}"
    assert (shelf / "Home" / "Slatwall" / "Shelf" / "Hook").is_dir()


def test_grouping_page_starts_a_group(http, shelf):
    response = http.post(f"/models/{HOOK}/group", data={"target": "new-group", "group_title": "Hooks"},
                         follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"].startswith("/groups/")
    assert (shelf / "Home" / "Slatwall" / "Hooks" / "Hook").is_dir()


def test_grouping_page_refuses_a_category_target(http, shelf):
    response = http.post(f"/models/{HOOK}/group", data={"target": "category", "category": "Workshop"})
    assert response.status_code == 400 and "choose" in page_text(response)
    assert (shelf / "Home" / "Slatwall" / "Hook").is_dir()


# --- the overview's cards (DEP-19) -------------------------------------------------------------------

def category_blocks(page):
    return re.findall(r'<(?:div|td) class="location card-category"[^>]*>[^<]*', page)


@pytest.mark.parametrize("view", ["grid", "list"])
def test_cards_carry_the_category_for_the_panel(http, view):
    page = page_text(http.get(f"/?view={view}"))
    blocks = category_blocks(page)
    hook = next(b for b in blocks if f"/models/{HOOK}/category" in b)
    assert f'data-describe="model={HOOK}"' in hook and 'data-title="Hook"' in hook
    assert hook.endswith(">Home / Slatwall")
    shelf_card = next(b for b in blocks if f"/groups/{G_SHELF}/category" in b)  # Q-307
    assert f'data-describe="group={G_SHELF}"' in shelf_card and shelf_card.endswith(">Home / Slatwall")
    loose = next(b for b in blocks if f"/models/{LOOSE}/category" in b)  # Q-308: "Add category" from the script
    assert loose.endswith(">")
