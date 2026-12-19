"""FIL-02, LIB-18: classification of files."""

import pytest

from threedbutler.filetypes import FileCategory, classify, is_ignored, is_model_file


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("a.FCStd", FileCategory.CAD),
        ("a.fcstd", FileCategory.CAD),
        ("b.3MF", FileCategory.PRINTABLE),
        ("c.stl", FileCategory.PRINTABLE),
        ("C.STL", FileCategory.PRINTABLE),
        ("d.pdf", FileCategory.OTHER),
        ("e.obj", FileCategory.PRINTABLE),  # SPEC-020 OBJ-01
        ("f.webloc", FileCategory.OTHER),
        ("README", FileCategory.OTHER),
    ],
)
def test_classify(name, expected):
    """FIL-02 AC-1."""
    assert classify(name) is expected


def test_is_model_file():
    assert is_model_file("x.stl")
    assert is_model_file("x.FCStd")
    assert not is_model_file("x.pdf")


@pytest.mark.parametrize("name", [".DS_Store", ".hidden", "Thumbs.db", "desktop.ini", "._x.stl"])
def test_hidden_and_os_files_are_ignored(name):
    """LIB-18."""
    assert is_ignored(name)


@pytest.mark.parametrize("name", ["x.stl", "README.txt", "3dbutler.json"])
def test_normal_files_are_not_ignored(name):
    assert not is_ignored(name)
