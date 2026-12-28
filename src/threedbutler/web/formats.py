"""How sizes, times and numbers of cards are written on the pages, and the addresses of the static files."""

import hashlib
from datetime import datetime
from pathlib import Path

from ..text import plural

WEB_DIR = Path(__file__).parent
_STATIC_VERSIONS: dict[tuple[str, int], str] = {}


def filesize(size: int) -> str:
    if size < 1024:
        return plural(size, "byte")  # NFR-11
    for unit in ("KB", "MB", "GB"):
        size /= 1024
        if size < 1024 or unit == "GB":
            return f"{size:.1f} {unit}"
    return f"{size:.1f} GB"


def timestamp(value) -> str:
    """ISO timestamp or datetime in local time, e.g. "2026-01-02 09:30"; unknown text unchanged."""
    if not value:
        return ""
    try:
        moment = value if isinstance(value, datetime) else datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return str(value)
    return moment.astimezone().strftime("%Y-%m-%d %H:%M")


def day(value) -> str:
    """The day of a timestamp in local time; unknown text unchanged (Q-447)."""
    shown = timestamp(value)
    return shown if shown == value else shown[:10]


def static_url(path: str) -> str:
    """NFR-12: the address of a static file changes with its content, so browsers never keep an old copy."""
    file = WEB_DIR / "static" / path
    try:
        stamp = file.stat().st_mtime_ns
    except OSError:
        return f"/static/{path}"
    key = (path, stamp)
    if key not in _STATIC_VERSIONS:
        _STATIC_VERSIONS[key] = hashlib.sha256(file.read_bytes()).hexdigest()[:12]
    return f"/static/{path}?v={_STATIC_VERSIONS[key]}"


def card_count(entries) -> str:
    """Q-130: the result count names models and groups."""
    groups = sum(1 for e in entries if e.is_group)
    return number_of(len(entries) - groups, groups)


def number_of(models: int, groups: int) -> str:
    if not groups:
        return plural(models, "model")
    return plural(groups, "group") if not models else f"{plural(models, 'model')} and {plural(groups, 'group')}"
