# Distribution and test systems

- Status: Implemented (approved by the user 2026-12-27; the corrections of Q-478 to Q-483 are in version 1.5.0;
  the automatic update of the Homebrew cask, approved 2026-12-31, takes effect with the next release)
- Replaces: SPEC-028, SPEC-038, SPEC-040, SPEC-053; of SPEC-016 and SPEC-039 the requirements LCH-13 and WIN-11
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
| APP-11 | Before each release that changes the first or second number of the version, e.g. from 1.4.10 to 1.5.0 or from 2.0.4 to 3.0.0, the libraries are updated to their newest versions, and all tests run with them. | Must |
| APP-05 | Every application is started on its build machine before it is attached: it must answer, show its window and stop when told to. Otherwise, it is not attached. | Must |
| BRA-01 | Once the disk image is attached to a release, its version and checksum are entered in the cask of the tap, without waiting for Windows and Linux. Nothing else in the cask changes. | Must |
| BRA-02 | The access used for this can only change the tap. It is stored as a secret of the repository on GitHub and does not appear in the logs. | Must |
| BRA-03 | If the update of the cask fails, the release stays as it is, and the run on GitHub is marked as failed and names the reason. The step can be repeated alone. The steps by hand are described in the tap. | Must |
| BRA-04 | The cask only ever goes to a newer version. For the same version with the same checksum, nothing happens; for an older one, the cask stays, and the run says so. | Must |
| BRA-05 | A release marked as "pre-release" on GitHub and a trial build (APP-02) leave the cask as it is. | Should |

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
| AC-DIS-11 | APP-11 | Given a library with a newer version, when version 1.5.0 or 2.0.0 is prepared, then `uv.lock` names the newer one, and all tests have passed with it. If they fail because of it, the maintainer decides whether 3D Butler is adapted or the library stays as it is. |
| AC-DIS-04 | APP-05 | Given an application that does not start, does not show its window or does not stop, then it is not attached, and the run on GitHub fails. |
| AC-DIS-05 | APP-03, APP-04 | Given a computer without Python and uv, when the application is installed as the README says, then "3D Butler" is found where the system lists its programs, starts without a terminal and shows its window. The settings offer no launcher (LCH-06). |
| AC-DIS-06 | APP-08 | Given an installed version with a library, when a newer one is installed, then 3D Butler is there once, in the new version, and shows the same library with the same settings. |
| AC-DIS-07 | BRW-01, BRA-01 | Given macOS with Homebrew, when the command from the README is run, then `3D Butler.app` is in the Applications folder. Given a newer version in the cask, then `brew upgrade` installs it. |
| AC-DIS-08 | LCH-13 | Given a computer without uv, when the steps of "From source" in the README are followed, then 3D Butler starts, and after the last step also from the launcher. |
| AC-DIS-09 | XPT-01, XPT-03 | Given a test that fails only on Windows, when the change is pushed, then the commit is marked as failed, and the results for Linux and macOS are there as well. |
| AC-DIS-10 | XPT-08 | Given a file that 3D Butler needs is left out by `.gitignore`, then a test fails. |
| AC-DIS-12 | BRA-01 | Given a cask with version 1.10.0, when version 1.11.0 is entered with the checksum of its disk image, then only the lines `version` and `sha256` are different. |
| AC-DIS-13 | BRA-03 | Given a cask without a line `version` or `sha256`, or with two of them, then nothing is written, and the reason is named. Given a missing key, then the disk image is still attached, and only the update of the cask fails. |
| AC-DIS-14 | BRA-04 | Given a cask with version 1.10.0, when 1.9.0 is to be entered, then it stays unchanged. When 1.10.0 is entered again, then there is no new commit. |
| AC-DIS-15 | BRA-05 | Given a pre-release or a trial build, then the update of the cask does not run. |

## Decisions

- **The applications are not signed.** For macOS, this would need a paid membership of Apple's developer program. macOS
  therefore refuses the first start until "Open Anyway" is chosen, also after installing with Homebrew; Windows can show a
  warning. This is reconsidered if there is public interest.
- **Homebrew's own collection is not possible** as long as the application is not signed; hence a tap of its own, the
  repository `homebrew-3dbutler`. It also contains the instructions for updating and uninstalling.
- **A deploy key gives access to the tap** (user, 2026-12-30): it is only valid for the tap and does not have to be renewed, unlike an access
  token. A workflow in the tap that looks for new releases would need no secret, but would be late, and GitHub switches it off after
  60 days without activity.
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
- The cask is updated by the job `homebrew` in `release.yml` with `.github/scripts/update_cask.py`. The secret is called `HOMEBREW_TAP_KEY`; its
  public part is a deploy key with write access in the tap. GitHub can repeat the job for 30 days.
- To verify with the next release: that the job runs on GitHub and can change the tap (BRA-01, BRA-02).
- For APP-11: `uv lock --upgrade`, then all tests. The version of `proxy_tools` is also in the workflow; a test compares both.
- `proxy_tools` is only published as source code, while Briefcase takes ready-made packages only; the workflow therefore
  builds it first.
- The Flatpak is on the branch `stable`; otherwise, each version would be installed beside the others. Its name, version
  and menu categories are in `io.github.urskr.threedbutler-app.metainfo.xml`, which is also the source of "What's new". Qt
  needs Kerberos, which the runtime lacks and which is built with it: version 1.22.5 from its makers' source code, with the
  checksum `b46a99a5e56ea8f027e9315dd0a149f37b72257d56c61d415d6293d43674f43d`.
- In the Flatpak, no dialog can be shown if the start fails (LCH-09); the reason is only in the log.
- The settings of the Flatpak are in `~/.var/app/io.github.urskr.threedbutler-app`. An installation from source has
  settings of its own.
- The application for macOS runs on Apple and Intel processors; those for Windows and Linux are for x86-64.
- Sizes of version 1.3.0: 49 MB for macOS, 23 MB for Windows, 199 MB for Linux, where Qt is included.
- To verify: that a newer version replaces the installed one on Windows (APP-08). The template of the installer provides
  for it (`MajorUpgrade`), but no check by hand is recorded. The same goes for installing
  there without administrator rights (APP-03), for which the installer is set up. On Linux, the user's check is open whether the
  settings stay when a newer Flatpak is installed (Q-227), and a library on a network drive has not been tried yet.

## Out of scope

- App stores, Flathub and package managers for Windows. Homebrew on Linux: SPEC-075.
- Updates for the Flatpak without a download (SPEC-054).
- Launchers for an installation from source: area "Settings, start, window".
- That 3D Butler works without internet access: area "Vision and constraints".

## Open questions

None. Q-478 to Q-483 were answered by the user (2026-12-27), Q-530 and Q-531 on 2026-12-30; see `specs/open-questions.md`.
