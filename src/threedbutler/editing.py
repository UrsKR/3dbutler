"""Editing the record of a model or group, except the title (SPEC-006 DET-05, DET-05b; SPEC-002 MOD-04, MOD-09;
SPEC-063)."""

import hashlib
import re
from pathlib import Path

from .groups import GROUP_RECORD_NAME, read_record, write_record
from .linkfiles import is_web_url
from .parts import PartChanges, apply_part_changes
from .sidecar import SIDECAR_NAME, ModelRecord, now_iso, read_sidecar, write_sidecar

# SPEC-063 INE-01: the fields edited in place
MODEL_FIELDS = ("title", "creator_name", "license", "source_urls", "description")
GROUP_FIELDS = ("title", "description")  # the title is changed by renaming (INE-08)


class ConcurrentChange(Exception):
    """MOD-09: the sidecar changed since the edit form was opened."""


class InvalidSourceLinks(ValueError):
    """DET-05b: entries that are not http(s) addresses."""

    def __init__(self, entries: list[str]):
        self.entries = entries
        names = ", ".join(entries)
        super().__init__(f"Source links must start with http:// or https://. Not accepted: {names}")


def normalize_keywords(keywords: list[str]) -> list[str]:
    """KEY-02, KEY-03: trim, collapse whitespace, no case-insensitive duplicates."""
    result: list[str] = []
    seen: set[str] = set()
    for keyword in keywords:
        cleaned = re.sub(r"\s+", " ", keyword).strip()
        if cleaned and cleaned.casefold() not in seen:
            seen.add(cleaned.casefold())
            result.append(cleaned)
    return result


def fingerprint(directory: Path, name: str = SIDECAR_NAME) -> str:
    """MOD-09: identifies the exact content of the sidecar file (or of a group record, name)."""
    return hashlib.sha256((directory / name).read_bytes()).hexdigest()


def parse_source_links(text: str) -> list[str]:
    """DET-05b: one link per line; blank lines ignored, duplicates merged."""
    entries = [line.strip() for line in text.splitlines() if line.strip()]
    invalid = [entry for entry in entries if not is_web_url(entry)]
    if invalid:
        raise InvalidSourceLinks(invalid)
    return list(dict.fromkeys(entries))


def _optional(value: str) -> str | None:
    return value.strip() or None


def change_part_names(directory: Path, expected_fingerprint: str, changes: PartChanges) -> None:
    """SPEC-063 INE-09, SPEC-027 D-1, D-5: save the part names of a model or of a group's own files; nothing else
    changes. Raises InvalidPartNames and ConcurrentChange (MOD-09) before anything is written."""
    if fingerprint(directory, _record_name(directory)) != expected_fingerprint:
        raise ConcurrentChange(directory)
    record = read_record(directory)
    apply_part_changes(record, changes)
    record.updated_at = now_iso()
    write_record(directory, record)


def change_keywords(directory: Path, expected_fingerprint: str, *, add: list[str] = (), remove: str = "",
                    known: list[str] = ()) -> ModelRecord:
    """SPEC-051 KWO-02: add keywords to a model and remove one, saved at once; nothing else changes.
    Raises ConcurrentChange when the sidecar changed since expected_fingerprint (MOD-09)."""
    from .keywords import apply_spellings  # here, because keywords imports this module

    if fingerprint(directory) != expected_fingerprint:
        raise ConcurrentChange(directory)
    record = read_sidecar(directory)
    gone = re.sub(r"\s+", " ", remove).strip().casefold()
    kept = [k for k in record.keywords if k.casefold() != gone] if gone else list(record.keywords)
    keywords = apply_spellings([*kept, *add], list(known))
    if keywords != record.keywords:
        record.keywords = keywords
        record.updated_at = now_iso()
        write_sidecar(directory, record)
    return record


def _record_name(directory: Path) -> str:
    return GROUP_RECORD_NAME if (directory / GROUP_RECORD_NAME).exists() else SIDECAR_NAME


def read_field(directory: Path, field: str) -> tuple[str, str]:
    """SPEC-063 INE-07: the stored value as text (one source link per line) and the version it belongs to."""
    stamp = fingerprint(directory, _record_name(directory))
    value = getattr(read_record(directory), field)
    return "\n".join(value) if isinstance(value, list) else value or "", stamp


def change_field(directory: Path, expected_fingerprint: str, field: str, text: str) -> None:
    """SPEC-063 INE-06, INE-07: save one field of a model or group; nothing else changes. Raises
    InvalidSourceLinks and, when the record changed since expected_fingerprint, ConcurrentChange (MOD-09)."""
    if field == "source_urls":
        value = parse_source_links(text)
    else:
        value = text.strip() if field == "description" else _optional(text)
    if fingerprint(directory, _record_name(directory)) != expected_fingerprint:
        raise ConcurrentChange(directory)
    record = read_record(directory)
    if value != getattr(record, field):
        setattr(record, field, value)
        record.updated_at = now_iso()
        write_record(directory, record)
