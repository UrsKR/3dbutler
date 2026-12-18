"""Entry of the downloadable application (SPEC-038 APP-03, APP-04): started as a launcher starts 3DButler
(log file, dialog, Dock), as the downloaded application (no "Create launcher")."""

import sys

from threedbutler.cli import main

sys.exit(main(["--launched", "--packaged", *sys.argv[1:]]))
