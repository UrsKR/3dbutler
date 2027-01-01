#!/usr/bin/env bash
# Tests the cask on Linux with Flatpak (3D Butler: BRW-04 to BRW-07, AC-DIS-16 to AC-DIS-18).
# Usage: test_cask.sh <version of the cask>, in the folder of 3D Butler's source, once the cask to test is in Homebrew's tap.
# For a machine on GitHub only: it removes an installed 3D Butler and its settings.
set -euo pipefail
export HOMEBREW_NO_AUTO_UPDATE=1

[ "${GITHUB_ACTIONS:-}" = true ] || { echo "This test only runs on GitHub, since it removes 3D Butler and its settings."; exit 1; }

version=${1:?the version of the cask}
earlier=1.5.0  # any release before the one of the cask
app=io.github.urskr.threedbutler-app
cask=urskr/3dbutler/3dbutler
cask_file="$(brew --repository urskr/3dbutler)/Casks/3dbutler.rb"
data="$HOME/.var/app/$app"
settings="$data/config/3DButler/settings.json"
library="$HOME/Test library"
port=8799
files=$(mktemp -d)

fail() { echo "::error::$1"; exit 1; }

part() { echo; echo "=== $1"; }

download() {
  curl -sSfL -o "$files/$1.flatpak" "https://github.com/UrsKR/3dbutler/releases/download/v$1/3D-Butler-$1-x86_64.flatpak"
}

installed() { flatpak list --user --app --columns=application | grep -cx "$app" || true; }

# Installed once, with its menu entry, and it starts, answers and stops in this version. The sandbox has a /tmp of its own,
# so the check's folders are in the folder of the run.
check_version() {
  [ "$(installed)" = 1 ] || { flatpak list --user; fail "3D Butler should be installed once."; }
  [ -e "$HOME/.local/share/flatpak/exports/share/applications/$app.desktop" ] || fail "The menu entry is missing."
  # shellcheck disable=SC2016  # the variables are those of the start check
  TMPDIR="$RUNNER_TEMP" python3 .github/scripts/smoke_test_app.py -- sh -c 'exec flatpak run \
    --env=THREEDBUTLER_CONFIG_DIR="$THREEDBUTLER_CONFIG_DIR" --env=THREEDBUTLER_CACHE_DIR="$THREEDBUTLER_CACHE_DIR" \
    io.github.urskr.threedbutler-app --no-browser' | tee "$files/start.log"
  grep -qx "3D Butler answered: version $1" "$files/start.log" || fail "3D Butler should have version $1."
}

write_settings() {
  mkdir -p "$library" "$(dirname "$settings")"
  echo "{\"library_root\": \"$library\", \"port\": $port}" > "$settings"
}

# 3D Butler with the user's settings still shows the same library
check_library() {
  [ -d "$library" ] || fail "The library is gone."
  flatpak run "$app" --no-browser &
  for _ in $(seq 90); do
    curl -sf "http://127.0.0.1:$port/api/health" > /dev/null && break
    sleep 1
  done
  curl -sf "http://127.0.0.1:$port/settings" > "$files/settings.html" || fail "3D Butler does not answer with the settings."
  curl -sf -X POST "http://127.0.0.1:$port/quit" > /dev/null
  wait
  grep -qF "value=\"$library\"" "$files/settings.html" || fail "3D Butler does not show the library of the settings."
}

download "$version"
download "$earlier"

part "Install on a computer without 3D Butler"
brew install --cask "$cask"
check_version "$version"
brew uninstall --cask 3dbutler
[ "$(installed)" = 0 ] || fail "3D Butler is still installed."

part "Replace the same version, installed by hand"
flatpak install --user --noninteractive "$files/$version.flatpak"
brew install --cask "$cask"
check_version "$version"
brew uninstall --cask 3dbutler

part "Replace an earlier version, installed by hand"
flatpak install --user --noninteractive "$files/$earlier.flatpak"
check_version "$earlier"
write_settings
brew install --cask "$cask"
check_version "$version"
check_library
brew uninstall --cask 3dbutler

part "Update with Homebrew"
cp "$cask_file" "$files/cask.rb"
checksum=$(sha256sum "$files/$earlier.flatpak" | cut -d ' ' -f 1)
sed -i -E -e "s/^  version \".*\"/  version \"$earlier\"/" -e "s/x86_64_linux: \".*\"/x86_64_linux: \"$checksum\"/" "$cask_file"
brew install --cask "$cask"
check_version "$earlier"
check_library
cp "$files/cask.rb" "$cask_file"
brew upgrade --cask 3dbutler
check_version "$version"
check_library

part "Uninstall, keeping the settings"
brew uninstall --cask 3dbutler
[ "$(installed)" = 0 ] || fail "3D Butler is still installed."
[ -f "$settings" ] || fail "The settings are gone."

part "Uninstall with the settings"
brew install --cask "$cask"
brew uninstall --zap --cask 3dbutler
[ "$(installed)" = 0 ] || fail "3D Butler is still installed."
[ ! -e "$data" ] || fail "The settings are still there."
[ -d "$library" ] || fail "The library is gone."

echo "All parts passed."
