"""The sample model of a new library (GDE-07 to GDE-09, GDE-11).

3DBenchy.3mf is the publisher's file, unchanged: https://github.com/CreativeTools/3DBenchy, Single-part/3DBenchy.3mf,
CC0 1.0 (https://www.3dbenchy.com/license/).
"""

from pathlib import Path

from ..filetypes import is_ignored
from ..importer import UploadedFile, plan_target, write_model
from ..placing import add_complete
from ..sidecar import ModelRecord

FILE = Path(__file__).parent / "3DBenchy.3mf"
ID = "3d8e9c14-6b0f-4a57-9f7e-5b2c1d0a6e33"  # the same in every library, so that it is found under any name (GDE-14)
TITLE = "3DBenchy"
CATEGORY = ["3D Printing", "Benchmarks"]
KEYWORDS = ["benchmark", "calibration", "sample"]
LINK = "https://www.3dbenchy.com/"
DESCRIPTION = ("A small boat for testing and calibrating 3D printers. Probably the most printed 3D model of all. "
               "(This is an example, edit or delete it as you like.)")


def is_empty(root: Path) -> bool:
    """GDE-07: nothing visible in the folder; what cannot be read does not count as empty."""
    try:
        return all(is_ignored(entry.name) for entry in root.iterdir())
    except OSError:
        return False


def add_sample(root: Path) -> Path:
    """GDE-08; returns its folder; raises OSError and leaves nothing behind if it cannot be written (GDE-11)."""
    record = ModelRecord.new(TITLE)
    record.id = ID
    record.creator_name, record.license = "Daniel Norée, Paulo Kiefe", "CC0 1.0"
    return add_complete(root, lambda: plan_target(root, record.title, CATEGORY), lambda folder: write_model(
        folder, record, [UploadedFile(FILE.name, source=FILE)], [LINK], KEYWORDS, DESCRIPTION))
