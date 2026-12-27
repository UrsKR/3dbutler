# Distribution and test systems

- Status: Draft (2026-12-27); for review by the user
- Replaces: SPEC-028, SPEC-038, SPEC-040; of SPEC-016 and SPEC-039 the requirements LCH-13 and WIN-11 (see `id-map.md`)
- Based on: `docs/adr/ADR-0003-packaging-tool.md` (Briefcase, Flatpak), `docs/adr/ADR-0004-own-window.md` (window)
- Related: settings, start, window (LCH-01, LCH-06, LCH-08, LCH-09, WIN-01, WIN-09); dialogs, appearance, guidance
  (NEW-01 to NEW-07)

## Purpose

Anyone can install 3D Butler on macOS, Windows or Linux without knowing Python or using a terminal. Every change is tested
on all three systems, so that it works there, too, although it is developed on macOS only.

## Terms

- **Application:** 3D Butler as a file to download, with everything it needs, also Python.
- **Release:** a version that the maintainer publishes on the project's page on GitHub.
- **Tap:** a collection of installation instructions for Homebrew, a package manager for macOS. The one for 3D Butler is
  called a cask.
- **Build machine:** a computer of GitHub on which GitHub Actions builds and tests 3D Butler.
- **Locked versions:** the exact versions of all libraries used, as listed in `uv.lock`.

## Requirements

### Installing

| ID | Requirement | Priority |
|----|-------------|----------|
| APP-01 | Each release has one application per system: a disk image (`.dmg`) for macOS, an installer (`.msi`) for Windows and a Flatpak (`.flatpak`) for Linux. It contains everything 3D Butler needs, also for its window. Two things come from elsewhere: WebView2 from Windows (without it WIN-09 applies), and the Flatpak runtime, which is fetched from the internet once during installation if it is missing. | Must |
| APP-03 | Installing needs no administrator rights on Windows and Linux. Afterwards, 3D Butler can be started where the system lists its programs: the Applications folder, the Start menu or the applications menu, with its name and icon. On Linux, the software centre also shows its version. | Must |
| APP-04 | The application behaves as if started from a launcher (LCH-08, LCH-09). | Must |
| APP-08 | A newer version replaces the installed one. The settings and the library stay. | Must |
| APP-07 | 3D Butler does not look for new versions. | Must |
| APP-06 | The README explains for each system how to install and start 3D Butler, and what to do about the system's warning for unsigned programs. It names the place of the log file for each system. | Must |
| BRW-01 | On macOS, 3D Butler can also be installed with one Homebrew command, `brew install --cask urskr/3dbutler/3dbutler`, which the README names. It is the application of the release. | Must |
| LCH-13 | The README explains briefly how to install 3D Butler from its source code with uv, on each system: installing uv, installing, starting, creating the launcher, updating and uninstalling. | Must |

### Releases

| ID | Requirement | Priority |
|----|-------------|----------|
| APP-02 | The maintainer publishes a release by hand. Then the applications are built from its source code and attached to it. They can also be built as a trial, without a release; then nothing is attached. | Must |
| APP-10 | If the release's tag does not fit the version in the source code, e.g. `v1.5.0` for version 1.4.10, nothing is built, and the reason is shown. | Must |
| APP-09 | The applications contain the locked versions, i.e. those that 3D Butler was tested with. | Must |
| APP-05 | Every application is started on its build machine before it is attached: it must answer, show its window and stop when told to. Otherwise, it is not attached. | Must |
| BRW-02 | After a release, the maintainer enters its version and the checksum of the disk image in the cask by hand. The steps are described in the tap. | Must |

### Tests

| ID | Requirement | Priority |
|----|-------------|----------|
| XPT-01 | With every push and every pull request on GitHub, all tests run on Linux, Windows and macOS with the locked versions: the code check (ruff), the backend tests and the tests in the browser. | Must |
| XPT-03 | If something fails on one system, the others go on, and GitHub shows at the commit and the pull request where it failed. | Must |
| XPT-02 | What works differently on each system, e.g. paths, launchers and file names, is tested on that system. | Must |
| XPT-08 | With every push, it is also tested whether the package for the installation from source can be built. | Must |
| XPT-06 | The tests need no passwords or keys, and only files that they create themselves or that belong to the project. | Must |
| XPT-09 | 3D Butler states as required Python version only one that it is tested with. | Should |

## Acceptance criteria

| ID | For | Given / When / Then |
|----|-----|---------------------|
| AC-DIS-01 | APP-01, APP-02 | When the maintainer publishes the release `v1.5.0`, then it gets the files `3D-Butler-1.5.0.dmg`, `3D-Butler-1.5.0.msi` and `3D-Butler-1.5.0-x86_64.flatpak`. When the build is started by hand, then the applications are built and checked, and no release changes. |
| AC-DIS-02 | APP-10 | Given the source code has version 1.4.10, when the release `v1.5.0` is published, then no file is attached, and the run on GitHub fails and names both versions. |
| AC-DIS-03 | APP-09 | Given `uv.lock` names a version of a library, and a newer one exists, when the applications are built, then they contain the one from `uv.lock`. |
| AC-DIS-04 | APP-05 | Given an application that does not start, does not show its window or does not stop, then it is not attached, and the run on GitHub fails. |
| AC-DIS-05 | APP-03, APP-04 | Given a computer without Python and uv, when the application is installed as the README says, then "3D Butler" is found where the system lists its programs, starts without a terminal and shows its window. The settings offer no launcher (LCH-06). |
| AC-DIS-06 | APP-08 | Given an installed version with a library, when a newer one is installed, then 3D Butler is there once, in the new version, and shows the same library with the same settings. |
| AC-DIS-07 | BRW-01, BRW-02 | Given macOS with Homebrew, when the command from the README is run, then `3D Butler.app` is in the Applications folder. Given a newer version in the cask, then `brew upgrade` installs it. |
| AC-DIS-08 | LCH-13 | Given a computer without uv, when the steps of "From source" in the README are followed, then 3D Butler starts, and after the last step also from the launcher. |
| AC-DIS-09 | XPT-01, XPT-03 | Given a test that fails only on Windows, when the change is pushed, then the commit is marked as failed, and the results for Linux and macOS are there as well. |
| AC-DIS-10 | XPT-08 | Given a file that 3D Butler needs is left out by `.gitignore`, then a test fails. |

## Decisions

- **The applications are not signed.** For macOS, this would need a paid membership of Apple's developer program. macOS
  therefore refuses the first start until "Open Anyway" is chosen, also after installing with Homebrew; Windows can show a
  warning. This is reconsidered if there is public interest.
- **Homebrew's own collection is not possible** as long as the application is not signed; hence a tap of its own, the
  repository `homebrew-3dbutler`. It also contains the instructions for updating and uninstalling.
- **Flatpak on Linux,** not AppImage: an AppImage is not installed and gets no entry in the menu (ADR-0003).
- **The Flatpak may use all files of the user,** so that a library on a network drive works wherever it is mounted. It has
  no access to sound and to the connection between programs (session bus).
- **There is a new version only if the application changes,** not for changes to tests, documents or the build.
- **A release is public before its files are there.** Building takes about a quarter of an hour, most of it for Linux.
- **From source, the newest versions of the libraries are installed,** not the locked ones, since uv does not use `uv.lock`
  for this. This way is meant for the newest code.

## Technical notes

- Workflows in `.github/workflows/`: `tests.yml` (XPT), `release.yml` (APP) and `window-check.yml`. The last one is
  started by hand and tries the 3D view, uploading and remembering in the window on Windows and Linux, e.g. before a new
  version of pywebview is used.
- The check of APP-05 is `.github/scripts/smoke_test_app.py`. It uses a library and settings of its own.
- The application is built with Briefcase, with a fixed version; its configuration is in `pyproject.toml`. It is called
  `io.github.urskr.threedbutler-app` and starts 3D Butler with `--launched --packaged`.
- `proxy_tools` is only published as source code, while Briefcase takes ready-made packages only; the workflow therefore
  builds it first.
- The Flatpak is on the branch `stable`; otherwise, each version would be installed beside the others. Its name, version
  and menu categories are in `io.github.urskr.threedbutler-app.metainfo.xml`, which is also the source of "What's new". Qt
  needs Kerberos, which the runtime lacks and which is built with it.
- In the Flatpak, no dialog can be shown if the start fails (LCH-09); the reason is only in the log.
- The settings of the Flatpak are in `~/.var/app/io.github.urskr.threedbutler-app`. An installation from source has
  settings of its own.
- The application for macOS runs on Apple and Intel processors; those for Windows and Linux are for x86-64.
- Sizes of version 1.3.0: 49 MB for macOS, 23 MB for Windows, 199 MB for Linux, where Qt is included.
- To verify: that a newer version replaces the installed one on Windows (APP-08). The template of the installer provides
  for it (`MajorUpgrade`), but no check by hand is recorded. The same goes for installing
  there without administrator rights (APP-03), for which the installer is set up.

## Out of scope

- App stores, Flathub and other package managers.
- Updating the cask automatically (SPEC-053); updates for the Flatpak without a download (SPEC-054).
- Launchers for an installation from source: area "Settings, start, window".
- That 3D Butler works without internet access: area "Vision and constraints".

## Open questions

The requirements above are already worded as proposed here.

| ID | Found | Proposal |
|----|-------|----------|
| Q-478 | The applications contain the newest versions of the libraries at the time of the build, not those that 3D Butler was tested with. An installation from today has e.g. FastAPI 0.168.5, tested was 0.168.0. A faulty new version of a library would get into a release unnoticed, and building the same release again can give another result. | The build uses the versions from `uv.lock` (APP-09). Newer ones then come in only on purpose, by updating `uv.lock`, after which the tests run with them. The installation from source stays as it is. |
| Q-479 | Nothing checks whether the tag of a release fits the version in the source code. A release `v1.5.0` made too early would get files named 1.4.10. | The build checks this first and stops if they differ (APP-10). |
| Q-480 | The applications are also built and attached if the tests failed for this source code. | Leave it as it is: the maintainer sees on GitHub whether the tests have passed before publishing the release. Running them again for each release would take longer and seldom help. |
| Q-481 | Whether the window appears is checked for the applications for Windows and Linux, but not for macOS. | For macOS as well (APP-05). Whether the build machine can show a window there is to verify; if not, macOS is named as an exception. |
| Q-482 | The project allows Python 3.12 and newer. It is developed, tested and built with 3.13 only. A trial with 3.15 passed all backend tests; 3.12 has never been tested. | Require 3.13 or newer (XPT-09). uv fetches a suitable Python by itself, so that nobody has to do anything. |
| Q-483 | The README says that the log file is "in the configuration directory", but not where that is. Nobody can find it with this. | The README names the place for each system in a small list (APP-06), and nothing else changes there. |
