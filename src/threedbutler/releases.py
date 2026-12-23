"""What's new (SPEC-055): the versions and their changes, read from the metainfo file in this package
(Q-265), which Linux software centres show as well."""

import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

METAINFO = Path(__file__).with_name("io.github.urskr.threedbutler-app.metainfo.xml")


@dataclass(frozen=True)
class Release:
    version: str
    date: str
    paragraphs: list[str] = field(default_factory=list)
    items: list[str] = field(default_factory=list)


def _text(element: ET.Element) -> str:
    return " ".join("".join(element.itertext()).split())


@cache
def load_releases() -> tuple[Release, ...]:
    """All releases, newest first, as listed in the metainfo file (NEW-03, NEW-06)."""
    releases = []
    for element in ET.parse(METAINFO).getroot().iter("release"):
        description = element.find("description")
        paragraphs = [_text(p) for p in description.iter("p")] if description is not None else []
        items = [_text(li) for li in description.iter("li")] if description is not None else []
        releases.append(Release(element.get("version"), element.get("date"), paragraphs, items))
    return tuple(releases)


def _key(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


def is_newer(version: str, than: str) -> bool:
    return _key(version) > _key(than)


def releases_since(last_seen: str, current: str) -> list[Release]:
    """NEW-04: the releases after last_seen up to the running version, newest first."""
    return [r for r in load_releases() if is_newer(r.version, last_seen) and not is_newer(r.version, current)]
