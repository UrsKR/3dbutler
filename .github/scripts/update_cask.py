"""Enters a release in the Homebrew cask (specs/areas/distribution.md, BRA-01, BRA-04, BRA-06).

    python update_cask.py tap/Casks/3dbutler.rb v1.5.0 dist/3D-Butler-1.5.0.dmg dist/3D-Butler-1.5.0-x86_64.flatpak

Changes only the version and the checksums, and only towards a newer version. Exit code 1 if that is not possible; the cask
is unchanged then. Uses only the standard library.
"""

import hashlib
import re
import sys
from pathlib import Path


class Refused(Exception):
    pass


VERSION = re.compile(r'^  version "(\d+\.\d+\.\d+)"$', re.MULTILINE)
# The disk image is the same for both processors of a Mac, but Homebrew wants a checksum for each.
SHA256 = re.compile(r'^  sha256 arm: +"([0-9a-f]{64})",\n +intel: +"([0-9a-f]{64})",\n +x86_64_linux: +"([0-9a-f]{64})"$',
                    re.MULTILINE)


def numbers(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


def entry(cask: str, name: str, form: re.Pattern) -> re.Match:
    """The only entry of the cask with this name; the groups are its values."""
    found = re.findall(rf"^\s*{name}\b", cask, re.MULTILINE)
    match = form.search(cask)
    if len(found) != 1 or not match:
        raise Refused(f'The cask needs exactly one entry "{name}" of the usual form.')
    return match


def checksum(file: Path) -> str:
    return hashlib.sha256(file.read_bytes()).hexdigest()


def update(file: Path, tag: str, image: Path, bundle: Path) -> str:
    if not re.fullmatch(r"v\d+\.\d+\.\d+", tag):
        raise Refused(f"The tag {tag!r} does not have the form v1.5.0.")
    version = tag.removeprefix("v")
    cask = file.read_bytes().decode("utf-8")
    old_version, old_checksums = entry(cask, "version", VERSION), entry(cask, "sha256", SHA256)
    present = old_version[1]
    if numbers(version) < numbers(present):
        return f"The cask stays at version {present}, since {version} is older."
    mac, linux = checksum(image), checksum(bundle)
    changes = [(old_version.span(1), version), *zip(map(old_checksums.span, (1, 2, 3)), (mac, mac, linux), strict=True)]
    for (start, end), new in sorted(changes, reverse=True):  # from the end, so that the earlier places stay right
        cask = cask[:start] + new + cask[end:]
    file.write_bytes(cask.encode("utf-8"))
    return f"The cask has version {version} with the checksums {mac} (macOS) and {linux} (Linux)."


def main() -> int:
    file, tag, image, bundle = sys.argv[1:]
    try:
        print(update(Path(file), tag, Path(image), Path(bundle)))
    except (Refused, OSError, UnicodeDecodeError) as error:
        print(f"::error::The Homebrew cask was not updated. {error}")  # GitHub shows it in the summary of the run
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
