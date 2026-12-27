"""Dialogs, appearance, guidance (specs/areas/guidance.md): the corrections of version 1.4.9 (Q-466 to Q-468)."""


import pytest
from conftest import client_for, make_group, make_model

SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8ec1"
GONE = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8ec9"


@pytest.mark.parametrize("address", [f"/groups/{GONE}", f"/models/{GONE}", f"/models/{GONE}/edit", "/sort?at=nope", "/abc",
                                     "/keywords/abc"])
def test_an_address_that_leads_nowhere(web, address):
    """AC-DLG-31."""
    answer = web.get(address)
    assert answer.status_code == 404
    assert 'This page does not exist (any more). <a href="/">Back to the overview</a>' in answer.text
    assert "<footer>" in answer.text


def test_an_unknown_address_before_the_first_start(config_dir):
    answer = client_for(config_dir).get("/abc")
    assert answer.status_code == 404 and "This page does not exist (any more)." in answer.text


def test_what_is_no_page_stays_a_plain_answer(web):
    for address in ("/api/abc", "/static/abc.js"):
        assert web.get(address).status_code == 404 and "<footer>" not in web.get(address).text


def test_the_box_of_a_group(web, library):
    make_model(library, "Shelf/Hook")
    make_group(library, "Shelf", SHELF)
    assert "adds a new model or a folder. To add" in web.get(f"/groups/{SHELF}").text
