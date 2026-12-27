"""The sidecar file `3dbutler.json` (LIB-04, SPEC-002)."""

import json
import os
import re
import tempfile
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import ClassVar, Self

SIDECAR_NAME = "3dbutler.json"
SCHEMA_VERSION = 1


class SidecarError(Exception):
    """A sidecar file cannot be read."""


_TEXT_LISTS = ("keywords", "source_urls")


def normalize_keywords(keywords: list[str]) -> list[str]:
    """KEY-02, KEY-03: a comma separates keywords; trimmed, whitespace collapsed, none twice (case ignored)."""
    result: dict[str, str] = {}
    for keyword in ",".join(keywords).split(","):
        cleaned = re.sub(r"\s+", " ", keyword).strip()
        if cleaned:
            result.setdefault(cleaned.casefold(), cleaned)
    return list(result.values())


def known_fields(data: dict, names: tuple[str, ...], strict: bool = True) -> dict:
    """The fields of a model's or group's record that this version knows, without the empty ones (null). A field that
    holds something else than it should, e.g. after a change by hand, makes the record unreadable (MOD-11), unless strict is off."""
    known = {name: data[name] for name in names if data.get(name) is not None}
    for name, value in known.items() if strict else ():
        if name in _TEXT_LISTS:
            fits, wanted = isinstance(value, list) and all(isinstance(v, str) for v in value), "a list of texts"
        elif name == "file_info":
            fits, wanted = isinstance(value, dict), "an object with an entry per file"
        else:
            fits, wanted = isinstance(value, str), "a text"
        if not fits:
            raise SidecarError(f"the field {name} is not {wanted}")
    return known


def now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


class Record:
    """What the records of models and groups have in common; both are dataclasses with the fields named in KNOWN."""

    KNOWN: ClassVar[tuple[str, ...]]  # everything else is preserved untouched (MOD-07, GRP-09)
    NOUN: ClassVar[str]

    @classmethod
    def new(cls, title: str) -> Self:
        title = title.strip()
        if not title:
            raise ValueError(f"A {cls.NOUN} needs a title.")
        timestamp = now_iso()
        return cls(id=str(uuid.uuid4()), title=title, created_at=timestamp, updated_at=timestamp)

    def to_dict(self) -> dict:
        data = {"schema_version": SCHEMA_VERSION}
        data.update({name: getattr(self, name) for name in self.KNOWN})
        data.update(self.extra)
        return data

    @classmethod
    def from_dict(cls, data: dict, strict: bool = True) -> Self:
        version = data.get("schema_version", 1)
        if not isinstance(version, int) or version > SCHEMA_VERSION:
            raise SidecarError(f"written by a newer 3D Butler (schema version {version})")
        if not isinstance(data.get("id"), str) or not data["id"]:
            raise SidecarError("missing id")
        if not isinstance(data.get("title"), str) or not data["title"].strip():
            raise SidecarError("missing title")
        known = known_fields(data, cls.KNOWN, strict)
        if strict and "keywords" in known:
            known["keywords"] = normalize_keywords(known["keywords"])  # KEY-03: also those typed by hand (Q-422)
        extra = {k: v for k, v in data.items() if k not in cls.KNOWN and k != "schema_version"}
        try:
            return cls(**known, extra=extra)
        except TypeError as error:
            raise SidecarError(str(error)) from error

    @classmethod
    def read(cls, path: Path, strict: bool = True) -> Self:
        """strict=False only for records from outside, whose wrong values the caller leaves out (SPEC-050 CLN-17)."""
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
            raise SidecarError(f"{path}: {error}") from error
        if not isinstance(data, dict):
            raise SidecarError(f"{path}: not a JSON object")
        return cls.from_dict(data, strict)


@dataclass
class ModelRecord(Record):
    # Without original_title, dropped on 2026-12-15 (Q-104), and metadata_fetched_at, dropped on 2026-12-17
    # (SPEC-002 MOD-10, Q-137).
    KNOWN = ("id", "title", "description", "keywords", "source_urls", "creator_name",
             "license", "preview_file", "file_info", "created_at", "updated_at")
    NOUN = "model"

    id: str
    title: str
    description: str = ""
    keywords: list[str] = field(default_factory=list)
    source_urls: list[str] = field(default_factory=list)
    creator_name: str | None = None
    license: str | None = None
    preview_file: str | None = None
    file_info: dict[str, dict] = field(default_factory=dict)
    created_at: str = ""
    updated_at: str = ""
    extra: dict = field(default_factory=dict)


def read_sidecar(directory: Path, strict: bool = True) -> ModelRecord:
    return ModelRecord.read(directory / SIDECAR_NAME, strict)


def write_sidecar(directory: Path, record: ModelRecord) -> None:
    write_json(directory, SIDECAR_NAME, record.to_dict())


def write_json(directory: Path, name: str, data: dict) -> None:
    """Write atomically: temporary file in the same directory, then rename (MOD-05)."""
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    handle, temp_name = tempfile.mkstemp(prefix=".3dbutler-", suffix=".tmp", dir=directory)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, directory / name)
    except BaseException:
        Path(temp_name).unlink(missing_ok=True)
        raise
