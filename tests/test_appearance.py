"""Step 2f+: appearance (SPEC-032 APP-01 to APP-07)."""

import json

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler.settings import Settings, load_settings, save_settings
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"


# --- settings file (APP-02, APP-04) -----------------------------------------------------------

def test_default_is_follow_system(config_dir):
    """APP-02."""
    assert load_settings(config_dir).appearance == "system"
    assert Settings(None).appearance == "system"


def test_old_file_without_setting(config_dir, tmp_path):
    """APP-02 AC-2."""
    (config_dir / "settings.json").write_text(json.dumps({"library_root": str(tmp_path), "port": 8765}), encoding="utf-8")
    assert load_settings(config_dir).appearance == "system"


def test_roundtrip(config_dir, tmp_path):
    """APP-04."""
    save_settings(config_dir, Settings(tmp_path, appearance="dark"))
    assert json.loads((config_dir / "settings.json").read_text(encoding="utf-8"))["appearance"] == "dark"
    assert load_settings(config_dir).appearance == "dark"


def test_unknown_value_falls_back_to_system(config_dir, tmp_path):
    (config_dir / "settings.json").write_text(json.dumps({"library_root": str(tmp_path), "appearance": "purple"}),
                                              encoding="utf-8")
    assert load_settings(config_dir).appearance == "system"


# --- pages (APP-01, APP-06, APP-07) -------------------------------------------------------------

@pytest.fixture
def client(config_dir, library):
    make_model(library, "Home/Lid holder", id=ID)
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir), base_url=BASE)


def theme(page):
    marker = '<html lang="en" data-theme="'
    start = page.text.index(marker) + len(marker)
    return page.text[start:page.text.index('"', start)]


def test_pages_carry_the_appearance(client, config_dir, library):
    """APP-06: rendered on the server, so there is no flash of the wrong appearance."""
    for path in ("/", f"/models/{ID}", f"/models/{ID}/edit", "/keywords", "/settings", "/models/new",
                 "/models/import-folder", "/models/unknown"):
        assert theme(client.get(path)) == "system", path
    save_settings(config_dir, Settings(library, appearance="dark"))
    for path in ("/", f"/models/{ID}", "/settings", "/models/unknown"):
        assert theme(client.get(path)) == "dark", path


def test_settings_offer_three_choices(client):
    """APP-01."""
    page = client.get("/settings").text
    for value, label in (("light", "Light"), ("dark", "Dark"), ("system", "Follow system")):
        assert f'name="appearance" value="{value}"' in page and label in page
    assert 'value="system" checked' in page


def test_saving_the_choice(client, config_dir, library):
    """APP-01, APP-04 AC-1."""
    response = client.post("/settings", data={"library_root": str(library), "appearance": "dark"}, follow_redirects=False)
    assert response.status_code == 303
    assert load_settings(config_dir).appearance == "dark"
    assert theme(client.get("/")) == "dark"
    assert 'value="dark" checked' in client.get("/settings").text


def test_unknown_choice_is_refused(client, config_dir, library):
    response = client.post("/settings", data={"library_root": str(library), "appearance": "purple"})
    assert response.status_code == 400
    assert load_settings(config_dir).appearance == "system"


def test_saving_without_the_field_keeps_the_choice(client, config_dir, library):
    """The first-start form has no appearance field (APP-07); saving it keeps the stored choice."""
    save_settings(config_dir, Settings(library, appearance="light"))
    client.post("/settings", data={"library_root": str(library)})
    assert load_settings(config_dir).appearance == "light"


def test_first_start_follows_the_system(config_dir):
    """APP-07: no choice on the first-start page."""
    page = TestClient(create_app(config_dir), base_url=BASE).get("/setup")
    assert 'name="appearance"' not in page.text
    assert theme(page) == "system"


def test_unreadable_settings_still_render(config_dir):
    (config_dir / "settings.json").write_text("{broken", encoding="utf-8")
    page = TestClient(create_app(config_dir), base_url=BASE).get("/settings")
    assert theme(page) == "system"
