#!/bin/sh
# Start file of the 3D Butler launcher (SPEC-016 LCH-01, LCH-07), written by "Create launcher".
# It starts 3D Butler with the Python environment that created the launcher.
PYTHON=@PYTHON@
if [ ! -x "$PYTHON" ]; then
  osascript -e 'display dialog "3D Butler cannot start: its Python environment no longer exists. Install 3D Butler again and create the launcher again (see the README)." with title "3D Butler" buttons {"OK"} default button "OK" with icon stop' >/dev/null 2>&1
  exit 1
fi
exec "$PYTHON" -m threedbutler --launched
