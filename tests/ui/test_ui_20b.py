"""Step 20b in a real browser: files in sub-folders of a model (SPEC-059 AC-1, AC-4, AC-8)."""

import pytest
from browser import shot
from conftest import make_model
from meshes import binary_stl
from playwright.sync_api import expect

from threedbutler.sidecar import read_sidecar

pytestmark = pytest.mark.ui
ID = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e22"


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    folder = make_model(library, "Minis/Knight", id=ID, files=())
    for name in ("knight.stl", "STL/sword.stl", "STL/shield.stl", "Supported/Large/knight.stl"):
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        binary_stl(folder / name)
    return serve(library), folder


def test_rescan_show_and_edit(page, live):
    base, folder = live
    page.goto(base)
    page.get_by_role("button", name="Rescan library").click()
    expect(page.get_by_text("1 model gained the files of its sub-folders: Knight.")).to_be_visible()
    shot(page, "rescan")

    page.goto(f"{base}/models/{ID}")
    row = page.get_by_role("row").filter(has=page.get_by_title("Supported/Large/knight.stl", exact=True))
    expect(row).to_contain_text("Supported / Large")
    with page.expect_response(lambda r: r.url.endswith("/files/Supported/Large/knight.stl")) as response:
        page.goto(f"{base}/models/{ID}?preview=Supported/Large/knight.stl")
    assert response.value.ok
    expect(page.locator("canvas").first).to_be_visible()
    shot(page, "details")

    page.goto(f"{base}/models/{ID}/edit")
    expect(page.get_by_text("Files in sub-folders keep their names.")).to_be_visible()
    fields = page.locator('tr[data-file*="/"] input[name="part_name"]')
    expect(fields).to_have_count(3)
    for i in range(3):  # two of them share "STL"; that is allowed
        expect(fields.nth(i)).not_to_have_attribute("aria-invalid", "true")
    shot(page, "edit")
    page.locator('tr[data-file="STL/sword.stl"] input[name="part_name"]').fill("Sword")
    page.get_by_role("button", name="Save").first.click()
    page.wait_for_url(lambda url: not url.endswith("/edit"))
    assert read_sidecar(folder).file_info["STL/sword.stl"]["part_name"] == "Sword"
    assert (folder / "STL" / "sword.stl").is_file()
