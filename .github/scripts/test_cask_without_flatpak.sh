#!/usr/bin/env bash
# Without Flatpak, nothing is installed, and the reason is shown (3D Butler: BRW-08, AC-DIS-19).
set -euo pipefail
export HOMEBREW_NO_AUTO_UPDATE=1

if command -v flatpak; then
  echo "::error::This test needs a computer without Flatpak."
  exit 1
fi
log=$(mktemp)
if brew install --cask urskr/3dbutler/3dbutler 2>&1 | tee "$log"; then
  echo "::error::The installation did not fail without Flatpak."
  exit 1
fi
grep -q "3D Butler needs Flatpak" "$log" || { echo "::error::The message does not name Flatpak."; exit 1; }
if brew list --cask 3dbutler; then
  echo "::error::Homebrew lists 3D Butler, although it was not installed."
  exit 1
fi
