# 3D Butler

A locally run manager for 3D printing models.

3D Butler keeps a library of models in a configurable directory, records
metadata (title, keywords, source, license, creator), shows previews of
printable files and opens them in their default programs, e.g. the slicer.

The project is developed spec-driven. Start with [specs/README.md](specs/README.md);
the build order is in [docs/roadmap.md](docs/roadmap.md).

## Status

See [docs/roadmap.md](docs/roadmap.md).

## Downloading the application (macOS)

The simplest way on macOS; nothing else needs to be installed.

1. On the project's GitHub page, open "Releases" and download `3D-Butler-<version>.dmg`.
2. Open the disk image and drag 3D Butler into the Applications folder.
3. Start 3D Butler. The application is not signed by an Apple developer, so macOS refuses the first
   start. Open System Settings > Privacy & Security, choose "Open Anyway" for 3D Butler and confirm.
   This is needed once. (Since macOS 15, Control-click > Open no longer does this.)

The application has its own icon in the Dock; keep it there to start 3D Butler. To stop it, use
"Quit" in its Dock menu or the quit icon in the top bar of any page.

## Downloading the application (Windows)

The simplest way on Windows; nothing else needs to be installed.

1. On the project's GitHub page, open "Releases" and download `3D-Butler-<version>.msi`.
2. Open the downloaded file. The installer is not signed, so Windows may show
   "Windows protected your PC". Choose "More info", then "Run anyway". The installer installs
   3D Butler for your user account only.
3. Start 3D Butler from the entry "3D Butler" in the Start menu. You can pin it to Start or the taskbar.

3D Butler opens in its own window. Starting it again while it runs brings that window to the front;
Windows may only flash its taskbar button instead. The window needs Microsoft's Edge WebView2 runtime,
which current Windows versions usually include; without it, 3D Butler opens in your browser. The icon
"Open in browser" in the top bar shows the current page in your browser.

Closing the window stops 3D Butler, as does the quit icon in the top bar. To uninstall it, remove "3D Butler" in
the system settings under Apps, as for other applications.

## Downloading the application (Linux)

The simplest way on Linux. The application is a Flatpak, so your system needs Flatpak; most
distributions include it or offer it as a package.

1. On the project's GitHub page, open "Releases" and download `3D-Butler-<version>-x86_64.flatpak`.
2. Install it for your user account:

   ```sh
   flatpak install --user 3D-Butler-<version>-x86_64.flatpak
   ```

   Your software centre may also install it when you open the file. The first installation downloads
   the Flatpak runtime 3D Butler needs from Flathub; 3D Butler itself needs no internet.
3. Start 3D Butler from the entry "3D Butler" in your applications menu.

3D Butler opens in its own window. Starting it again while it runs brings that window to the front. The
icon "Open in browser" in the top bar shows the current page in your browser.
Closing the window stops 3D Butler, as does the quit icon in the top bar.

When 3D Butler opens a file in another program, the system may ask which program to use. The
application keeps its own settings, separate from a 3D Butler installed with uv.

Versions up to 0.10.3 installed each version next to the earlier ones; from 0.10.4 on, a new version
replaces the old one. To remove earlier versions, list them with
`flatpak list --app --columns=application,branch,version` and remove each one whose branch is a version
number with `flatpak uninstall --user io.github.urskr.threedbutler-app//<version>`, e.g.
`//0.10.3`.

To uninstall 3D Butler, run
`flatpak uninstall --user io.github.urskr.threedbutler-app` or use your software centre.

## Installing

To run the newest code instead of a downloaded application, 3D Butler needs [uv](https://docs.astral.sh/uv/);
uv also provides the right Python version.

1. Install uv (commands from the uv documentation):
   - macOS and Linux: `curl -LsSf https://astral.sh/uv/install.sh | sh`
   - Windows (PowerShell): `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`
   - or with Homebrew (`brew install uv`) or WinGet (`winget install --id=astral-sh.uv -e`)
2. Get a copy of this repository (clone it, or download and unpack it).
3. In that folder, install 3D Butler as a command:

   ```sh
   uv tool install .
   ```

   If the command `3dbutler` is not found afterwards, run `uv tool update-shell` and open a new
   terminal.
4. Start it: `3dbutler`. 3D Butler opens in its own window (or in the browser, if the window is not
   available on your system); on first start it asks for your library directory. `3dbutler --browser`
   opens it in the browser instead.

   On Linux, the window uses Qt, which is installed with 3D Butler (about 215 MB to download). Desktop
   systems usually have the system libraries Qt needs; on a minimal system, install them if the window
   does not open, or start with `3dbutler --browser`. On Ubuntu and Debian, for example:
   `libegl1 libgl1 libxkbcommon-x11-0 libxcb-cursor0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1
   libxcb-randr0 libxcb-render-util0 libxcb-shape0 libxcb-xinerama0 libxcb-xkb1 libnss3 libxcomposite1
   libxdamage1 libxrandr2 libxtst6 libxkbfile1 libdbus-1-3`.
5. Create a launcher, so that you can start 3D Butler without a terminal: on the settings page,
   section "Launcher", or with `3dbutler --create-launcher`. On macOS this creates
   `3D Butler.app` in the Applications folder of your home directory; drag it into the Dock if you
   like. On Windows it creates the entry "3D Butler" in your Start menu, which you can pin to Start
   or the taskbar. On Linux it creates the entry "3D Butler" in your applications menu.

To stop 3D Butler, use the quit icon in the top bar of any page, or close its window; on macOS,
closing the window only hides it, and "Quit" in its Dock menu stops 3D Butler. In the window, the
icon "Open in browser" shows the current page in your browser. Started from a launcher, 3D Butler writes its messages to `3dbutler.log` in its
configuration directory.

To update, run `uv tool install --reinstall .` in the folder with the new version. To uninstall,
run `3dbutler --remove-launcher`, then `uv tool uninstall threedbutler`.

## Running from the source folder

For development, without installing:

```sh
uv sync                    # once: install dependencies
uv run 3dbutler            # start and open the window
uv run 3dbutler --help     # options: --port, --browser, --no-browser, --library, --create-launcher, ...
```

A launcher created this way (`uv run 3dbutler --create-launcher`) starts 3D Butler from this folder.

To try 3D Butler on a copy of a library without changing the saved settings:

```sh
uv run 3dbutler --library /path/to/copy
```

## Tests

```sh
uv run pytest              # all tests, including browser tests
uv run pytest -m "not ui"  # without browser tests
uv run playwright install chromium   # once, for the browser tests
```
