"""The first start: the kind of folder, and what follows it (specs/areas/settings.md)."""

import html
import re
from dataclasses import replace

import pytest
from conftest import client_for, make_group, make_model, put, snapshot

from threedbutler import sample
from threedbutler.settings import load_settings, save_settings

EMPTY, COLLECTION = "A new or empty folder", "The folder with your current collection"
BENCHY = "3D Printing/Benchmarks/3DBenchy"


@pytest.fixture
def web(config_dir):
    return client_for(config_dir, follow_redirects=False)


@pytest.fixture
def library(tmp_path):
    return tmp_path / "Models"


def save(web, root, kind):
    return web.post("/settings", data={"library_root": str(root)} | ({"kind": kind} if kind else {}))


def dialog(page):
    return re.search(r'<dialog class="page-dialog first-start".*?</dialog>', page, re.DOTALL).group(0)


def refusal(page):
    return html.unescape(re.search(r'<p class="error" role="alert">(.*?)</p>', page, re.DOTALL).group(1))


def message(web, root, kind):
    return web.get("/api/validate", params={"field": "library_root", "path": str(root), "kind": kind}).json()["error"]


def add_folder(web, source, title, **more):
    return web.post("/models/import-folder", data={"path": str(source), "previewed": str(source), "title": title,
                                                   "category": "Boats", **more})


# --- the choice (SET-35 to SET-37, SET-41) ------------------------------------------------------------------

def test_the_first_screen(web):
    """AC-SET-35 (SET-29, SET-35)."""
    page = dialog(web.get("/setup").text)
    assert re.findall(r'<a class="choice" href="([^"]*)"', page) == ["/setup?kind=new", "/setup?kind=collection"]
    assert EMPTY in page and COLLECTION in page and "Quit 3D Butler" in page
    assert 'name="library_root"' not in page
    assert dialog(web.get("/setup?kind=other").text) == page


@pytest.mark.parametrize(("kind", "title"), [("new", "Choose a new or empty folder"),
                                             ("collection", "Choose the folder with your current collection")])
def test_the_second_screen(web, library, config_dir, kind, title):
    """AC-SET-35 (SET-45); it is the same after a refusal (SET-33)."""
    for page in (web.get(f"/setup?kind={kind}").text, save(web, "Models", kind).text):
        page = dialog(page)
        assert re.search(r'<h1 id="first-start-title">(.*?)</h1>', page).group(1) == title
        assert f'<input type="hidden" name="kind" value="{kind}">' in page and 'name="library_root"' in page
        assert re.search(r'<a class="button aside" href="/setup">Back</a>', page)
        assert "Quit 3D Butler" not in page and 'class="choice"' not in page
    assert not config_dir.exists() or not (config_dir / "settings.json").exists()


@pytest.mark.parametrize("kind", ["", "other"])
def test_without_a_choice(web, library, config_dir, kind):
    """AC-SET-35 (SET-35)."""
    answer = save(web, library, kind)
    assert answer.status_code == 400 and refusal(answer.text) == "Please choose what kind of folder it is."
    assert 'class="choice"' in answer.text and not library.exists() and not (config_dir / "settings.json").exists()


def test_a_folder_with_models_is_not_empty(web, library, config_dir):
    """AC-SET-36 (SET-36, SET-41): already below the field, and when it is saved."""
    put(library, "Hook/hook.stl")
    answer = save(web, library, "new")
    assert answer.status_code == 400 and not (config_dir / "settings.json").exists()
    assert refusal(answer.text) == message(web, library, "new")
    assert "is not empty" in refusal(answer.text) and f"choose “Back” and then “{COLLECTION}”" in refusal(answer.text)
    assert message(web, library, "collection") is None
    assert save(web, library, "collection").status_code == 303


def test_hidden_files_do_not_count(web, library):
    """AC-SET-36 (SET-36)."""
    put(library, ".DS_Store")
    assert message(web, library, "new") is None and save(web, library, "new").status_code == 303


def test_what_is_no_collection(web, library, tmp_path):
    """AC-SET-37 (SET-37, SET-41, Q-519)."""
    empty, notes = tmp_path / "empty", tmp_path / "notes"
    empty.mkdir()
    put(notes, "notes.txt")
    put(notes, ".hidden/hook.stl")
    for folder, reason in ((library, "does not exist"), (empty, "is empty"), (notes, "no printable or CAD file")):
        answer = save(web, folder, "collection")
        assert answer.status_code == 400 and reason in refusal(answer.text), folder
        assert refusal(answer.text) == message(web, folder, "collection")
    for folder in (library, empty, notes):
        assert f"choose “Back” and then “{EMPTY}”" in message(web, folder, "collection")
    assert "a new folder in it" in message(web, notes, "collection")
    assert "a new folder in it" in message(web, notes, "new")
    assert not library.exists()


def test_a_collection_with_one_file_far_below(web, library):
    """AC-SET-37 (SET-37)."""
    put(library, "a/b/c/part.FCStd")
    assert save(web, library, "collection").status_code == 303


def test_the_settings_need_no_choice(web, library, tmp_path):
    """SET-35: only on the first start."""
    save(web, library, "new")
    other = tmp_path / "Other"
    put(other, "notes.txt")
    assert web.post("/settings", data={"library_root": str(other)}).status_code == 303
    assert message(web, other, "") is None


# --- a new folder: "Add folder", then the sample model (SET-38, SET-42 to SET-44) ---------------------------

def test_a_new_folder(web, library, config_dir):
    """AC-SET-32 (SET-32, SET-38, SET-42)."""
    answer = save(web, library, "new")
    assert answer.headers["location"] == "/?start=import"
    page = web.get("/?start=import").text
    assert 'href="/models/import-folder" data-dialog data-at-once' in page and "data-due=" not in page
    assert list(library.iterdir()) == []
    page = web.get("/").text
    assert "data-at-once" not in page and "We added a sample model" in page and "data-due=" in page
    assert (library / BENCHY / "3DBenchy.3mf").is_file()
    assert "data-at-once" not in web.get("/?start=import").text  # e.g. "Back" of the browser
    assert load_settings(config_dir).sample_due is False


def test_not_now(web, library, tmp_path):
    """AC-SET-42 (SET-38, SET-44): on every page of "Add folder"."""
    source = tmp_path / "Downloads"
    put(source, "Hook/hook.stl")
    put(source, "Pot/pot.stl")
    save(web, library, "new")
    pages = ("/models/import-folder", f"/models/import-folder?path={source}/Hook", f"/models/import-folder?path={source}")
    not_now = r'<a class="button" href="/\?hint=add" data-cancel data-leave>Not now</a>'
    for address in pages:
        page = web.get(address).text
        assert re.search(not_now, page) and ">Cancel</a>" not in page, address
    assert "You can import your models here at any time." in web.get("/?hint=add").text
    assert "You can import your models here" not in web.get("/").text
    for address in pages:
        page = web.get(address).text
        assert ">Cancel</a>" in page and "Not now" not in page and "data-leave" not in page, address


def test_the_sample_after_an_import(web, library, tmp_path):
    """AC-SET-40 (SET-42)."""
    source = tmp_path / "Hook"
    put(source, "hook.stl")
    save(web, library, "new")
    address = add_folder(web, source, "Hook").headers["location"]
    assert web.get(address).status_code == 200
    assert not (library / BENCHY).exists()
    page = web.get("/").text
    assert (library / BENCHY).is_dir() and page.count('class="model-card"') == 2


def test_no_sample_while_an_import_is_running(web, library, monkeypatch):
    """AC-SET-40 (SET-42)."""
    save(web, library, "new")
    state = web.app.state.butler
    monkeypatch.setattr(type(state), "import_running", lambda self: True)
    web.get("/")
    assert not (library / BENCHY).exists()
    monkeypatch.undo()
    web.get("/")
    assert (library / BENCHY).is_dir()


def test_the_sample_after_the_next_start(web, library, config_dir):
    """AC-SET-40 (SET-42)."""
    save(web, library, "new")
    web.get("/?start=import")
    again = client_for(config_dir)
    assert not (library / BENCHY).exists()
    again.get("/")
    assert (library / BENCHY).is_dir()


@pytest.mark.parametrize(("name", "content", "title"), [
    ("boat.3mf", b"changed", "3dbenchy"),
    (sample.FILE.name, sample.FILE.read_bytes(), "My boat"),
    ("boat.url", b"[InternetShortcut]\nURL=https://3dbenchy.com\n", "Little boat"),
])
def test_the_users_own_benchy_takes_priority(web, library, tmp_path, name, content, title):
    """AC-SET-41 (SET-43): the same title, file or source link."""
    source = tmp_path / "Mine"
    source.mkdir()
    (source / name).write_bytes(content)
    put(source, "other.stl")
    save(web, library, "new")
    assert add_folder(web, source, title).status_code == 303
    before = snapshot(library)
    for _ in range(2):
        assert "We added a sample model" not in web.get("/").text
    web.post("/rescan")
    assert snapshot(library) == before
    assert not (library / BENCHY).exists()


def test_a_benchy_in_a_group_takes_priority_too(web, library):
    """SET-43."""
    save(web, library, "new")
    make_group(library, "Boats")
    make_model(library, "Boats/3DBenchy")
    web.get("/")
    assert not (library / BENCHY).exists()


def test_no_sample_in_another_library(web, library, tmp_path, config_dir):
    """GDE-07, SET-42: the folder was changed in the settings before the sample was added; or 3D Butler runs with --library."""
    save(web, library, "new")
    other = tmp_path / "Other"
    other.mkdir()
    client_for(config_dir, library_override=other).get("/")
    assert list(other.iterdir()) == []
    web.post("/settings", data={"library_root": str(other)})
    web.get("/")
    assert list(other.iterdir()) == [] and list(library.iterdir()) == []


def test_the_sample_cannot_be_written(web, library, monkeypatch):
    """GDE-11."""
    save(web, library, "new")

    def full(root):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(sample, "add_sample", full)
    assert "The sample model could not be added: No space left on device" in web.get("/").text
    assert "The sample model" not in web.get("/").text


# --- the current collection (SET-39, SET-40) ----------------------------------------------------------------

@pytest.fixture
def collection(library):
    for name in ("Hook/hook.stl", "Kitchen/Lid/lid.stl", "Kitchen/Pot/pot.3mf", "Box/box.stl", "Box/Lid/lid.stl"):
        put(library, name)  # "Box" is unclear
    return library


def test_adopting_the_collection(web, collection):
    """AC-SET-38 (SET-39)."""
    before = snapshot(collection)
    assert save(web, collection, "collection").headers["location"] == "/?start=adopt"
    page = web.get("/?start=adopt").text
    assert 'href="/adopt" data-dialog data-at-once' in page and "data-due=" not in page
    question = web.get("/adopt").text
    assert "Adopt the 3 models in this folder?" in question and "Nothing is moved or renamed" in question
    assert re.search(r'<a class="button" href="/" data-cancel data-leave[^>]*>Not now</a>', question)
    assert snapshot(collection) == before
    answer = web.post("/rescan", data={"next": "/"}, headers={"X-Dialog": "1"})
    page = web.get(answer.headers["x-location"]).text
    assert "3 models were adopted" in page and "not sure about 1 folder" in page and page.count('class="model-card"') == 3
    after = snapshot(collection)
    assert all(after[name] == facts for name, facts in before.items() if "." in name)  # the files; a folder has a new date
    assert sorted(set(after) - set(before)) == ["Hook/3dbutler.json", "Kitchen/Lid/3dbutler.json", "Kitchen/Pot/3dbutler.json"]
    assert "data-due=" in page and "data-at-once" not in web.get("/?start=adopt").text
    assert web.get("/adopt").headers["location"] == "/"


def test_not_adopting_the_collection(web, collection):
    """AC-SET-39 (SET-40)."""
    before = snapshot(collection)
    save(web, collection, "collection")
    page = web.get("/").text
    assert "The 3 models in this folder are not adopted yet." in page and "There are no models yet" not in page
    assert re.search(r'<a [^>]*href="/adopt" data-dialog[^>]*>Adopt them', page) and "data-at-once" not in page
    assert snapshot(collection) == before


def test_one_model_to_adopt(web, library):
    """NFR-11."""
    put(library, "Hook/hook.stl")
    save(web, library, "collection")
    assert "Adopt the model in this folder?" in web.get("/adopt").text
    page = web.get("/").text
    assert "The model in this folder is not adopted yet." in page and "Adopt it" in page


def test_a_collection_of_3d_butler(web, library):
    """AC-SET-39 (SET-40), GDE-07: shown at once, and without a sample."""
    make_model(library, "Home/Hook")
    before = snapshot(library)
    save(web, library, "collection")
    page = web.get("/?start=adopt").text
    assert "data-at-once" not in page and page.count('class="model-card"') == 1 and "data-due=" in page
    assert snapshot(library) == before


def test_only_unclear_folders(web, library):
    """SET-40."""
    put(library, "Box/box.stl")
    put(library, "Box/Lid/lid.stl")
    save(web, library, "collection")
    page = web.get("/?start=adopt").text
    assert "data-at-once" not in page and "not sure about 1 folder" in page


# --- the hint about models that are not adopted yet (SET-47, SET-48) ----------------------------------------

def hint(page):
    found = re.search(r'<p class="[^"]*adopt-notice"[^>]*>(.*?)</p>', page, re.DOTALL)
    return found and re.sub(r"<[^>]+>", "", found.group(1))


def folders(web):
    return re.findall(r"<li><code>(.*?)</code></li>", web.get("/adopt").text)


def answer_box(web):
    stamp = re.search(r'name="stamp" value="([^"]+)"', web.get("/sort?at=Box").text)[1]
    assert web.post("/sort", data={"path": "Box", "stamp": stamp, "answer": "one"}).status_code == 303


def test_the_hint_stays_after_an_answer(web, library):
    """AC-SET-47, AC-SET-48 (SET-47, SET-48)."""
    put(library, "Lamp/lamp.stl", "Figures/Elf/elf.stl", "Box/box.stl", "Box/Lid/lid.stl")
    save(web, library, "collection")
    assert hint(web.get("/").text) is None  # the text of the empty library (SET-40)
    answer_box(web)
    before = snapshot(library)
    page = web.get("/").text
    assert page.count('class="model-card"') == 1
    assert hint(page) == "2 new models are not adopted yet. Adopt them ..."
    assert re.search(r'<a href="/adopt" data-dialog>Adopt them', page)
    question = web.get("/adopt").text
    assert "Adopt 2 new models?" in question and "Nothing is moved or renamed" in question
    assert folders(web) == ["Figures/Elf", "Lamp"]
    assert snapshot(library) == before
    page = web.get(web.post("/rescan", data={"next": "/"}).headers["location"]).text
    assert page.count('class="model-card"') == 3 and hint(page) is None


def test_the_hint_stays_after_an_answer_that_adopts(web, library):
    """SET-47: "Several models" adopts only what is in the answered folder (Q-438)."""
    put(library, "Lamp/lamp.stl", "Box/Lid/lid.stl", "Box/box.stl")
    save(web, library, "collection")
    web.app.state.butler.rescan(adopt=True, within=[library / "Box"])
    assert len(web.app.state.butler.library().adoptable) == 1
    web.app.state.butler.rescan(adopt=True, within=[library / "Lamp"])
    assert web.app.state.butler.library().adoptable == []


def test_the_hint_about_one_model(config_dir, library):
    """SET-47, SET-48, NFR-11."""
    make_model(library, "Home/Hook")
    put(library, "New/new.stl")
    web = client_for(config_dir, library)
    assert hint(web.get("/").text) == "1 new model is not adopted yet. Adopt it ..."
    assert "Adopt 1 new model?" in web.get("/adopt").text and folders(web) == ["New"]


def test_no_hint_when_every_folder_has_a_record(config_dir, library):
    """AC-SET-49 (SET-47)."""
    make_model(library, "Home/Hook")
    web = client_for(config_dir, library, follow_redirects=False)
    assert hint(web.get("/").text) is None and web.get("/adopt").headers["location"] == "/"


@pytest.mark.parametrize(("count", "more"), [(10, None), (11, "and 1 more"), (15, "and 5 more")])
def test_the_question_names_up_to_ten_folders(config_dir, library, count, more):
    """SET-48."""
    make_model(library, "Home/Hook")
    put(library, *(f"New/m{i:02}/m.stl" for i in range(count)))
    web = client_for(config_dir, library)
    assert folders(web) == [f"New/m{i:02}" for i in range(10)]
    assert re.findall(r"and \d+ more", web.get("/adopt").text) == ([more] if more else [])


def test_the_folders_move_with_their_category(config_dir, library):
    """SET-48: the index is updated without a scan (DEP-08)."""
    make_model(library, "Home/Hook")
    put(library, "Home/New/new.stl", "Other/o.stl")
    web = client_for(config_dir, library)
    assert web.post("/categories/rename", data={"cat": "Home", "new_path": "Garden"}).status_code == 200
    assert folders(web) == ["Garden/New", "Other"]


def test_not_now_leaves_only_the_first_start(config_dir, library):
    """SET-48: later, "Not now" closes the question, and the overview stays as it is, e.g. with its filter."""
    make_model(library, "Home/Hook")
    put(library, "New/new.stl")
    web = client_for(config_dir, library)
    save_settings(config_dir, replace(load_settings(config_dir), guide_seen=False))
    assert "data-leave" in web.get("/adopt").text
    save_settings(config_dir, replace(load_settings(config_dir), guide_seen=True))
    page = web.get("/adopt").text
    assert "data-leave" not in page and "data-cancel" in page
