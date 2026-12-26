"""Editing a model's record, except the title (SPEC-006 DET-05, DET-05b; SPEC-002 MOD-04, MOD-09)."""

import hashlib
import re
from pathlib import Path

from .groups import GROUP_RECORD_NAME, GroupRecord, read_group_record, read_record, write_record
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


def update_model(directory: Path, expected_fingerprint: str, **changes) -> None:
    """Save the editable fields; nothing is written if a check fails. None keeps keywords or part names."""
    write_sidecar(directory, prepare_update(directory, expected_fingerprint, **changes))


def prepare_update(directory: Path, expected_fingerprint: str, *, description: str, source_urls: str,
                   creator_name: str, license: str,
                   keywords: list[str] | None = None, parts: PartChanges | None = None) -> ModelRecord:
    """The record with the changes applied, not written; raises like update_model (title unchanged)."""
    links = parse_source_links(source_urls)
    if fingerprint(directory) != expected_fingerprint:
        raise ConcurrentChange(directory)
    record = read_sidecar(directory)
    record.description = description.strip()
    record.source_urls = links
    record.creator_name = _optional(creator_name)
    record.license = _optional(license)
    if keywords is not None:
        record.keywords = normalize_keywords(keywords)  # KEY-02, KEY-03
    if parts is not None:
        apply_part_changes(record, parts)  # SPEC-027 D-1, D-5; raises before anything is written
    record.updated_at = now_iso()
    return record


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


def prepare_group_update(directory: Path, expected_fingerprint: str, *, description: str,
                         parts: PartChanges | None = None) -> GroupRecord:
    """SPEC-014 GRP-16: the group record with description and part names of its own files changed, not written;
    the title is changed by renaming. Raises ConcurrentChange, InvalidPartNames."""
    if fingerprint(directory, GROUP_RECORD_NAME) != expected_fingerprint:
        raise ConcurrentChange(directory)
    record = read_group_record(directory)
    record.description = description.strip()
    if parts is not None:
        apply_part_changes(record, parts)
    record.updated_at = now_iso()
    return record
