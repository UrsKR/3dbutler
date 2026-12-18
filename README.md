# 3DButler

A locally run manager for 3D printing models.

3DButler keeps a library of models in a configurable directory, records
metadata (title, keywords, source, license, creator), shows previews of
printable files and opens them in their default programs, e.g. the slicer.

The project is developed spec-driven. Start with [specs/README.md](specs/README.md);
the build order is in [docs/roadmap.md](docs/roadmap.md).

## Status

See [docs/roadmap.md](docs/roadmap.md).

## Downloading the application (macOS)

The simplest way on macOS; nothing else needs to be installed.

1. On the project's GitHub page, open "Releases" and download `3DButler-<version>.dmg`.
2. Open the disk image and drag 3DButler into the Applications folder.
3. Start 3DButler. The application is not signed by an Apple developer, so macOS refuses the first
   start. Open System Settings > Privacy & Security, choose "Open Anyway" for 3DButler and confirm.
   This is needed once. (Since macOS 15, Control-click > Open no longer does this.)

The application has its own icon in the Dock; keep it there to start 3DButler. To stop it, use
"Quit" in its Dock menu or the quit icon in the top bar of any page.

## Downloading the application (Windows)

The simplest way on Windows; nothing else needs to be installed.

1. On the project's GitHub page, open "Releases" and download `3DButler-<version>.msi`.
2. Open the downloaded file. The installer is not signed, so Windows may show
   "Windows protected your PC". Choose "More info", then "Run anyway". The installer installs
   3DButler for your user account only.
3. Start 3DButler from the entry "3DButler" in the Start menu. You can pin it to Start or the taskbar.

To stop 3DButler, use the quit icon in the top bar of any page. To uninstall it, remove "3DButler" in
the system settings under Apps, as for other applications.

## Downloading the application (Linux)

The simplest way on Linux. The application is a Flatpak, so your system needs Flatpak; most
distributions include it or offer it as a package.

1. On the project's GitHub page, open "Releases" and download `3DButler-<version>-x86_64.flatpak`.
2. Install it for your user account:

   ```sh
   flatpak install --user 3DButler-<version>-x86_64.flatpak
   ```

   Your software centre may also install it when you open the file. The first installation downloads
   the Flatpak runtime 3DButler needs from Flathub; 3DButler itself needs no internet.
3. Start 3DButler from the entry "3DButler" in your applications menu.

When 3DButler opens a file in another program, the system may ask which program to use. The
application keeps its own settings, separate from a 3DButler installed with uv. To stop 3DButler, use
the quit icon in the top bar of any page. To uninstall it, run
`flatpak uninstall --user io.github.urskr.threedbutler-app` or use your software centre.

## Installing

To run the newest code instead of a downloaded application, 3DButler needs [uv](https://docs.astral.sh/uv/);
uv also provides the right Python version.

1. Install uv (commands from the uv documentation):
   - macOS and Linux: `curl -LsSf https://astral.sh/uv/install.sh | sh`
   - Windows (PowerShell): `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`
   - or with Homebrew (`brew install uv`) or WinGet (`winget install --id=astral-sh.uv -e`)
2. Get a copy of this repository (clone it, or download and unpack it).
3. In that folder, install 3DButler as a command:

   ```sh
   uv tool install .
   ```

   If the command `3dbutler` is not found afterwards, run `uv tool update-shell` and open a new
   terminal.
4. Start it: `3dbutler`. The browser opens 3DButler; on first start it asks for your library
   directory.
5. Create a launcher, so that you can start 3DButler without a terminal: on the settings page,
   section "Launcher", or with `3dbutler --create-launcher`. On macOS this creates
   `3DButler.app` in the Applications folder of your home directory; drag it into the Dock if you
   like. On Windows it creates the entry "3DButler" in your Start menu, which you can pin to Start
   or the taskbar. On Linux it creates the entry "3DButler" in your applications menu.

To stop 3DButler, use the quit icon in the top bar of any page; on macOS, "Quit" in its Dock menu
works too. Started from a launcher, 3DButler writes its messages to `3dbutler.log` in its
configuration directory.

To update, run `uv tool install --reinstall .` in the folder with the new version. To uninstall,
run `3dbutler --remove-launcher`, then `uv tool uninstall threedbutler`.

## Running from the source folder

For development, without installing:

```sh
uv sync                    # once: install dependencies
uv run 3dbutler            # start and open the browser
uv run 3dbutler --help     # options: --port, --no-browser, --library, --create-launcher, ...
```

A launcher created this way (`uv run 3dbutler --create-launcher`) starts 3DButler from this folder.

To try 3DButler on a copy of a library without changing the saved settings:

```sh
uv run 3dbutler --library /path/to/copy
```

## Tests

```sh
uv run pytest              # all tests, including browser tests
uv run pytest -m "not ui"  # without browser tests
uv run playwright install chromium   # once, for the browser tests
```
