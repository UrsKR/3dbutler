"""ADD-06: reading source links from link files (.webloc, .url, .desktop)."""

import plistlib

import pytest

from threedbutler.linkfiles import is_link_file, read_link_file

URL = "https://www.printables.com/model/328841-stand-for-flyers-10x15cm"


def test_webloc_xml(tmp_path):
    path = tmp_path / "Stand - Printables.com.webloc"
    path.write_bytes(plistlib.dumps({"URL": URL}, fmt=plistlib.FMT_XML))
    assert read_link_file(path) == URL


def test_webloc_binary(tmp_path):
    path = tmp_path / "a.webloc"
    path.write_bytes(plistlib.dumps({"URL": URL}, fmt=plistlib.FMT_BINARY))
    assert read_link_file(path) == URL


def test_windows_url_file(tmp_path):
    path = tmp_path / "a.url"
    path.write_text(f"[InternetShortcut]\r\nURL={URL}\r\n", encoding="utf-8")
    assert read_link_file(path) == URL


def test_linux_desktop_link(tmp_path):
    path = tmp_path / "a.desktop"
    path.write_text(f"[Desktop Entry]\nType=Link\nName=Stand\nURL={URL}\n", encoding="utf-8")
    assert read_link_file(path) == URL


def test_desktop_application_entry_is_not_a_link(tmp_path):
    path = tmp_path / "a.desktop"
    path.write_text("[Desktop Entry]\nType=Application\nExec=foo\n", encoding="utf-8")
    assert read_link_file(path) is None


@pytest.mark.parametrize("url", ["file:///etc/passwd", "javascript:alert(1)", "not a url"])
def test_only_http_links_are_accepted(tmp_path, url):
    path = tmp_path / "a.url"
    path.write_text(f"[InternetShortcut]\nURL={url}\n", encoding="utf-8")
    assert read_link_file(path) is None


def test_broken_file_returns_none(tmp_path):
    path = tmp_path / "a.webloc"
    path.write_bytes(b"\x00\x01garbage")
    assert read_link_file(path) is None


@pytest.mark.parametrize(("name", "expected"), [("a.webloc", True), ("a.URL", True), ("a.desktop", True), ("a.stl", False)])
def test_is_link_file(name, expected):
    assert is_link_file(name) is expected
