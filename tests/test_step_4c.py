"""The "Add" menu in the overview's top bar (OVR-17)."""


def test_import_menu_on_the_overview(client):
    """OVR-17: one "Add" button with two entries."""
    page = client.get("/").text
    assert '<summary class="button primary">Add</summary>' in page
    menu = page[page.index('<summary class="button primary">Add</summary>'):]
    menu = menu[:menu.index("</details>")]
    assert 'href="/models/new"' in menu and ">Add model<" in menu
    assert 'href="/models/import-folder"' in menu and ">Add folder<" in menu
    assert "Bulk import" not in page
