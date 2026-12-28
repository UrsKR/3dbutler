"""The settings and the library folder (specs/areas/settings.md, SET-01 to SET-21)."""

import errno
import json
import os
from pathlib import Path

import platformdirs
import pytest
from conftest import client_for, make_model

from threedbutler import settings
from threedbutler.settings import (
    DEFAULT_PORT,
    Settings,
    SettingsError,
    create_library_root,
    default_config_dir,
    library_root_notice,
    load_settings,
    missing_directories,
    save_settings,
    validate_library_root,
)

COMPLETE = "Please enter the complete path."
BROKEN = '{"library_root": "/somewhere", "port": 90'


@pytest.fixture
def hook_web(library, config_dir):
    make_model(library, "Hook", title="Hook")
    return client_for(config_dir, library, follow_redirects=False)


@pytest.fixture
def not_writable(monkeypatch):
    """The settings file cannot be replaced, on every platform."""
    replace = os.replace

    def refuse(source, target):
        if Path(source).name.startswith(".settings-"):
            raise PermissionError(errno.EACCES, "Permission denied", str(target))
        return replace(source, target)

    monkeypatch.setattr(os, "replace", refuse)


@pytest.fixture
def configured(config_dir, library):
    save_settings(config_dir, Settings(library, 8765))
    make_model(library, "Home/Study/Cable Clip", keywords=["desk", "cable"])
    make_model(library, "Home/Kitchen/Lid rack")
    make_model(library, "Node Panel")
    return client_for(config_dir)


@pytest.fixture
def readonly_dir(tmp_path):
    locked = tmp_path / "locked"
    locked.mkdir()
    locked.chmod(0o555)
    if os.access(locked, os.W_OK):
        locked.chmod(0o755)
        pytest.skip("running with permissions that ignore chmod")
    yield locked
    locked.chmod(0o755)


# --- the first start (SET-05) -------------------------------------------------------------------------------

def test_first_start_redirects_to_setup(config_dir):
    """SET-05 AC-SET-04."""
    response = client_for(config_dir).get("/", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/setup"
    page = client_for(config_dir).get("/setup")
    assert page.status_code == 200
    assert "Welcome to 3D Butler!" in page.text


def test_before_the_first_start_is_done(config_dir, library):
    """AC-SET-04, Q-476."""
    hook_web = client_for(config_dir, follow_redirects=False)
    for address in ("/", "/keywords", "/categories", "/settings"):
        assert hook_web.get(address).headers.get("location") == "/setup", address
    assert "Welcome to 3D Butler" in hook_web.get("/setup").text
    assert hook_web.post("/settings", data={"kind": "new", "library_root": str(library)}).headers["location"] == "/?start=import"
    assert hook_web.get("/setup").headers.get("location") == "/"
    assert "<h1>Settings</h1>" in hook_web.get("/settings").text


def test_a_refused_path_on_the_first_start_stays_on_the_first_start(config_dir, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # if the path were accepted, the folder would be created here
    answer = client_for(config_dir, follow_redirects=False).post("/settings", data={"kind": "new", "library_root": "Models"})
    assert answer.status_code == 400 and "Choose a new or empty folder" in answer.text and COMPLETE in answer.text


def test_the_first_settings_cannot_be_saved(config_dir, tmp_path, not_writable):
    """AC-SET-02: the screen stays."""
    answer = client_for(config_dir, follow_redirects=False).post("/settings", data={"kind": "new", "library_root": str(tmp_path / "Models")})
    assert answer.status_code == 400
    assert "Choose a new or empty folder" in answer.text and "The settings could not be saved: Permission denied" in answer.text
    assert not (tmp_path / "Models").exists()


# --- the settings page (SET-01, SET-06) ---------------------------------------------------------------------

def test_settings_page_shows_fields(configured):
    """SET-01."""
    page = configured.get("/settings")
    assert 'name="library_root"' in page.text and 'name="slicer_path"' not in page.text  # Q-090


def test_saving_settings(config_dir, library):
    """SET-01, LIB-01, SET-04."""
    response = client_for(config_dir).post(
        "/settings", data={"kind": "new", "library_root": str(library)}, follow_redirects=False)
    assert response.status_code == 303
    assert load_settings(config_dir).library_root == library


def test_changing_library_root_shows_other_models(configured, config_dir, tmp_path):
    """SET-06 AC-SET-09."""
    other = tmp_path / "other"
    make_model(other, "Toys/Dragon")
    configured.post("/settings", data={"library_root": str(other)})
    page = configured.get("/")
    assert "Dragon" in page.text and "Cable Clip" not in page.text


def test_library_override(config_dir, library, tmp_path):
    """RUN-07."""
    save_settings(config_dir, Settings(library, 8765))
    other = tmp_path / "copy"
    make_model(other, "Copied Model")
    page = client_for(config_dir, library_override=other).get("/")
    assert "Copied Model" in page.text


def test_with_a_library_for_this_run_only(config_dir, library):
    """RUN-07, Q-476: nothing is chosen in the settings, but there is a library."""
    hook_web = client_for(config_dir, library_override=library, follow_redirects=False)
    assert hook_web.get("/setup").headers.get("location") == "/"
    assert "started with --library" in hook_web.get("/settings").text


# --- the path of the library folder (SET-07, SET-17) --------------------------------------------------------

def test_validate_library_root(tmp_path):
    """SET-07, SET-15: a missing but creatable directory is valid."""
    assert validate_library_root(tmp_path) is None
    assert validate_library_root(tmp_path / "missing") is None
    (tmp_path / "file.txt").write_text("x")
    assert "not a folder" in validate_library_root(tmp_path / "file.txt")


def test_invalid_library_root_is_refused(config_dir, tmp_path):
    """SET-07, SET-17: a path below a file can never be created."""
    (tmp_path / "file.txt").write_text("x")
    response = client_for(config_dir).post("/settings", data={"kind": "new", "library_root": str(tmp_path / "file.txt" / "lib")})
    assert response.status_code == 400
    assert "cannot be created" in response.text
    assert load_settings(config_dir).library_root is None


def test_validate_api(client, tmp_path):
    """SET-07: immediate validation of typed or picked paths."""
    ok = client.get("/api/validate", params={"field": "library_root", "path": str(tmp_path)}).json()
    assert ok == {"error": None, "notice": None}
    (tmp_path / "file.txt").write_text("x")
    bad = client.get("/api/validate", params={"field": "library_root", "path": str(tmp_path / "file.txt")}).json()
    assert "not a folder" in bad["error"]
    assert client.get("/api/validate", params={"field": "slicer_path", "path": ""}).status_code == 400  # Q-090


@pytest.mark.parametrize("path", ["Models", "../Models", "./Models", "~nobody-of-this-name-3db/../Models"])
def test_an_incomplete_path_is_refused(hook_web, config_dir, library, tmp_path, monkeypatch, path):
    """AC-SET-05, Q-470."""
    start = tmp_path / "started" / "here"
    start.mkdir(parents=True)
    monkeypatch.chdir(start)
    if path.startswith("~"):  # Windows guesses the home folder of another user
        monkeypatch.setattr(os.path, "expanduser", lambda text: text)
    assert hook_web.get("/api/validate", params={"field": "library_root", "path": path}).json() == {
        "error": COMPLETE, "notice": None}
    answer = hook_web.post("/settings", data={"library_root": path})
    assert answer.status_code == 400 and COMPLETE in answer.text
    assert load_settings(config_dir).library_root == library
    assert list(start.iterdir()) == [] and [p.name for p in start.parent.iterdir()] == ["here"]


def test_the_home_folder_can_be_shortened(hook_web, config_dir, tmp_path, monkeypatch):
    """AC-SET-05."""
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    answer = hook_web.get("/api/validate", params={"field": "library_root", "path": "~/Models"}).json()
    assert answer["error"] is None and str(tmp_path / "Models") in answer["notice"]
    assert hook_web.post("/settings", data={"library_root": "~/Models"}).status_code == 303
    assert load_settings(config_dir).library_root == tmp_path / "Models"


def test_a_folder_that_cannot_be_read_is_refused(hook_web, config_dir, library, tmp_path, locked_folder):
    """AC-SET-08, Q-473."""
    closed = tmp_path / "closed"
    closed.mkdir()
    locked_folder(closed)
    message = f"The folder {closed} cannot be read: Permission denied."
    assert hook_web.get("/api/validate", params={"field": "library_root", "path": str(closed)}).json()["error"] == message
    answer = hook_web.post("/settings", data={"library_root": str(closed)})
    assert answer.status_code == 400 and message in answer.text
    assert load_settings(config_dir).library_root == library


@pytest.mark.parametrize("seen_before", [True, False])
def test_a_library_that_can_no_longer_be_read(hook_web, library, locked_folder, seen_before):
    """AC-SET-08, LIB-11, Q-473."""
    if seen_before:
        assert "Hook" in hook_web.get("/").text
    locked_folder(library)
    answer = hook_web.get("/")
    assert answer.status_code == 503
    text = " ".join(answer.text.split())
    assert f"The library folder <code>{library}</code> cannot be read: Permission denied." in text
    assert "Is the drive connected?" not in text and "Create it" not in text and "Try again" in text


# --- folders that are created (SET-15, SET-17) --------------------------------------------------------------

def test_missing_directories_from_top(tmp_path):
    target = tmp_path / "new" / "3D Models"
    assert missing_directories(target) == [tmp_path / "new", target]
    assert missing_directories(tmp_path) == []


def test_notice_names_directories_to_create(tmp_path):
    """SET-15."""
    target = tmp_path / "new" / "3D Models"
    notice = library_root_notice(target)
    assert "will be created" in notice
    assert str(tmp_path / "new") in notice and str(target) in notice
    assert library_root_notice(tmp_path) is None


def test_create_with_parents(tmp_path):
    """SET-15."""
    target = tmp_path / "new" / "3D Models"
    create_library_root(target)
    assert target.is_dir()


def test_cannot_create_below_readonly(readonly_dir):
    """SET-17."""
    target = readonly_dir / "lib"
    assert "cannot be created" in validate_library_root(target)
    with pytest.raises(OSError):
        create_library_root(target)
    assert not target.exists()


def test_failed_creation_leaves_nothing(tmp_path, monkeypatch):
    """SET-17: nothing half-created."""
    real_mkdir = os.mkdir
    calls = []

    def failing_mkdir(path, *args, **kwargs):
        calls.append(path)
        if len(calls) == 2:
            raise OSError("disk full")
        return real_mkdir(path, *args, **kwargs)

    monkeypatch.setattr(settings.os, "mkdir", failing_mkdir)
    with pytest.raises(OSError):
        create_library_root(tmp_path / "a" / "b")
    monkeypatch.undo()
    assert not (tmp_path / "a").exists()


def test_saving_missing_directory_creates_it(config_dir, tmp_path):
    """SET-15 AC-SET-06."""
    target = tmp_path / "new" / "3D Models"
    client = client_for(config_dir)
    response = client.post("/settings", data={"kind": "new", "library_root": str(target)}, follow_redirects=False)
    assert response.status_code == 303
    assert target.is_dir()
    assert load_settings(config_dir).library_root == target
    assert 'id="model-count">1 model<' in client.get("/").text  # the sample (GDE-07)


def test_saving_uncreatable_directory_is_refused(config_dir, readonly_dir):
    """SET-17 AC-SET-07."""
    client = client_for(config_dir)
    response = client.post("/settings", data={"kind": "new", "library_root": str(readonly_dir / "lib")})
    assert response.status_code == 400
    assert "cannot be created" in response.text
    assert load_settings(config_dir).library_root is None
    assert not (readonly_dir / "lib").exists()


def test_validate_api_gives_notice(config_dir, tmp_path):
    """SET-15."""
    client = client_for(config_dir)
    data = client.get("/api/validate", params={"field": "library_root", "path": str(tmp_path / "x" / "y")}).json()
    assert data["error"] is None
    assert "will be created" in data["notice"]


# --- the library folder is missing (SET-19) -----------------------------------------------------------------

def test_create_action_refuses_foreign_origin(config_dir, tmp_path):
    save_settings(config_dir, Settings(tmp_path / "gone", 8765))
    client = client_for(config_dir)
    assert client.post("/library/create", headers={"Origin": "https://evil.example"}).status_code == 403
    assert not (tmp_path / "gone").exists()


def test_create_action_for_existing_library_changes_nothing(config_dir, library):
    make_model(library, "Home/A")
    client = client_for(config_dir, library)
    assert client.post("/library/create", follow_redirects=False).status_code == 303
    assert 'id="model-count">1 model<' in client.get("/").text


# --- the settings file (SET-04, SET-20, SET-21) -------------------------------------------------------------

def test_defaults_when_no_file(config_dir):
    settings = load_settings(config_dir)
    assert settings == Settings(library_root=None, port=DEFAULT_PORT)
    assert DEFAULT_PORT == 8765


def test_roundtrip(config_dir, tmp_path):
    """AC-SET-01 (SET-01, SET-04)."""
    settings = Settings(library_root=tmp_path / "lib", port=9000)
    save_settings(config_dir, settings)
    assert load_settings(config_dir) == settings


def test_file_is_human_readable(config_dir, tmp_path):
    """SET-04."""
    save_settings(config_dir, Settings(library_root=tmp_path, port=DEFAULT_PORT))
    files = list(config_dir.iterdir())
    assert [f.name for f in files] == ["settings.json"]
    assert json.loads(files[0].read_text(encoding="utf-8"))["library_root"] == str(tmp_path)


def test_save_creates_config_dir(tmp_path):
    save_settings(tmp_path / "new" / "dir", Settings(None, DEFAULT_PORT))
    assert (tmp_path / "new" / "dir" / "settings.json").exists()


def test_corrupt_file_raises(config_dir):
    (config_dir / "settings.json").write_text("{broken", encoding="utf-8")
    with pytest.raises(SettingsError):
        load_settings(config_dir)


def test_default_config_dir_uses_platform_location(monkeypatch):
    """SET-04: OS-specific per-user configuration directory."""
    monkeypatch.delenv("THREEDBUTLER_CONFIG_DIR")
    assert default_config_dir() == Path(platformdirs.user_config_dir("3DButler", appauthor=False))


def test_default_config_dir_can_be_overridden(monkeypatch, tmp_path):
    monkeypatch.setenv("THREEDBUTLER_CONFIG_DIR", str(tmp_path / "x"))
    assert default_config_dir() == tmp_path / "x"


def test_old_settings_file_with_slicer_still_loads(config_dir, tmp_path):
    """A slicer path of an early version is ignored. Such a file has no last seen version and counts as having
    seen 1.0.0 (NEW-01)."""
    (config_dir / "settings.json").write_text(json.dumps(
        {"library_root": str(tmp_path), "slicer_path": "/Applications/Creality Print.app", "port": 9000}), encoding="utf-8")
    assert load_settings(config_dir) == Settings(library_root=tmp_path, port=9000, last_seen_version="1.0.0")


def test_saved_file_has_no_slicer(config_dir, tmp_path):
    """The slicer is no longer a setting."""
    save_settings(config_dir, Settings(library_root=tmp_path))
    assert "slicer_path" not in json.loads((config_dir / "settings.json").read_text(encoding="utf-8"))


def test_settings_that_cannot_be_saved(hook_web, config_dir, library, tmp_path, not_writable):
    """AC-SET-02, Q-472."""
    wanted = tmp_path / "new" / "Models"
    answer = hook_web.post("/settings", data={"library_root": str(wanted), "appearance": "dark"})
    assert answer.status_code == 400
    assert "The settings could not be saved: Permission denied" in answer.text
    assert f'value="{wanted}"' in answer.text and 'value="dark" checked' in answer.text
    assert "<h1>Settings</h1>" in answer.text
    assert not (tmp_path / "new").exists()
    assert load_settings(config_dir).library_root == library
    assert [p.name for p in config_dir.iterdir()] == ["settings.json"]


def test_a_folder_that_was_there_stays_if_the_settings_cannot_be_saved(hook_web, tmp_path, not_writable):
    (tmp_path / "other").mkdir()
    assert hook_web.post("/settings", data={"library_root": str(tmp_path / "other")}).status_code == 400
    assert (tmp_path / "other").is_dir()


def test_a_damaged_settings_file(config_dir, library):
    """AC-SET-03, Q-471."""
    make_model(library, "Hook", title="Hook")
    path = config_dir / "settings.json"
    path.write_text(BROKEN, encoding="utf-8")
    hook_web = client_for(config_dir, follow_redirects=False)
    assert hook_web.get("/").headers["location"] == "/settings"
    assert hook_web.get("/setup").headers["location"] == "/settings"
    page = hook_web.get("/settings").text
    assert f"The settings file {path} is damaged." in page and "settings-damaged.json" in page
    assert "line 1" not in page and "column" not in page
    assert hook_web.post("/settings", data={"library_root": str(library)}).status_code == 303
    assert "Hook" in hook_web.get("/").text
    assert (config_dir / "settings-damaged.json").read_text(encoding="utf-8") == BROKEN
    assert json.loads(path.read_text(encoding="utf-8"))["library_root"] == str(library)


def test_a_damaged_settings_file_stays_in_place_if_saving_fails(config_dir, library, not_writable):
    """SET-20: nothing is changed."""
    (config_dir / "settings.json").write_text(BROKEN, encoding="utf-8")
    assert client_for(config_dir, follow_redirects=False).post("/settings", data={"library_root": str(library)}).status_code == 400
    assert [p.name for p in config_dir.iterdir()] == ["settings.json"]
    assert (config_dir / "settings.json").read_text(encoding="utf-8") == BROKEN


def test_a_good_settings_file_is_simply_replaced(hook_web, config_dir, library):
    hook_web.post("/settings", data={"library_root": str(library), "appearance": "dark"})
    assert [p.name for p in config_dir.iterdir()] == ["settings.json"]
