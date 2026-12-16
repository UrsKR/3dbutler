"""Adopting new model folders on a rescan (SPEC-004 ADD-01 to ADD-03, ADD-06, ADD-08; D-10; Q-112).

Which folders are candidates and which can be adopted is decided while reading the library
(library.scan_library); this module only writes the sidecars, when the user rescans.
"""

from dataclasses import dataclass, field
from pathlib import Path

from .linkfiles import is_link_file, read_link_file
from .sidecar import ModelRecord, write_sidecar

LABEL = "auto-adopted"  # D-10, wording by the user


@dataclass
class AdoptionReport:
    """What a rescan adopted (ADD-09) and which folders it could not adopt (ADD-07)."""

    adopted: list[str] = field(default_factory=list)  # model ids
    not_adoptable: int = 0  # nested and too deep candidates (ADD-02)
    failed: list = field(default_factory=list)  # Problem entries of kind ADOPTION_FAILED
    adopted_groups: list[str] = field(default_factory=list)  # group ids (SPEC-014 GRP-11, GRP-25)
    removed_groups: list[str] = field(default_factory=list)  # titles of empty groups removed (GRP-26)

    @property
    def not_adopted(self) -> int:
        return self.not_adoptable + len(self.failed)

    @property
    def anything(self) -> bool:
        """Something to report after a rescan (ADD-09, D-12, GRP-25, GRP-26)."""
        return bool(self.adopted or self.not_adopted or self.adopted_groups or self.removed_groups)


def source_links(directory: Path) -> list[str]:
    """ADD-06: the web addresses of the link files directly in the folder, in name order."""
    links: list[str] = []
    for path in sorted(directory.iterdir(), key=lambda p: p.name.casefold()):
        if path.is_file() and is_link_file(path.name):
            url = read_link_file(path)
            if url and url not in links:
                links.append(url)
    return links


def adopt(directory: Path, label: str) -> ModelRecord:
    """ADD-03: a sidecar with the trimmed folder name as title; nothing else is written. Raises OSError."""
    record = ModelRecord.new(directory.name)
    record.keywords = [label]
    record.source_urls = source_links(directory)
    write_sidecar(directory, record)
    return record
