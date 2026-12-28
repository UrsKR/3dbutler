"""The warning about models that are in the library already (specs/areas/adding.md)."""

import html
import json
import plistlib
import re

import pytest
from conftest import STL_BYTES, client_for, make_group, make_model, put, snapshot

from threedbutler.bulk_import import Progress, preview_bulk
from threedbutler.known_models import KnownModels
from threedbutler.library import Library

RACK = "9a1e0c6e-0000-4000-8000-000000002610"
SHELF = "9a1e0c6e-0000-4000-8000-000000002611"
ADDRESS = "https://www.printables.com/model/1"
MODEL_ASKS = "/models/new/known"
FOLDER_ASKS = "/models/import-folder/known"


def make_rack(library, rel="Home/Kitchen/Lid rack"):
    return make_model(library, rel, id=RACK, files=("lid.stl", "lid.FCStd", "photo.jpg"), source_urls=[ADDRESS])


@pytest.fixture
def rack(library):
    return make_rack(library)


@pytest.fixture
def http(config_dir, library, rack):
    return client_for(config_dir, library)


def words(page):
    """The text as the user reads it."""
    return " ".join(html.unescape(re.sub(r"(&nbsp;)?<svg.*?</svg>|<[^>]+>", "", page)).split())


def said(response):
    if response.status_code == 204:
        return ""
    assert response.status_code == 200
    return words(response.text)


def about_model(http, *files, title="New", links=(), **values):
    """What "Add model" asks for these files: (name, size)."""
    return said(http.post(MODEL_ASKS, data={"title": title, "file": [json.dumps(f) for f in files], **values},
                          files=[("files", link) for link in links] or None))


def about_folder(http, folder, title="New", category="", **values):
    return said(http.post(FOLDER_ASKS, data={"path": str(folder), "previewed": str(folder), "title": title,
                                             "category": category, **values}))


def webloc(address):
    return plistlib.dumps({"URL": address})


# --- what counts as the same ----------------------------------------------------------------------------------


def test_a_file_in_common_is_named(http, library, tmp_path):
    """AC-ADD-42 (ADD-51, ADD-55)."""
    before = snapshot(library)
    pot = put(tmp_path / "Pot holder", "extra.stl", "lid.stl")
    text = about_folder(http, pot, "Pot holder")
    assert text == "This model seems to be in the library already: “Lid rack” in Home / Kitchen (same file: lid.stl)."
    assert snapshot(library) == before


def test_another_size_or_only_a_picture_in_common_is_nothing(http, tmp_path):
    """AC-ADD-42 (ADD-51)."""
    put(tmp_path / "A", "lid.stl", content=STL_BYTES + b"x")
    put(tmp_path / "B", "new.stl", "photo.jpg")
    assert about_folder(http, tmp_path / "A") == about_folder(http, tmp_path / "B") == ""
    assert about_model(http, ("new.stl", 5), ("photo.jpg", len(STL_BYTES))) == ""


def test_a_model_of_one_file_is_found_by_one_of_many(config_dir, library, tmp_path):
    """AC-ADD-42 (ADD-51): and the other way round."""
    make_model(library, "Hook", files=("hook.stl",))
    make_model(library, "Set", files=("a1.stl", "a2.stl", "a3.stl"))
    http = client_for(config_dir, library)
    many = put(tmp_path / "Many", "1.stl", "2.stl", "3.stl", "4.stl", "hook.stl")
    one = put(tmp_path / "One", "a2.stl")
    assert "“Hook”, uncategorized (same file: hook.stl)." in about_folder(http, many)
    assert "“Set”" in about_folder(http, one)


def test_case_and_sub_folders_do_not_matter(config_dir, library, tmp_path):
    """ADD-51."""
    folder = make_model(library, "Box", files=("box.3mf",))
    put(folder, "STL/Lid.stl")
    http = client_for(config_dir, library)
    assert "(same file: Lid.stl)" in about_folder(http, put(tmp_path / "New", "a.stl", "Parts/LID.STL"),
                                                       answer="one")
    assert "(same file: Lid.stl)" in about_model(http, ("LID.stl", len(STL_BYTES)))


def test_several_files_in_common(config_dir, library):
    """ADD-55, NFR-11."""
    names = [f"{n}.stl" for n in "abcde"]
    make_model(library, "Set", files=names)
    http = client_for(config_dir, library)
    size = len(STL_BYTES)
    assert "(same files: a.stl, b.stl)" in about_model(http, ("a.stl", size), ("b.stl", size))
    assert "(same files: a.stl, b.stl, c.stl and 2 more)" in about_model(http, *((n, size) for n in names))


def test_composed_and_decomposed_letters_are_the_same(config_dir, library):
    """ADD-51, ADD-53: macOS may hand out names with decomposed letters."""
    make_model(library, "Tür", files=("tür.stl",))
    http = client_for(config_dir, library)
    assert "same file" in about_model(http, ("tu\u0308r.stl", len(STL_BYTES)))
    assert "same title" in about_model(http, title="Tu\u0308r")


def test_a_link_file_or_a_typed_link_is_named(http):
    """AC-ADD-43 (ADD-52)."""
    expected = "“Lid rack” in Home / Kitchen (same source link)"
    assert expected in about_model(http, ("new.stl", 5), links=[("page.webloc", webloc(ADDRESS))])
    assert expected in about_model(http, ("new.stl", 5), source_urls=f"https://example.org/x\n{ADDRESS}")


@pytest.mark.parametrize("address", ["http://printables.com/model/1/#files", "https://WWW.Printables.com/model/1",
                                     "https://www.printables.com:443/model/1"])
def test_other_spellings_of_an_address(http, address):
    """AC-ADD-43 (ADD-52)."""
    assert "same source link" in about_model(http, source_urls=address)


@pytest.mark.parametrize("address", [f"{ADDRESS}?x=2", "https://www.printables.com/model/12", "https://[x", "no link",
                                     "https://www.printables.com:99999/model/1", "https://www.printables.com/MODEL/1"])
def test_other_addresses(http, address):
    """AC-ADD-43 (ADD-52)."""
    assert about_model(http, source_urls=address) == ""


def test_the_links_of_a_folder(http, tmp_path):
    """ADD-52, CLN-17: those of its link files, or of its record."""
    folder = put(tmp_path / "A", "new.stl")
    (folder / "page.webloc").write_bytes(webloc(ADDRESS))
    assert "same source link" in about_folder(http, folder)
    make_model(tmp_path, "B", files=("new.stl",), source_urls=[ADDRESS])
    assert "same source link" in about_folder(http, tmp_path / "B")


def test_the_same_title_in_any_category(http):
    """AC-ADD-44 (ADD-53)."""
    for category in ("Workshop", "Home / Kitchen"):
        assert "“Lid rack” in Home / Kitchen (same title)" in about_model(http, title=" lid  RACK ", category=category)


def test_all_that_is_the_same_is_named(http):
    """ADD-55."""
    text = about_model(http, ("lid.stl", len(STL_BYTES)), title="Lid rack", source_urls=ADDRESS)
    assert "(same file: lid.stl; same source link; same title)" in text


def test_nothing_in_common(http, tmp_path):
    """AC-ADD-50 (ADD-26)."""
    assert about_model(http, ("new.stl", 5), source_urls="https://example.org") == ""
    assert about_folder(http, put(tmp_path / "Hook", "hook.stl"), "Hook") == ""


# --- groups and several models ----------------------------------------------------------------------------------


def test_a_member_of_a_group_is_found(config_dir, library):
    """AC-ADD-48 (ADD-26)."""
    make_group(library, "Home/Shelf", id=SHELF)
    make_rack(library, "Home/Shelf/Lid rack")
    text = about_model(client_for(config_dir, library), title="Lid rack")
    assert "“Lid rack” in Home (same title)" in text


def test_the_members_and_the_title_of_a_new_group(config_dir, library, rack, tmp_path):
    """AC-ADD-48 (ADD-54)."""
    make_group(library, "Home/Shelf", id=SHELF)
    make_model(library, "Home/Shelf/Hook")
    http = client_for(config_dir, library)
    make_group(tmp_path, "New")
    put(tmp_path, "New/Lid rack/rack.stl", "New/Pin/pin.stl")
    text = about_folder(http, tmp_path / "New", "Shelf", answer="group")
    assert text.startswith("At least one of these seems to be in the library already:")
    assert "“Lid rack” in Home / Kitchen (same title)" in text
    assert "“Shelf” in Home (same title)" in text
    page = http.post(FOLDER_ASKS, data={"path": str(tmp_path / "New"), "previewed": str(tmp_path / "New"),
                                        "title": "Shelf", "category": "", "answer": "group"}).text
    assert f'href="/groups/{SHELF}"' in page and f'href="/models/{RACK}"' in page


def test_the_own_files_of_a_new_group(http, tmp_path):
    """ADD-54."""
    make_group(tmp_path, "New")
    put(tmp_path, "New/lid.stl", "New/Pin/pin.stl")
    assert "(same file: lid.stl)" in about_folder(http, tmp_path / "New", answer="group")


def test_the_title_of_a_model_is_not_compared_with_groups(config_dir, library):
    """ADD-53, ADD-54."""
    make_group(library, "Home/Shelf", id=SHELF)
    make_model(library, "Home/Shelf/Hook")
    assert about_model(client_for(config_dir, library), title="Shelf") == ""


def test_a_folder_that_becomes_several_models(http, tmp_path):
    """ADD-54: with "Several models" each is compared, with "One model" the folder as a whole."""
    folder = put(tmp_path / "Set", "Lid rack.stl", "Pin.stl", "Box/box.stl")
    text = about_folder(http, folder, "Set", answer="several")
    assert text.startswith("At least one of these seems") and "(same title)" in text
    assert about_folder(http, folder, "Set", answer="one") == ""


# --- the question ----------------------------------------------------------------------------------------------


def test_five_are_named_those_with_the_same_file_first(config_dir, library):
    """AC-ADD-49 (ADD-55)."""
    for number in range(1, 7):
        make_model(library, f"Model {number}", source_urls=[ADDRESS])
    make_model(library, "Zebra", files=("lid.stl",), source_urls=[ADDRESS])
    http = client_for(config_dir, library)
    text = about_model(http, ("lid.stl", len(STL_BYTES)), source_urls=ADDRESS)
    assert re.findall("“(.*?)”", text) == ["Zebra", "Model 1", "Model 2", "Model 3", "Model 4"]
    assert "and 2 more" in text


def test_the_link_says_that_it_opens_in_a_new_tab(http):
    """AC-ADD-46 (ADD-57)."""
    page = http.post(MODEL_ASKS, data={"title": "Lid rack"}).text
    link = re.search(rf'<a href="/models/{RACK}" target="_blank".*?</a>', page, re.DOTALL)[0]
    assert re.search('data-icon="arrow-up-right"[^>]* aria-label="opens in a new tab"', link)


def test_titles_are_shown_as_text(config_dir, library):
    """ADD-55."""
    make_model(library, "Odd", title="<b>Odd</b>")
    page = client_for(config_dir, library).post(MODEL_ASKS, data={"title": "<b>Odd</b>"}).text
    assert "&lt;b&gt;Odd" in page and "<b>" not in page


@pytest.mark.parametrize("values", [{}, {"title": "", "file": "no json"}, {"title": "x", "file": '["a.stl"]'},
                                    {"title": "x", "file": '{"a": 1}'}, {"title": "x", "file": '[1, 2]'}])
def test_incomplete_entries_are_no_question(http, values):
    """ADD-55: adding itself says what is wrong."""
    assert http.post(MODEL_ASKS, data=values).status_code == 204


def test_a_folder_that_will_be_refused_is_no_question(http, tmp_path):
    """ADD-55, ADD-46."""
    assert about_folder(http, tmp_path / "gone") == ""
    assert about_folder(http, put(tmp_path / "Lid rack", "lid.stl"), title=" ") == ""
    assert http.post(FOLDER_ASKS, data={"path": ""}).status_code == 204


def test_the_forms_ask_first(http, tmp_path):
    """ADD-55."""
    folder = put(tmp_path / "Pot", "pot.stl")
    assert f'data-known="{MODEL_ASKS}"' in http.get("/models/new").text
    assert f'data-known="{FOLDER_ASKS}"' in http.get("/models/import-folder", params={"path": str(folder)}).text


# --- the list of several folders -------------------------------------------------------------------------------


def row(page, name):
    return re.search(rf'<tr><td><input type="checkbox" name="selected" value="{name}".*?</tr>', page, re.DOTALL)[0]


def ticked(page, name):
    return " checked" in row(page, name).split(">", 4)[2]


@pytest.fixture
def downloads(tmp_path):
    return put(tmp_path / "Downloads", "Lid rack/rack.stl", "Hook/hook.stl")


def test_the_list_says_it_and_does_not_tick_the_row(http, downloads):
    """AC-ADD-47 (ADD-58)."""
    page = http.get("/models/import-folder", params={"path": str(downloads)}).text
    assert not ticked(page, "Lid rack") and ticked(page, "Hook")
    assert "Seems to be in the library already: “Lid rack” in Home / Kitchen (same title)" in words(row(page, "Lid rack"))
    assert f'href="/models/{RACK}" target="_blank"' in row(page, "Lid rack")
    assert "in the library already" not in row(page, "Hook")


def test_the_users_ticks_stay(http, downloads):
    """ADD-58, CLN-14."""
    page = http.post("/models/bulk-import", data={"path": str(downloads), "update": "1", "selected": ["Lid rack"]}).text
    assert ticked(page, "Lid rack") and not ticked(page, "Hook")


def test_a_row_is_compared_as_everything_it_can_become(http, tmp_path):
    """ADD-58."""
    source = put(tmp_path / "Downloads", "Set/Lid rack.stl", "Set/Pin.stl", "Hook/hook.stl")
    page = http.get("/models/import-folder", params={"path": str(source)}).text
    assert not ticked(page, "Set") and "(same title)" in row(page, "Set")


def test_the_list_as_one_group_names_a_group_with_its_title(config_dir, library, tmp_path):
    """ADD-54, ADD-58."""
    make_group(library, "Home/Shelf", id=SHELF)
    make_model(library, "Home/Shelf/Hook")
    source = put(tmp_path / "Shelf", "A/a.stl", "B/b.stl")
    page = client_for(config_dir, library).get("/models/import-folder", params={"path": str(source), "as_group": "1"}).text
    assert "Seems to be in the library already: “Shelf” in Home (same title)" in words(page)


def test_a_row_that_failed_stays_ticked(library, rack, downloads):
    """ADD-58, CLN-14: the user has ticked it before."""
    progress = Progress(downloads, errors={"Lid rack": "No space left on device"})
    known = KnownModels(Library(library))
    listed = preview_bulk(library, downloads, progress=progress, known=known).rows
    assert [(r.relative, r.selected, bool(r.known)) for r in listed] == [("Hook", True, False), ("Lid rack", True, True)]
