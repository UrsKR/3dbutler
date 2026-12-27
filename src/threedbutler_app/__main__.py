"""Entry of the downloadable application (APP-04, LCH-06): started as a launcher starts 3D Butler
(log file, dialog, Dock), as the downloaded application (no "Create launcher")."""

import sys

from threedbutler.cli import main

sys.exit(main(["--launched", "--packaged", *sys.argv[1:]]))
