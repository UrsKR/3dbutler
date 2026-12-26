# SPEC-038: Downloadable applications

- Status: Implemented (step 8, 8d to 8f). Approved (user, 2026-12-18; Q-168 to Q-171 answered; Briefcase, ADR-0003). 8d done (checked
  by the user, release workflow run by hand, 2026-12-18); 8e done (release workflow green on Windows;
  checked by the user, 2026-12-20); 8f done (Flatpak, Q-180, Q-181; release workflow green; checked by the
  user on KDE with v0.8.2, 2026-12-18: installs, name and version shown, opens the browser, "Show
  folder" opens the file manager, opening a file leads to the system's choice of program, as no
  slicer is installed; a library on a NAS is not checked yet, to verify with users who have one).
  Built in step 8 as 8d to 8f after the launchers of SPEC-016 (Q-154)
- Owner: (user)
- Related: SPEC-016 (launchers, Dock, quit, log file, icon), SPEC-028 (GitHub Actions), SPEC-015
  (starting), Q-141 (releases are made manually), ADR-0001 (stack), ADR-0003 (packaging tool: Briefcase)

## Purpose

Let people use 3D Butler without installing uv or using a terminal: a ready-to-run application per
system, downloaded from the project's GitHub releases.

## User story

As a maker who does not use a terminal, I want to download 3D Butler for my system, install it like
any other application and start it from the Dock, the Start menu or the applications menu.

## Requirements (draft)

| ID | Requirement | Priority |
|----|-------------|----------|
| APP-01 | For each release made by the user (Q-141), GitHub Actions builds one application per system, each containing Python, 3D Butler and its libraries, so that nothing else has to be installed: macOS, Windows, Linux. Formats: Q-170. | Must |
| APP-02 | The applications are attached to the GitHub release. They are built only for a release, not for every push (SPEC-028 keeps testing every push). | Must |
| APP-03 | Installing the application creates the system's entry (Dock-able app, Start menu entry, applications menu entry) with the application icon (SPEC-016 LCH-11); the settings page's "Create launcher" (LCH-06) is not shown in a downloaded application. | Must |
| APP-04 | A downloaded application behaves like 3D Butler started from a launcher: Dock integration on macOS (LCH-04), "Quit" (LCH-08), log file and failure dialog (LCH-09), one instance (LCH-10). | Must |
| APP-05 | Each built application is checked automatically before it is attached: it starts, answers on its local address (the health check of RUN-05) and stops again. | Must |
| APP-06 | The README explains, per system, how to download, install and start the application, including what to do about the system's warning for an unsigned application (Q-169). | Must |
| APP-07 | The application needs no internet access (NFR-01) and checks for no updates. | Must |

## Acceptance criteria (draft)

- **AC-1** (APP-01, APP-02): Given the user publishes a release, then the release gets one file per system, built from the release's commit.
- **AC-2** (APP-05): Given a built application, when it is started on its runner, then `/api/health` answers and the application stops cleanly.
- **AC-3** (APP-03): Given the application is installed, then it can be started from the system's usual place without a terminal, and the settings page shows no "Create launcher".

## Known constraints (checked 2026-12-18)

- Packaging tools such as PyInstaller build only for the system they run on ("it is not a
  cross-compiler"); each application is built on its own runner.
- macOS: since macOS 15, an unsigned or unnotarized application downloaded from the internet must be
  allowed once in System Settings > Privacy & Security > "Open Anyway"; Control-click > Open no longer
  works. Signing and notarization need the Apple Developer Program (99 USD a year; signing and
  notarization included).
- Windows: an unsigned application shows "Windows protected your PC" and needs "Run anyway"; Smart App
  Control on Windows 11 blocks unsigned files without reputation. A signature shows the publisher but
  does not avoid the warning until the application has built up reputation.

Sources: Apple Developer News "Updates to runtime protection in macOS Sequoia"; Apple Support 102445;
Apple Developer Program page; Microsoft Learn "SmartScreen reputation for Windows app developers";
PyInstaller documentation; Briefcase documentation.

## Out of scope

- App stores (Mac App Store, Microsoft Store, Flathub) and package managers.
- Automatic updates.

## Decisions for 8d (macOS; implementation details, recorded for the review)

- Tool: Briefcase (ADR-0003), version pinned in the release workflow. Its configuration is a
  `[tool.briefcase]` section in `pyproject.toml`; name, version, description and license come from
  `[project]`.
- The application is named `threedbutler-app` (bundle identifier `io.github.urskr.threedbutler-app`,
  shown name "3D Butler"). Its entry module `src/threedbutler_app/__main__.py` starts 3D Butler as a
  launcher does (`--launched`: log file, dialog, Dock) and with the hidden option `--packaged`, which
  hides the settings page's section "Launcher" (APP-03). The module is not part of the Python package
  installed with uv.
- macOS format: a disk image (DMG) with `3D Butler.app` and a link to the Applications folder, signed
  ad hoc only (Q-169), named `3D-Butler-<version>.dmg`.
- Release workflow `.github/workflows/release.yml`: runs when the user publishes a release on GitHub
  (Q-141), builds on macOS, starts the built application with isolated settings and a free port,
  waits for the health check, stops it with "Quit" in the web interface and checks that it ended
  (APP-05, script `.github/scripts/smoke_test_app.py`), then attaches the DMG to the release.

## Decisions for 8e (Windows; implementation details, recorded for the review)

- Format: the Windows installer (MSI) Briefcase builds by default, named `3D-Butler-<version>.msi`,
  unsigned (Q-169; Briefcase's `--adhoc-sign` means no signature on Windows). Briefcase downloads the
  WiX Toolset it needs on the build machine.
- The installer installs for the current user only (`system_installer = false`), like the launcher of
  8b; without the setting it would ask "just me or all users". To verify in the check by hand: no
  administrator rights are asked for.
- The installer creates the Start menu entry "3D Butler" with the application icon (APP-03).
- Release workflow: a second job on `windows-latest`, building with the same pinned Briefcase, then the
  start check of 8d on `build/threedbutler-app/windows/app/src/3D Butler.exe` with `--no-browser`
  (the environment variable `BROWSER` used on macOS is not reliable for keeping Windows from opening
  its default browser), then attaching the MSI to the release.
- The tests of the start check script also run on Windows (SPEC-028).
- README: a section "Downloading the application (Windows)" with the warning "Windows protected your
  PC" (APP-06); the exact wording of the dialog and its buttons is to verify in the check by hand.

## Decisions for 8f (Linux; approved by the user, 2026-12-18)

- Format: a Flatpak bundle (Q-180, ADR-0003), named `3D-Butler-<version>-x86_64.flatpak`, installed
  with the system's software centre or `flatpak install --user`. Installing creates the applications
  menu entry with the icon (APP-03). Installing needs the Flatpak runtime from Flathub once (internet
  at installation, not when 3D Butler runs; NFR-01).
- Runtime `org.freedesktop.Platform` 25.08 with `org.freedesktop.Sdk`, the values Briefcase 0.4.8 uses
  for new projects without a GUI toolkit. The application brings its own Python 3.13 (Briefcase's
  support package; seen in the first build, 2026-12-18).
- The Briefcase requirement for 3D Butler itself is written `./`, not `.`: only with a path separator
  does Briefcase treat it as a local path and write it as an absolute one; the Flatpak build moves the
  requirements file, so `.` failed there (first build, 2026-12-18).
- A Flatpak runs in a sandbox. Permissions (Briefcase's defaults changed):
  - `share=network` stays: the browser outside the sandbox reaches the server inside it.
  - File access: the whole system (`filesystem=host`; Q-181), so a library on a NAS works wherever it
    is mounted; Flatpak excludes the system's own folders (`/usr`, `/etc` and others) anyway.
  - Removed, as 3D Butler draws no window and plays no sound: `socket=x11`, `share=ipc`, `device=dri`,
    `socket=pulseaudio` (display, IPC and GPU given back for the own window, SPEC-039 decisions for 10c); also `socket=session-bus` (full access to the user's session bus would let the
    application leave the sandbox).
- What the sandbox changes for the user (to verify in the check by hand on KDE):
  - Opening files in their default programs, showing a folder and opening the browser go through
    `xdg-open`, which inside a Flatpak asks the system via a portal; the system may ask which program
    to use.
  - The failure dialog of LCH-09 is not available (no dialog program in the sandbox); failures are in
    the log file only.
  - Settings, log and cache live in the Flatpak's own folder `~/.var/app/io.github.urskr.threedbutler-app`;
    a 3D Butler installed with uv has its own settings.
- Findings of the user's check on KDE (2026-12-18, v0.8.0), fixed:
  - The software centre showed the name "threedbutler-app" and "No version information": Briefcase's
    Flatpak has no AppStream metadata. The application now brings
    `io.github.urskr.threedbutler-app.metainfo.xml` (name "3D Butler", summary, license, homepage, the
    release's version), installed by an extra module of the Flatpak build (`modules_extra_content`) and
    checked with `appstreamcli validate` in the release workflow. Its release version must match
    the project's version (a test checks this); a new release adds a `<release>` line.
    It also names the menu categories `Graphics`, `Viewer` and `Engineering` (Q-189): Flatpak's
    `appstreamcli compose` refuses metadata without a valid main category, and Briefcase's desktop
    entry has none (build of v0.8.1 failed with "no-valid-category", 2026-12-18). Since 0.10.3 the
    module also adds them to the menu entry, which KDE's menu reads (SPEC-039, Q-226).
  - Every version was installed as a Flatpak branch of its own (Briefcase uses the version as the
    branch); from 1.0.0 the bundle is on the branch `stable`, so a new version replaces the old one
    (SPEC-039, Q-227).
  - "Open" seemed to do nothing: 3D Butler started, but Python's `webbrowser` looks for a graphical
    browser only when `DISPLAY` or `WAYLAND_DISPLAY` is set, which the sandbox (without X11 and
    Wayland) does not have. The Flatpak now sets `BROWSER=xdg-open` (`--env`), so the browser is
    opened through the system's portal, as files are.
- Icons: Briefcase wants PNG files named by size; the workflow copies them from the existing hicolor
  icons before building, so the repository keeps one set.
- Release workflow: a third job on `ubuntu-latest` installs `flatpak` and `flatpak-builder`, builds,
  installs the bundle for the runner's user and runs the start check through `flatpak run` (its
  temporary folders under the runner's home, as the sandbox has its own `/tmp`), then attaches the
  bundle to the release.
- README: a section "Downloading the application (Linux)".

## Name (Q-184, 2026-12-18)

The application is called "3D Butler" (Briefcase's `formal_name`), so Briefcase names its files
`3D Butler-<version>.dmg`, `3D Butler-<version>.msi` and `3D_Butler-<version>-x86_64.flatpak`. Each job
of the release workflow renames its file to `3D-Butler-<version>…` before attaching it, one scheme
without spaces for all three. The 0.8.0 pre-release still has the earlier names.

## Pre-releases (checked 2026-12-18)

Publishing a GitHub pre-release starts the release workflow like a release (`release: published`):
the files for checks by hand come from a pre-release (first: v0.8.0, 2026-12-18).

## Sub-steps (Q-171)

- 8d: spike on the packaging tool (Q-168) with an ADR, then the macOS application; checked by the user.
- 8e: the Windows application; checked by the user (2026-12-20).
  Checked by the user 2026-12-20 (0.10.x): installing after the warning for unsigned software, the Start
  menu entry (can be pinned), starting, quitting and uninstalling pass: 8e checked. Opening an STL or
  3MF failed because of Windows' own link for these types, not 3D Butler (SPEC-039, Q-228).
- 8f: the Linux application; checked by the user.

## Open questions

- Q-181: answered: the whole system (`filesystem=host`), so that a library on a NAS works wherever it
  is mounted (user, 2026-12-18).
- Q-180: answered: an AppImage is one executable file without an installation step and creates no
  applications menu entry by itself (APP-03); the Linux application is a Flatpak instead, which is
  installed and creates the entry (user, 2026-12-18; ADR-0003 amended).
- Q-168: answered: a short spike at the start of 8d decides between PyInstaller, Briefcase or another
  tool (does the application start, serve its pages, handle the Dock on macOS; how large is it);
  recorded in an ADR (user, 2026-12-18). Spike done 2026-12-18: Briefcase, accepted by the
  user (ADR-0003).
- Q-169: answered: unsigned at first; the README explains the system warning (APP-06); signing is
  reconsidered when public interest shows (user, 2026-12-18).
- Q-170: answered: decided with the spike, by what the tool supports; one file per system (user,
  2026-12-18).
- Q-171: answered: sub-steps 8d macOS, 8e Windows, 8f Linux; checks by hand as in Q-160 (user,
  2026-12-18).
