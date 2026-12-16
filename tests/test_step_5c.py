"""Step 5c: groups in the overview and their pages for viewing (SPEC-014 GRP-04, GRP-13, GRP-14, GRP-15;
AC-5 to AC-10; Q-130 counts)."""

import json
import re

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler.library import Library
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
GROUP_FILE = "3dbutler-group.json"
G_DUMMY = "9a1e0c6e-0000-4000-8000-00000000d013"
G_SHELF = "9a1e0c6e-0000-4000-8000-0000000005e1"
CORE = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
GYM = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e72"


def make_group(root, rel, id, **fields):
    directory = root / rel
    directory.mkdir(parents=True, exist_ok=True)
    data = {"schema_version": 1, "id": id, "title": directory.name, "created_at": "2026-01-01T00:00:00+00:00",
            "updated_at": "2026-01-01T00:00:00+00:00", **fields}
    (directory / GROUP_FILE).write_text(json.dumps(data), encoding="utf-8")
    return directory


class FakeOpener:
    def __init__(self):
        self.calls = []

    def open(self, path):
        self.calls.append(("open", path))

    def reveal(self, path):
        self.calls.append(("reveal", path))


@pytest.fixture
def collection(library):
    """G-3 and G-1 as adopted groups, and two ordinary models."""
    dummy = make_group(library, "Toys & Gaming/Miniatures/Dummy13", G_DUMMY, description="Print the 3MF.")
    (dummy / "dummy13.3mf").write_bytes(b"3mf")
    make_model(library, "Toys & Gaming/Miniatures/Dummy13/Core", id=CORE, files=("runner, frame.stl",),
               keywords=["auto-adopted"], updated_at="2026-03-01T00:00:00+00:00")
    make_model(library, "Toys & Gaming/Miniatures/Dummy13/Feminine Torso", files=("frame.stl", "guide.pdf"),
               keywords=["auto-adopted"], creator_name="Lucky")
    make_model(library, "Toys & Gaming/Miniatures/Dummy13/Gym Equipment", id=GYM, files=("gym setup.stl",),
               keywords=["auto-adopted"], creator_name="Polish guy", license="CC BY",
               source_urls=["https://www.printables.com/model/2"])
    make_group(library, "Home/Skadis/Shelf", G_SHELF)
    for name in ("Cloud", "4dot8mm Hooks Clearance", "5dot0mm Hooks Clearance"):
        make_model(library, f"Home/Skadis/Shelf/{name}", files=(f"{name} 80 x 80.stl",))
    make_model(library, "Home/Skadis/Hook", files=("hook.stl",))
    make_model(library, "Home/Kitchen/Lid holder", files=("lid.3mf",), updated_at="2026-02-01T00:00:00+00:00")
    return library


@pytest.fixture
def opener():
    return FakeOpener()


@pytest.fixture
def client(config_dir, collection, opener):
    save_settings(config_dir, Settings(collection))
    return TestClient(create_app(config_dir, cache_dir=config_dir / "cache", opener=opener), base_url=BASE)


def cards(page):
    return re.findall(r'<span class="title">([^<]*)</span>', page)


# --- the overview (GRP-04, Q-130) ----------------------------------------------------------------

def test_group_is_one_card(client):
    """AC-5: one card per group, marked, with its number of members; no card for a member."""
    page = client.get("/").text
    assert cards(page) == ["Dummy13", "Hook", "Lid holder", "Shelf"]
    assert f'href="/groups/{G_DUMMY}"' in page
    card = page[page.index(f'data-model-id="{G_DUMMY}"'):]
    card = card[:card.index("</article>")]
    assert "Group · 3 members" in card
    assert '<li class="chip">auto-adopted</li>' in card  # the keywords of its members


def test_counts_count_cards(client):
    """Q-130: a group counts once."""
    page = client.get("/").text
    assert '<span id="model-count">2 models and 2 groups</span>' in page
    assert re.search(r'All models <span class="count">4</span>', page)
    assert re.search(r'Home <span class="count">3</span>', page)  # Hook, Lid holder, Shelf
    assert re.search(r'Skadis <span class="count">2</span>', page)  # Hook, Shelf
    assert re.search(r'STL <span class="count">3</span>', page)  # Dummy13, Hook, Shelf
    assert re.search(r'3MF <span class="count">2</span>', page)  # Dummy13 (own file), Lid holder
    assert re.search(r'auto-adopted <span class="count">3</span>', page)  # keywords still count models
    assert '<span id="model-count">1 group</span>' in client.get("/", params={"q": "Shelf"}).text


def test_search_by_member(client):
    """AC-6: a member's title or creator finds its group, once."""
    assert cards(client.get("/", params={"q": "Feminine Torso"}).text) == ["Dummy13"]
    assert cards(client.get("/", params={"q": "polish"}).text) == ["Dummy13"]
    assert cards(client.get("/", params={"q": "torso frame"}).text) == []


def test_filters_on_groups(client):
    """GRP-04: category, file type and keyword filters treat a group like a model."""
    assert cards(client.get("/", params={"cat": "Home", "sub": "Skadis"}).text) == ["Hook", "Shelf"]
    assert cards(client.get("/", params={"ft": "3mf"}).text) == ["Dummy13", "Lid holder"]
    assert cards(client.get("/", params={"ft": "other"}).text) == ["Dummy13"]  # guide.pdf of a member
    assert cards(client.get("/", params={"kw": "auto-adopted"}).text) == ["Dummy13"]


def test_sorting_by_latest_change(client):
    """GRP-04: the group's date is the latest change of the group or any member."""
    assert cards(client.get("/", params={"sort": "modified"}).text)[:2] == ["Dummy13", "Lid holder"]


def test_list_view(client):
    page = client.get("/", params={"view": "list"}).text
    assert f'href="/groups/{G_SHELF}"' in page and "Group · 3 members" in page


def test_adopted_members_show_their_group(client, collection):
    """ADD-09 with GRP-04: "Show them" lists the group of adopted members."""
    member = collection / "Home" / "Skadis" / "Shelf" / "Big"
    member.mkdir()
    (member / "big.stl").write_bytes(b"x")
    client.post("/rescan", data={"next": "/"})
    assert cards(client.get("/", params={"adopted": "last"}).text) == ["Shelf"]


# --- the thumbnail (GRP-14) ----------------------------------------------------------------------

def test_group_thumbnail_source(collection):
    """AC-7."""
    from threedbutler.preview import group_thumbnail_source

    lib = Library(collection)
    dummy, shelf = lib.get_group(G_DUMMY), lib.get_group(G_SHELF)
    assert group_thumbnail_source(dummy).name == "dummy13.3mf"
    assert group_thumbnail_source(shelf).name == "4dot8mm Hooks Clearance/4dot8mm Hooks Clearance 80 x 80.stl"


def test_chosen_thumbnail_in_a_member(collection):
    """GRP-14: the chosen file may be a member's; a file that no longer exists falls back."""
    from threedbutler.preview import group_thumbnail_source

    make_group(collection, "Home/Skadis/Shelf", G_SHELF, preview_file="Cloud/Cloud 80 x 80.stl")
    assert group_thumbnail_source(Library(collection).get_group(G_SHELF)).name == "Cloud/Cloud 80 x 80.stl"
    make_group(collection, "Home/Skadis/Shelf", G_SHELF, preview_file="Gone/x.stl")
    assert group_thumbnail_source(Library(collection).get_group(G_SHELF)).name.startswith("4dot8mm")


def test_card_renders_the_group_thumbnail(client):
    """PRV-04 for groups: the card asks for the member file through the group."""
    page = client.get("/").text
    card = page[page.index(f'data-model-id="{G_SHELF}"'):]
    assert f'data-thumb-source="/groups/{G_SHELF}/files/4dot8mm%20Hooks%20Clearance/' in card[:card.index("</article>")]
    response = client.get(f"/groups/{G_SHELF}/files/4dot8mm Hooks Clearance/4dot8mm Hooks Clearance 80 x 80.stl")
    assert response.status_code == 200
    assert client.post(f"/thumbnails/{G_SHELF}/0123456789abcdef0123456789abcdef", content=b"x").status_code == 409


def test_group_files_only_its_own(client, collection):
    """Only previewable files of the group and its members are served."""
    assert client.get(f"/groups/{G_SHELF}/files/../Hook/hook.stl").status_code == 404
    assert client.get(f"/groups/{G_DUMMY}/files/Feminine Torso/guide.pdf").status_code == 404
    assert client.get(f"/groups/{G_DUMMY}/files/dummy13.3mf").status_code == 200
    assert client.get("/groups/no-such-group").status_code == 404


# --- the group page (GRP-13) ---------------------------------------------------------------------

def test_group_page(client):
    """AC-8: own files first, then one section per member, each linking to the member's page."""
    page = client.get(f"/groups/{G_DUMMY}").text
    assert "<h1>Dummy13</h1>" in page and "Print the 3MF." in page
    assert "Toys &amp; Gaming" in page and "Miniatures" in page
    order = [page.index(text) for text in ("dummy13.3mf", ">Core<", ">Feminine Torso<", ">Gym Equipment<")]
    assert order == sorted(order)
    assert f'href="/models/{CORE}"' in page
    assert 'data-src="/groups/' + G_DUMMY + '/files/dummy13.3mf"' in page  # the 3D view starts with GRP-14


def test_member_section_shows_origin(client):
    """AC-9 (viewing part): creator, licence and source links of a member, as far as set."""
    page = client.get(f"/groups/{G_DUMMY}").text
    section = page[page.index(">Gym Equipment<"):]
    assert "Polish guy" in section and "CC BY" in section and "https://www.printables.com/model/2" in section
    core = page[page.index(">Core<"):page.index(">Feminine Torso<")]
    assert "not set" not in core


def test_preview_of_a_member_file(client):
    page = client.get(f"/groups/{G_DUMMY}", params={"preview": "Core/runner, frame.stl"}).text
    assert f'data-src="/groups/{G_DUMMY}/files/Core/runner%2C%20frame.stl"' in page


def test_open_and_show_folder(client, collection, opener):
    """FIL-09, FIL-10 on the group page: open a file of the group or a member; show the group folder."""
    group = collection / "Toys & Gaming" / "Miniatures" / "Dummy13"
    client.post(f"/groups/{G_DUMMY}/file-action", data={"action": "open", "name": "Feminine Torso/guide.pdf"})
    client.post(f"/groups/{G_DUMMY}/file-action", data={"action": "reveal", "name": ""})
    assert opener.calls == [("open", group / "Feminine Torso" / "guide.pdf"), ("reveal", group)]
    response = client.post(f"/groups/{G_DUMMY}/file-action", data={"action": "open", "name": "../x.stl"})
    assert response.status_code == 404


# --- member pages (GRP-15) -----------------------------------------------------------------------

def test_member_page_links_its_group(client):
    page = client.get(f"/models/{GYM}").text
    assert "Member of" in page and f'href="/groups/{G_DUMMY}"' in page
    assert f'/models/{GYM}/move' in page  # SPEC-035 MEM-03 (before step 5f: no move link)
    assert "Toys &amp; Gaming" in page


def test_member_can_be_moved_out(client, collection):
    """Before step 5f a member could not be moved; SPEC-035 MEM-03 allows it."""
    assert client.get(f"/models/{GYM}/move").status_code == 200
    response = client.post(f"/models/{GYM}/move", data={"category": "Home", "subcategory": ""},
                           follow_redirects=False)
    assert response.status_code == 303
    assert (collection / "Home" / "Gym Equipment").is_dir()


def test_member_title_change_stays_in_the_group(client, collection):
    """AC-10."""
    page = client.get(f"/models/{CORE}/edit").text
    marker = 'name="fingerprint" value="'
    start = page.index(marker) + len(marker)
    data = {"description": "", "source_urls": "", "creator_name": "", "license": "", "title": "Core parts",
            "fingerprint": page[start:page.index('"', start)]}
    preview = client.post(f"/models/{CORE}/edit", data=data).text
    marker = 'name="rename_signature" value="'
    start = preview.index(marker) + len(marker)
    data["rename_signature"] = preview[start:preview.index('"', start)]
    assert client.post(f"/models/{CORE}/edit", data=data, follow_redirects=False).status_code == 303
    group = collection / "Toys & Gaming" / "Miniatures" / "Dummy13"
    assert (group / "Core parts" / "3dbutler.json").exists() and not (group / "Core").exists()
    assert f'href="/groups/{G_DUMMY}"' in client.get(f"/models/{CORE}").text
    assert cards(client.get("/").text) == ["Dummy13", "Hook", "Lid holder", "Shelf"]
