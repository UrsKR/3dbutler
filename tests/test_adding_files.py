"""Adding files to a model or group (specs/areas/file-types.md, FIL-05, FIL-05a)."""

import html
import shutil
from pathlib import Path

import pytest
from conftest import (
    STL_BYTES,
    client_for,
    make_group,
    make_model,
    sidecar,
    snapshot,
)

from threedbutler.files import add_files
from threedbutler.importer import UploadedFile

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
HOOK = "7a1d2c3e-13ab-4c0d-9e2f-3a1b0c9d8e21"
KIT = "7a1d2c3e-13ab-4c0d-9e2f-3a1b0c9d8e22"


def uploads(tmp_path, *names):
    result = []
    for name in names:
        source = tmp_path / "upload" / Path(name.replace(":", "_")).name  # ":" is not allowed on Windows
        source.parent.mkdir(exist_ok=True)
        source.write_bytes(b"new " + name.encode())
        result.append(UploadedFile(name, source.open("rb")))
    return result


@pytest.fixture
def model(library):
    return make_model(library, "Home/Lid rack", id=ID, files=("lid.stl", "info.pdf", "setup.command"))


@pytest.fixture
def rack_client(config_dir, library, model, opener):
    return client_for(config_dir, library, opener=opener)


def everything(root):
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*"))


# --- copying the files --------------------------------------------------------------------------------------

def test_add_files(library, tmp_path):
    """FIL-05 AC-TYP-08."""
    model = make_model(library, "A", files=("a.stl",))
    added = add_files(model, uploads(tmp_path, "b.3mf", "info.pdf"))
    assert added == ["b.3mf", "info.pdf"]
    assert (model / "b.3mf").read_bytes() == b"new b.3mf"


def test_add_never_overwrites(library, tmp_path):
    """FIL-05a AC-TYP-08; the sidecar is protected too, and a file of 3D Butler is not added (Q-427)."""
    model = make_model(library, "A", files=("clip.stl",))
    sidecar = (model / "3dbutler.json").read_bytes()
    added = add_files(model, uploads(tmp_path, "CLIP.stl", "3dbutler.json"))
    assert added == ["CLIP (2).stl"]
    assert (model / "clip.stl").read_bytes() == STL_BYTES
    assert (model / "3dbutler.json").read_bytes() == sidecar


def test_add_sanitizes_and_skips_hidden(library, tmp_path):
    model = make_model(library, "A")
    added = add_files(model, uploads(tmp_path, "a:b.stl", ".DS_Store") + [UploadedFile("../../evil.stl", (tmp_path / "upload" / "a_b.stl").open("rb"))])
    assert added == ["a-b.stl", "evil.stl"]
    assert not (library / "evil.stl").exists()


def test_add_failure_leaves_nothing(library, tmp_path, monkeypatch):
    """FIL-05a: if copying fails, none of the files of that action remain."""
    from threedbutler import files as files_module
    model = make_model(library, "A")
    before = snapshot(model)
    real_copy = files_module.shutil.copyfileobj
    calls = []

    def failing(*args, **kwargs):
        calls.append(1)
        if len(calls) == 2:
            raise OSError("disk full")
        return real_copy(*args, **kwargs)

    monkeypatch.setattr(files_module.shutil, "copyfileobj", failing)
    with pytest.raises(OSError):
        add_files(model, uploads(tmp_path, "b.stl", "c.stl"))
    assert snapshot(model) == before


def test_add_does_not_read_link_files(library, tmp_path):
    """FIL-05a: the record is not changed by adding files."""
    model = make_model(library, "A")
    before = (model / "3dbutler.json").read_bytes()
    add_files(model, uploads(tmp_path, "Printables.url"))
    assert (model / "3dbutler.json").read_bytes() == before


# --- on the page --------------------------------------------------------------------------------------------

def test_add_files_via_page(rack_client, model):
    """FIL-05 AC-TYP-08, TRS-01."""
    response = rack_client.post(f"/models/{ID}/files", files=[("files", ("lid.stl", b"other")), ("files", ("notes.txt", b"x"))],
                           follow_redirects=False)
    assert response.status_code == 303
    assert (model / "lid (2).stl").read_bytes() == b"other"
    page = rack_client.get(f"/models/{ID}").text
    assert "lid (2).stl" in page and "notes.txt" in page


def test_the_page_says_why_adding_failed(rack_client, model, monkeypatch):
    """AC-TYP-09: nothing is added if the second file fails."""
    before, copy, calls = snapshot(model), shutil.copyfileobj, []

    def failing(*args, **kwargs):
        calls.append(args)
        if len(calls) == 2:
            raise OSError(28, "No space left on device")
        return copy(*args, **kwargs)

    monkeypatch.setattr(shutil, "copyfileobj", failing)
    answer = rack_client.post(f"/models/{ID}/files", files=[("files", ("b.stl", b"b")), ("files", ("c.stl", b"c"))])
    assert answer.status_code == 500 and "The files could not be added: No space left on device" in answer.text
    assert snapshot(model) == before


def test_add_without_files(rack_client, model):
    before = snapshot(model)
    assert rack_client.post(f"/models/{ID}/files", data={}).status_code == 400
    assert snapshot(model) == before


# --- files that are left out (Q-409) ------------------------------------------------------------------------

@pytest.mark.parametrize(("names", "text"), [
    ((".notes",), "Not added, because it is a hidden or system file: .notes"),
    (("new.stl", ".notes", "Thumbs.db"), "Not added, because they are hidden or system files: .notes, Thumbs.db"),
])
@pytest.mark.parametrize("kind", ["models", "groups"])
def test_left_out_files_are_named(client, library, names, text, kind):
    """AC-TYP-15."""
    make_model(library, "Hook", id=HOOK)
    kit = make_group(library, "Home/Kit", KIT)
    make_model(library, "Home/Kit/Part")
    client.post("/rescan", data={"next": "/"})
    address = f"/{kind}/{HOOK if kind == 'models' else KIT}"
    page = client.post(f"{address}/files", files=[("files", (n, STL_BYTES)) for n in names])
    assert page.status_code == 200 and text in page.text
    folder = library / "Hook" if kind == "models" else kit
    assert (folder / "new.stl").exists() == ("new.stl" in names) and not (folder / ".notes").exists()
    assert "Not added" not in client.get(f"{address}/edit").text


def test_nothing_left_out(client, library):
    """AC-TYP-15."""
    make_model(library, "Hook", id=HOOK)
    client.post("/rescan", data={"next": "/"})
    assert "Not added" not in client.post(f"/models/{HOOK}/files", files=[("files", ("new.stl", STL_BYTES))]).text


def test_add_files_leaves_out_files_of_3d_butler(web, library):
    """AC-TYP-15, FIL-05a."""
    folder = make_model(library, "Clip", files=("clip.stl",))
    before = (folder / "3dbutler.json").read_bytes()
    address = f"/models/{sidecar(folder)['id']}"
    answer = web.post(f"{address}/files", files=[("files", (name, STL_BYTES)) for name in (
        "new.stl", "3dbutler.json", "3dbutler-group.json", "3dbutler-ignore.json")])
    assert answer.status_code == 303
    page = html.unescape(web.get(answer.headers["location"]).text)
    assert "Not added, because they are files of 3D Butler itself: " \
           "3dbutler.json, 3dbutler-group.json, 3dbutler-ignore.json" in page
    assert everything(folder) == ["3dbutler.json", "clip.stl", "new.stl"]
    assert (folder / "3dbutler.json").read_bytes() == before
