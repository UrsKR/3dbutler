"""Editing a model's record, except the title (SPEC-006 DET-05, DET-05b; SPEC-002 MOD-04, MOD-09)."""

import hashlib
from pathlib import Path

from .linkfiles import is_web_url
from .sidecar import SIDECAR_NAME, now_iso, read_sidecar, write_sidecar


class ConcurrentChange(Exception):
    """MOD-09: the sidecar changed since the edit form was opened."""


class InvalidSourceLinks(ValueError):
    """DET-05b: entries that are not http(s) addresses."""

    def __init__(self, entries: list[str]):
        self.entries = entries
        names = ", ".join(entries)
        super().__init__(f"Source links must start with http:// or https://. Not accepted: {names}")


def fingerprint(directory: Path) -> str:
    """MOD-09: identifies the exact content of the sidecar file."""
    return hashlib.sha256((directory / SIDECAR_NAME).read_bytes()).hexdigest()


def parse_source_links(text: str) -> list[str]:
    """DET-05b: one link per line; blank lines ignored, duplicates merged."""
    entries = [line.strip() for line in text.splitlines() if line.strip()]
    invalid = [entry for entry in entries if not is_web_url(entry)]
    if invalid:
        raise InvalidSourceLinks(invalid)
    return list(dict.fromkeys(entries))


def _optional(value: str) -> str | None:
    return value.strip() or None


def update_model(directory: Path, expected_fingerprint: str, *, description: str, source_urls: str,
                 original_title: str, creator_name: str, license: str) -> None:
    """Save the editable fields; nothing is written if a check fails."""
    links = parse_source_links(source_urls)
    if fingerprint(directory) != expected_fingerprint:
        raise ConcurrentChange(directory)
    record = read_sidecar(directory)
    record.description = description.strip()
    record.source_urls = links
    record.original_title = _optional(original_title)
    record.creator_name = _optional(creator_name)
    record.license = _optional(license)
    record.updated_at = now_iso()
    write_sidecar(directory, record)
