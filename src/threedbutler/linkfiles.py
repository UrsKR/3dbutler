"""Reading source links from link files (ADD-06).

Formats: macOS `.webloc` (property list, XML or binary), Windows `.url`
(INI, section [InternetShortcut]), Linux `.desktop` with `Type=Link`.
"""

import configparser
import plistlib
from pathlib import Path
from urllib.parse import urlparse

LINK_EXTENSIONS = {".webloc", ".url", ".desktop"}


def is_link_file(name: str) -> bool:
    return Path(name).suffix.lower() in LINK_EXTENSIONS


def is_web_url(url: str) -> bool:
    try:
        parsed = urlparse(url.strip())
    except ValueError:  # malformed, e.g. "http://[x" (DET-06)
        return False
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def _ini(text: str) -> configparser.ConfigParser:
    parser = configparser.ConfigParser(interpolation=None, strict=False)
    parser.optionxform = str  # keep key case
    parser.read_string(text)
    return parser


def _read(name: str, data: bytes) -> str | None:
    suffix = Path(name).suffix.lower()
    if suffix == ".webloc":
        url = plistlib.loads(data).get("URL")
    elif suffix == ".url":
        url = _ini(data.decode("utf-8", errors="replace")).get("InternetShortcut", "URL", fallback=None)
    elif suffix == ".desktop":
        entry = _ini(data.decode("utf-8", errors="replace"))
        if entry.get("Desktop Entry", "Type", fallback=None) != "Link":
            return None
        url = entry.get("Desktop Entry", "URL", fallback=None)
    else:
        return None
    return url if isinstance(url, str) else None


def read_link_file(path: Path) -> str | None:
    """Return the http(s) URL stored in a link file, or None."""
    try:
        return link_in(path.name, path.read_bytes()) if is_link_file(path.name) else None
    except OSError:
        return None


def link_in(name: str, data: bytes) -> str | None:
    """The same for the contents of a link file with this name."""
    try:
        url = _read(name, data)
    except (ValueError, plistlib.InvalidFileException, configparser.Error):
        return None
    if url and is_web_url(url):
        return url.strip()
    return None
