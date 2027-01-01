"""Light and dark (specs/areas/guidance.md, APR-01 to APR-05)."""

import json

import pytest
from conftest import client_for, make_model

from threedbutler.settings import Settings, load_settings, save_settings

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"


@pytest.fixture
def themed_client(config_dir, library):
    make_model(library, "Home/Lid rack", id=ID)
    return client_for(config_dir, library)


def theme(page):
    marker = '<html lang="en" data-theme="'
    start = page.text.index(marker) + len(marker)
    return page.text[start:page.text.index('"', start)]


# --- settings file (APR-01, APR-03) -------------------------------------------------------------------------

def test_default_is_follow_system(config_dir):
    """APR-01."""
    assert load_settings(config_dir).appearance == "system"
    assert Settings(None).appearance == "system"


def test_old_file_without_setting(config_dir, tmp_path):
    """AC-DLG-15 (APR-01)."""
    (config_dir / "settings.json").write_text(json.dumps({"library_root": str(tmp_path), "port": 8765}), encoding="utf-8")
    assert load_settings(config_dir).appearance == "system"


def test_a_choice_is_kept_in_the_settings(config_dir, tmp_path):
    """APR-03."""
    save_settings(config_dir, Settings(tmp_path, appearance="dark"))
    assert json.loads((config_dir / "settings.json").read_text(encoding="utf-8"))["appearance"] == "dark"
    assert load_settings(config_dir).appearance == "dark"


def test_unknown_value_falls_back_to_system(config_dir, tmp_path):
    (config_dir / "settings.json").write_text(json.dumps({"library_root": str(tmp_path), "appearance": "purple"}),
                                              encoding="utf-8")
    assert load_settings(config_dir).appearance == "system"


# --- pages (APR-01, APR-03, APR-05) -------------------------------------------------------------------------

def test_pages_carry_the_appearance(themed_client, config_dir, library):
    """APR-03, APR-05: rendered on the server, so there is no flash of the wrong appearance."""
    for path in ("/", f"/models/{ID}", f"/models/{ID}/tidy", "/keywords", "/settings", "/models/new",
                 "/models/import-folder", "/models/unknown"):
        assert theme(themed_client.get(path)) == "system", path
    save_settings(config_dir, Settings(library, appearance="dark"))
    for path in ("/", f"/models/{ID}", "/settings", "/models/unknown"):
        assert theme(themed_client.get(path)) == "dark", path


def test_settings_offer_three_choices(themed_client):
    """APR-01."""
    page = themed_client.get("/settings").text
    for value, label in (("light", "Light"), ("dark", "Dark"), ("system", "Follow system")):
        assert f'name="appearance" value="{value}"' in page and label in page
    assert 'value="system" checked' in page


def test_saving_the_choice(themed_client, config_dir, library):
    """AC-DLG-16 (APR-01, APR-03)."""
    response = themed_client.post("/settings", data={"library_root": str(library), "appearance": "dark"}, follow_redirects=False)
    assert response.status_code == 303
    assert load_settings(config_dir).appearance == "dark"
    assert theme(themed_client.get("/")) == "dark"
    assert 'value="dark" checked' in themed_client.get("/settings").text


def test_unknown_choice_is_refused(themed_client, config_dir, library):
    response = themed_client.post("/settings", data={"library_root": str(library), "appearance": "purple"})
    assert response.status_code == 400
    assert load_settings(config_dir).appearance == "system"


def test_saving_without_the_field_keeps_the_choice(themed_client, config_dir, library):
    """The first-start form has no appearance field (APR-01); saving it keeps the stored choice."""
    save_settings(config_dir, Settings(library, appearance="light"))
    themed_client.post("/settings", data={"library_root": str(library)})
    assert load_settings(config_dir).appearance == "light"


def test_first_start_follows_the_system(config_dir):
    """APR-01: no choice on the first-start page."""
    page = client_for(config_dir).get("/setup")
    assert 'name="appearance"' not in page.text
    assert theme(page) == "system"


def test_unreadable_settings_still_render(config_dir):
    (config_dir / "settings.json").write_text("{broken", encoding="utf-8")
    page = client_for(config_dir).get("/settings")
    assert theme(page) == "system"
