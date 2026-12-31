"""Offline metadata and source-link extraction from local model files and folder names.

Reads `.3mf` XML metadata, URLs in text/source files (`.scad`, `.txt`, `.md`), Thingiverse folder-name
patterns, and Windows `Zone.Identifier` streams. Never makes network requests and never overwrites
existing user-entered fields.
"""

import configparser
import html
import re
import sys
import zipfile
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

from .filetypes import IMAGE_TYPES
from .linkfiles import is_web_url
from .sidecar import ModelRecord, now_iso, read_sidecar, write_sidecar
from .text import one_line, plural

MAX_3MF_HEAD = 256 * 1024  # stop before large mesh XML in 3D/3dmodel.model
MAX_3MF_IMAGE = 5 * 1024 * 1024
MAX_TEXT_BYTES = 64 * 1024
_PLATE_IMAGE = re.compile(r"^metadata/plate_\d+\.(?:png|webp|jpe?g)$", re.IGNORECASE)
TEXT_EXTENSIONS = {".scad", ".txt", ".md"}
PLATFORM_HOSTS = (
    "makerworld.com",
    "printables.com",
    "printables.org",
    "thingiverse.com",
    "cults3d.com",
    "thangs.com",
    "myminifactory.com",
    "github.com",
    "gitlab.com",
)

_METADATA_TAG = re.compile(r'<metadata\s+name="([^"]+)"[^>]*>(.*?)</metadata>', re.DOTALL)
_BLOCK_BREAK = re.compile(r"</(?:p|div|li|h[1-6]|tr)\s*>|<br\s*/?>", re.IGNORECASE)
_HTML_TAG = re.compile(r"<[^>]+>")
_URL_RE = re.compile(r"https?://[^\s<>\"'`\[\]()]+")
_TRAILING_PUNCT = ".,;:)>\"]'"
_THINGIVERSE_FOLDER = re.compile(r"^.+?\s+-\s+(\d{5,8})$")
_EMPTY_PLACEHOLDERS = {"[]", '""', "null", "none"}
_USUAL_PORTS = {None, 80, 443}


def _link_key(url: str) -> tuple | None:
    """Canonical key for URL deduplication (matching `known_models.link_key` without circular import)."""
    url = url.strip()
    if not is_web_url(url):
        return None
    try:
        parts = urlsplit(url)
        host, port = (parts.hostname or "").removeprefix("www."), parts.port
    except ValueError:
        return None
    return host, None if port in _USUAL_PORTS else port, parts.path.rstrip("/"), parts.query


@dataclass
class ExtractedMetadata:
    """Metadata and source links discovered offline from files or folder names."""

    creator_name: str | None = None
    license: str | None = None
    description: str = ""
    source_urls: list[str] = field(default_factory=list)

    def is_empty(self) -> bool:
        return not (self.creator_name or self.license or self.description or self.source_urls)


@dataclass
class MetadataDiff:
    """Fields that would be newly filled into a ModelRecord (never overwriting existing values)."""

    creator_name: str | None = None
    license: str | None = None
    description: str | None = None
    added_urls: list[str] = field(default_factory=list)

    def is_empty(self) -> bool:
        return not (self.creator_name or self.license or self.description or self.added_urls)

    def summary_parts(self) -> list[str]:
        parts: list[str] = []
        if self.creator_name:
            parts.append("creator")
        if self.license:
            parts.append("license")
        if self.description:
            parts.append("description")
        if self.added_urls:
            parts.append(plural(len(self.added_urls), "source link"))
        return parts


def _is_platform_url(url: str) -> bool:
    if not is_web_url(url):
        return False
    try:
        host = (urlsplit(url.strip()).hostname or "").lower().removeprefix("www.")
    except ValueError:
        return False
    return any(host == platform or host.endswith("." + platform) for platform in PLATFORM_HOSTS)


def _unescape_all(raw: str) -> str:
    """Decode nested XML/HTML entity escaping (MakerWorld `.3mf` can triple-escape entities)."""
    text = raw
    for _ in range(5):
        unescaped = html.unescape(text)
        if unescaped == text:
            break
        text = unescaped
    return text


def _clean_single_line(value: str | None) -> str | None:
    if not value:
        return None
    text = one_line(_unescape_all(value).replace("\xa0", " "))
    if not text or text.casefold() in _EMPTY_PLACEHOLDERS:
        return None
    return text


def _clean_html_text(raw: str) -> str:
    """Decode (including nested-escaped) HTML from `.3mf` descriptions into readable plain text."""
    text = _unescape_all(raw).replace("\xa0", " ")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _BLOCK_BREAK.sub("\n\n", text)
    text = _HTML_TAG.sub("", text)
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines()]
    joined = "\n".join(lines)
    joined = re.sub(r"\n{3,}", "\n\n", joined).strip()
    return "" if joined.casefold() in _EMPTY_PLACEHOLDERS else joined


def _dedupe_urls(urls: Iterable[str]) -> list[str]:
    result: list[str] = []
    seen: set[tuple] = set()
    for url in urls:
        cleaned = url.strip()
        key = _link_key(cleaned)
        if key is None or key in seen:
            continue
        seen.add(key)
        result.append(cleaned)
    return result


def merge_extracted(items: Iterable[ExtractedMetadata]) -> ExtractedMetadata:
    """Merge several extraction results: first non-empty scalar wins, all unique URLs are kept."""
    creator: str | None = None
    license_val: str | None = None
    description = ""
    urls: list[str] = []
    for item in items:
        if not creator and item.creator_name:
            creator = item.creator_name
        if not license_val and item.license:
            license_val = item.license
        if not description and item.description:
            description = item.description
        urls.extend(item.source_urls)
    return ExtractedMetadata(
        creator_name=creator,
        license=license_val,
        description=description,
        source_urls=_dedupe_urls(urls),
    )


@dataclass
class ThreeMfDetails:
    """Embedded metadata and preview images read directly from a single `.3mf` archive."""

    title: str | None = None
    profile_title: str | None = None
    creator_name: str | None = None
    license: str | None = None
    application: str | None = None
    created: str | None = None
    modified: str | None = None
    source_url: str | None = None
    description: str = ""
    images: list[str] = field(default_factory=list)

    def is_empty(self) -> bool:
        return not (
            self.title
            or self.profile_title
            or self.creator_name
            or self.license
            or self.application
            or self.created
            or self.modified
            or self.source_url
            or self.description
            or self.images
        )


def _image_priority(entry_name: str) -> tuple[int, str] | None:
    """Return sort key for displayable 3MF images, or None to ignore internal slicer helper images."""
    suffix = PurePosixPath(entry_name).suffix.lower()
    if suffix not in IMAGE_TYPES:
        return None
    lower = entry_name.lower()
    if "/.thumbnails/" in lower or lower.startswith(".thumbnails/"):
        return None
    if lower.startswith("auxiliaries/model pictures/"):
        return (0, lower)
    if lower.startswith("auxiliaries/profile pictures/"):
        return (1, lower)
    if _PLATE_IMAGE.match(lower):
        return (2, lower)
    return None


def _list_images_in_archive(archive: zipfile.ZipFile) -> list[str]:
    ranked: list[tuple[tuple[int, str], str]] = []
    for info in archive.infolist():
        if info.is_dir() or info.file_size <= 0 or info.file_size > MAX_3MF_IMAGE:
            continue
        key = _image_priority(info.filename)
        if key is not None:
            ranked.append((key, info.filename))
    ranked.sort(key=lambda item: item[0])
    return [name for _, name in ranked]


def list_3mf_images(path: Path) -> list[str]:
    """Return ordered list of displayable image entry names inside a `.3mf` archive."""
    if path.suffix.lower() != ".3mf":
        return []
    try:
        with zipfile.ZipFile(path) as archive:
            return _list_images_in_archive(archive)
    except (OSError, zipfile.BadZipFile, RuntimeError, ValueError, EOFError):
        return []


def read_3mf_image(path: Path, entry_name: str) -> tuple[bytes, str] | None:
    """Read an allowlisted embedded image from a `.3mf` archive as `(bytes, media_type)`."""
    if path.suffix.lower() != ".3mf":
        return None
    try:
        with zipfile.ZipFile(path) as archive:
            allowed = set(_list_images_in_archive(archive))
            if entry_name not in allowed:
                return None
            info = archive.getinfo(entry_name)
            if info.file_size > MAX_3MF_IMAGE:
                return None
            data = archive.read(info)
    except (OSError, KeyError, zipfile.BadZipFile, RuntimeError, ValueError, EOFError):
        return None
    media_type = IMAGE_TYPES.get(PurePosixPath(entry_name).suffix.lower())
    return (data, media_type) if media_type else None


def _read_3mf_meta(archive: zipfile.ZipFile) -> dict[str, str]:
    entry = next(
        (name for name in archive.namelist() if name.lower().endswith("3dmodel.model")),
        None,
    )
    if entry is None:
        return {}
    with archive.open(entry) as stream:
        raw_bytes = stream.read(MAX_3MF_HEAD)
    head = raw_bytes.decode("utf-8", errors="replace")
    resources_pos = head.find("<resources")
    if resources_pos != -1:
        head = head[:resources_pos]
    meta: dict[str, str] = {}
    for match in _METADATA_TAG.finditer(head):
        name, val = match.group(1), match.group(2)
        if name not in meta or not meta[name].strip():
            meta[name] = val
    return meta


def read_3mf_details(path: Path) -> ThreeMfDetails | None:
    """Read full displayable metadata and image list from a `.3mf` archive, or None if empty."""
    if path.suffix.lower() != ".3mf":
        return None
    try:
        with zipfile.ZipFile(path) as archive:
            meta = _read_3mf_meta(archive)
            images = _list_images_in_archive(archive)
    except (OSError, KeyError, zipfile.BadZipFile, RuntimeError, ValueError, EOFError):
        return None

    model_id = (meta.get("DesignModelId") or "").strip()
    profile_id = (meta.get("DesignProfileId") or "").strip()
    source_url: str | None = None
    if model_id.isdigit():
        source_url = f"https://makerworld.com/models/{model_id}"
        if profile_id.isdigit():
            source_url += f"#profileId-{profile_id}"

    details = ThreeMfDetails(
        title=_clean_single_line(meta.get("Title")),
        profile_title=_clean_single_line(meta.get("ProfileTitle")),
        creator_name=_clean_single_line(meta.get("Designer")) or _clean_single_line(meta.get("ProfileUserName")),
        license=_clean_single_line(meta.get("License")) or _clean_single_line(meta.get("LicenseTerms")),
        application=_clean_single_line(meta.get("Application")),
        created=_clean_single_line(meta.get("CreationDate")),
        modified=_clean_single_line(meta.get("ModificationDate")),
        source_url=source_url,
        description=_clean_html_text(meta.get("Description", "")),
        images=images,
    )
    return None if details.is_empty() else details


def extract_from_3mf(path: Path) -> ExtractedMetadata:
    """Extract Creator, License, Description, and numeric MakerWorld URLs from a `.3mf` archive."""
    details = read_3mf_details(path)
    if details is None:
        return ExtractedMetadata()
    return ExtractedMetadata(
        creator_name=details.creator_name,
        license=details.license,
        description=details.description,
        source_urls=_dedupe_urls([details.source_url] if details.source_url else []),
    )


def extract_from_text_file(path: Path) -> ExtractedMetadata:
    """Extract recognized 3D-platform URLs from `.scad`, `.txt`, and `.md` files."""
    if path.suffix.lower() not in TEXT_EXTENSIONS:
        return ExtractedMetadata()
    try:
        with path.open("rb") as stream:
            raw = stream.read(MAX_TEXT_BYTES)
    except OSError:
        return ExtractedMetadata()
    text = raw.decode("utf-8", errors="replace")
    urls: list[str] = []
    for match in _URL_RE.finditer(text):
        candidate = match.group(0).rstrip(_TRAILING_PUNCT)
        if _is_platform_url(candidate):
            urls.append(candidate)
    return ExtractedMetadata(source_urls=_dedupe_urls(urls))


def extract_from_folder_name(directory: Path, root: Path | None = None) -> ExtractedMetadata:
    """Reconstruct Thingiverse URL from `<Title> - <ID>` folder names (including `files/` parent)."""
    candidates = [directory.name]
    if directory.name.casefold() == "files":
        parent = directory.parent
        if root is None:
            if parent != directory:
                candidates.append(parent.name)
        else:
            try:
                resolved_parent = parent.resolve()
                resolved_root = root.resolve()
                if resolved_parent != resolved_root and resolved_parent.is_relative_to(resolved_root):
                    candidates.append(parent.name)
            except OSError:
                pass

    urls: list[str] = []
    for name in candidates:
        match = _THINGIVERSE_FOLDER.match(name.strip())
        if match:
            urls.append(f"https://www.thingiverse.com/thing:{match.group(1)}")
    return ExtractedMetadata(source_urls=_dedupe_urls(urls))


def parse_zone_identifier(text: str) -> str | None:
    """Return `ReferrerUrl` from a Windows `Zone.Identifier` stream if it is a known platform URL."""
    parser = configparser.ConfigParser(interpolation=None, strict=False)
    try:
        parser.read_string(text)
    except configparser.Error:
        return None
    referrer = parser.get("ZoneTransfer", "ReferrerUrl", fallback="").strip()
    return referrer if _is_platform_url(referrer) else None


def extract_from_zone_identifier(path: Path) -> ExtractedMetadata:
    """Read Windows NTFS `Zone.Identifier` alternate data stream for `path`, if present."""
    if sys.platform != "win32":
        return ExtractedMetadata()
    try:
        text = Path(f"{path}:Zone.Identifier").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ExtractedMetadata()
    url = parse_zone_identifier(text)
    return ExtractedMetadata(source_urls=[url] if url else [])


def extract_model_metadata(
    directory: Path,
    *,
    root: Path | None = None,
    source_paths: Iterable[Path] = (),
) -> ExtractedMetadata:
    """Collect offline metadata from a model folder and optional original source paths."""
    results: list[ExtractedMetadata] = []
    if directory.is_dir():
        results.append(extract_from_folder_name(directory, root=root))
        try:
            entries = sorted(
                (p for p in directory.rglob("*") if p.is_file()),
                key=lambda p: p.as_posix().casefold(),
            )
        except OSError:
            entries = []
        for path in entries:
            suffix = path.suffix.lower()
            if suffix == ".3mf":
                results.append(extract_from_3mf(path))
            elif suffix in TEXT_EXTENSIONS:
                results.append(extract_from_text_file(path))
    for source in source_paths:
        results.append(extract_from_zone_identifier(source))
    return merge_extracted(results)


def plan_metadata_update(record: ModelRecord, extracted: ExtractedMetadata) -> MetadataDiff:
    """Compute a fill-empty-only diff against `record`. Existing values are never overwritten."""
    creator = extracted.creator_name if not (record.creator_name or "").strip() and extracted.creator_name else None
    license_val = extracted.license if not (record.license or "").strip() and extracted.license else None
    description = extracted.description if not (record.description or "").strip() and extracted.description else None

    existing_keys = {k for u in record.source_urls if (k := _link_key(u)) is not None}
    added_urls: list[str] = []
    for url in extracted.source_urls:
        key = _link_key(url)
        if key is not None and key not in existing_keys:
            existing_keys.add(key)
            added_urls.append(url)

    return MetadataDiff(
        creator_name=creator,
        license=license_val,
        description=description,
        added_urls=added_urls,
    )


def apply_diff_to_record(record: ModelRecord, diff: MetadataDiff) -> bool:
    """Apply `diff` in-place to `record`. Returns True if anything changed."""
    if diff.is_empty():
        return False
    if diff.creator_name:
        record.creator_name = diff.creator_name
    if diff.license:
        record.license = diff.license
    if diff.description:
        record.description = diff.description
    if diff.added_urls:
        record.source_urls = [*record.source_urls, *diff.added_urls]
    return True


def apply_metadata_update(directory: Path, extracted: ExtractedMetadata) -> MetadataDiff:
    """Read `3dbutler.json`, apply only empty fields / missing URLs, and write back atomically."""
    record = read_sidecar(directory)
    diff = plan_metadata_update(record, extracted)
    if apply_diff_to_record(record, diff):
        record.updated_at = now_iso()
        write_sidecar(directory, record)
    return diff
