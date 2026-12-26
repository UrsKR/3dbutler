"""The sample model of a new library (SPEC-052 GDE-07 to GDE-11).

3DBenchy.3mf is the publisher's file, unchanged: https://github.com/CreativeTools/3DBenchy, Single-part/3DBenchy.3mf,
CC0 1.0 (https://www.3dbenchy.com/license/).
"""

import shutil
from pathlib import Path

from ..filetypes import is_ignored
from ..importer import UploadedFile, plan_target, write_model
from ..sidecar import ModelRecord

FILE = Path(__file__).parent / "3DBenchy.3mf"
ID = "3d8e9c14-6b0f-4a57-9f7e-5b2c1d0a6e33"  # the same in every library, so that it is found under any name (GDE-14)
CATEGORY = ["3D Printing", "Benchmarks"]
DESCRIPTION = ("A small boat for testing and calibrating 3D printers. Probably the most printed 3D model of all. "
               "(This is an example, edit or delete it as you like.)")


def is_empty(root: Path) -> bool:
    """GDE-07: nothing visible in the folder; what cannot be read does not count as empty."""
    try:
        return all(is_ignored(entry.name) for entry in root.iterdir())
    except OSError:
        return False


def add_sample(root: Path) -> None:
    """GDE-08; raises OSError and leaves nothing behind if it cannot be written (GDE-11)."""
    record = ModelRecord.new("3DBenchy")
    record.id = ID
    record.creator_name, record.license = "Daniel Norée, Paulo Kiefe", "CC0 1.0"
    folder, created = plan_target(root, record.title, CATEGORY)
    try:
        write_model(folder, record, [UploadedFile(FILE.name, source=FILE)], ["https://www.3dbenchy.com/"],
                    ["benchmark", "calibration", "sample"], DESCRIPTION)
    except BaseException:
        for directory in reversed(created):
            shutil.rmtree(directory, ignore_errors=True)
        raise
