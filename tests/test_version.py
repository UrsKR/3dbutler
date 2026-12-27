"""The current version (Q-219: a new version when the application changed since the last release)."""

import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

import threedbutler

ROOT = Path(__file__).resolve().parent.parent


def test_version_after_1_0_0():
    """1.0.0 is released (user, 2026-12-21). The rename button below the table (SPEC-001 D-1) made it 1.0.1;
    images as thumbnails (SPEC-046), a larger user-visible change, make it 1.1.0 (user, 2026-12-21). Not yet
    released, so 1.0.1 never appears as a release. 1.1.1 corrects the list of changes of 1.1.0, which the Linux
    software centre's check refused and the What's new dialog showed run together (user, 2026-12-24).
    Splitting a model (SPEC-060), a larger user-visible change, makes it 1.2.0.
    The trail and the category chips (SPEC-062), a small change, made it 1.2.1, never released
    (user, 2026-12-26); editing in place (SPEC-063), a larger user-visible change, makes it 1.3.0.
    1.3.1 corrects errors found while the specs were revised (user, 2026-12-26), and so does 1.3.2; neither was released.
    Print details of groups and the filter for images (specs/areas/file-types.md) make it 1.4.0, whose list of
    changes includes theirs (user, 2026-12-26). The corrections for groups (specs/areas/groups.md) make it 1.4.1,
    those for keywords (specs/areas/keywords.md) 1.4.2, those for adding and importing (specs/areas/adding.md) 1.4.3,
    those for sorting out folders (specs/areas/sorting.md) 1.4.4, those of Q-440 to Q-442 1.4.5,
    those for the overview (specs/areas/overview.md) 1.4.6, those for details pages (specs/areas/details.md) 1.4.7,
    those for previews and thumbnails (specs/areas/previews.md) 1.4.8,
    those for dialogs and guidance (specs/areas/guidance.md) 1.4.9,
    those for settings, start and window (specs/areas/settings.md) 1.4.10,
    that of vision and constraints (specs/areas/vision.md) 1.4.11, that of the restructured code (M2, Q-494) 1.4.12."""
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert project["project"]["version"] == "1.4.12" == threedbutler.__version__
    metainfo = ROOT / "src" / "threedbutler" / "io.github.urskr.threedbutler-app.metainfo.xml"
    releases = [release.get("version") for release in ET.parse(metainfo).getroot().iter("release")]
    assert releases[:3] == ["1.4.12", "1.4.11", "1.4.10"]
