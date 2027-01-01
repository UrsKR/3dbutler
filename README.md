# 3D Butler

A locally run manager for 3D printing models.

3D Butler takes care of your local library of models: it records
metadata like keywords, source, license and creator, shows previews of
printable files and opens them in their default programs, e.g. the slicer.

<table>
  <tr>
    <td width="33%"><a href="docs/screenshots/1-overview.png"><img src="docs/screenshots/1-overview.png" alt="The overview with previews, categories and keywords"></a></td>
    <td width="33%"><a href="docs/screenshots/6-list.png"><img src="docs/screenshots/6-list.png" alt="The same models as a list"></a></td>
    <td width="33%"><a href="docs/screenshots/2-model.png"><img src="docs/screenshots/2-model.png" alt="A model with its 3D view, details and files"></a></td>
  </tr>
  <tr>
    <td width="33%"><a href="docs/screenshots/3-group.png"><img src="docs/screenshots/3-group.png" alt="A group of models that belong together"></a></td>
    <td width="33%"><a href="docs/screenshots/4-import.png"><img src="docs/screenshots/4-import.png" alt="Importing a folder with several models"></a></td>
    <td width="33%"><a href="docs/screenshots/5-filter-dark.png"><img src="docs/screenshots/5-filter-dark.png" alt="Models with one keyword, in dark mode"></a></td>
  </tr>
</table>

The project is developed spec-driven. Start with [specs/README.md](specs/README.md);
the build order is in [docs/roadmap.md](docs/roadmap.md).

## Status

See [docs/roadmap.md](docs/roadmap.md).

## Installation
### macOS
1. Manual
   * Download `3D-Butler-<version>.dmg`.
   * Open the disk image and drag 3D Butler into the Applications folder.
2. Homebrew
   ```sh
   brew install --cask urskr/3dbutler/3dbutler
   ```
3. Start 3D Butler. 
4. The application is not signed by an Apple developer, so macOS refuses the first start. Open System Settings > Privacy & Security, choose "Open Anyway" for 3D Butler and confirm. This is needed once.

### Windows
1. Download `3D-Butler-<version>.msi`.
2. Open the downloaded file. 
3. The installer is not signed, so Windows may show "Windows protected your PC". Choose "More info", then "Run anyway".
4. Start 3D Butler from the Start menu.

The system needs Microsoft's Edge WebView2 runtime. Should your Windows installation not include it, 3D Butler opens in your browser.

### Linux
1. Manual
   * Download `3D-Butler-<version>-x86_64.flatpak`.
   * Install it for your user account:
     ```sh
     flatpak install --user 3D-Butler-<version>-x86_64.flatpak
     ```
2. Homebrew (needs Flatpak)
   ```sh
   brew install --cask urskr/3dbutler/3dbutler
   ```
3. Start 3D Butler from the entry "3D Butler" in your applications menu.

### From source

To run the newest code:

1. Install uv:
   - macOS and Linux: `curl -LsSf https://astral.sh/uv/install.sh | sh`
   - Windows (PowerShell): `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`
   - or with Homebrew (`brew install uv`) or WinGet (`winget install --id=astral-sh.uv -e`)
2. Get a copy of this repository (clone it, or download and unpack it).
3. In that folder, install 3D Butler as a command: `uv tool install .`.
4. If the command `3dbutler` is not found afterwards, run `uv tool update-shell` and open a new terminal.
5. Start it: `3dbutler`.
6. Create a launcher, so that you can start 3D Butler without a terminal: `3dbutler --create-launcher`.

#### Updating
Run `uv tool install --reinstall .` in the folder with the new version. 

#### Uninstalling
Run `3dbutler --remove-launcher`, then `uv tool uninstall threedbutler`.

## Troubleshooting
Logs are kept in `3dbutler.log`:
- macOS: `~/Library/Application Support/3DButler`
- Windows: `%LOCALAPPDATA%\3DButler`
- Linux: `~/.var/app/io.github.urskr.threedbutler-app/config/3DButler`, or `~/.config/3DButler` when installed from source

## Tests

```sh
uv run pytest              # all tests, including browser tests
uv run pytest -m "not ui"  # without browser tests
uv run playwright install chromium   # once, for the browser tests
```