# SPEC-038: Downloadable applications

- Status: Approved (user, 2026-12-18; Q-168 to Q-171 answered; Briefcase, ADR-0003). 8d done (checked
  by the user, release workflow run by hand, 2026-12-18); 8e built, awaiting the release workflow on
  Windows and the check by hand; 8f open. Built in step 8 as 8d to 8f after the launchers of SPEC-016
  (Q-154)
- Owner: (user)
- Related: SPEC-016 (launchers, Dock, quit, log file, icon), SPEC-028 (GitHub Actions), SPEC-015
  (starting), Q-141 (releases are made manually), ADR-0001 (stack), ADR-0003 (packaging tool: Briefcase)

## Purpose

Let people use 3DButler without installing uv or using a terminal: a ready-to-run application per
system, downloaded from the project's GitHub releases.

## User story

As a maker who does not use a terminal, I want to download 3DButler for my system, install it like
any other application and start it from the Dock, the Start menu or the applications menu.

## Requirements (draft)

| ID | Requirement | Priority |
|----|-------------|----------|
| APP-01 | For each release made by the user (Q-141), GitHub Actions builds one application per system, each containing Python, 3DButler and its libraries, so that nothing else has to be installed: macOS, Windows, Linux. Formats: Q-170. | Must |
| APP-02 | The applications are attached to the GitHub release. They are built only for a release, not for every push (SPEC-028 keeps testing every push). | Must |
| APP-03 | Installing the application creates the system's entry (Dock-able app, Start menu entry, applications menu entry) with the application icon (SPEC-016 LCH-11); the settings page's "Create launcher" (LCH-06) is not shown in a downloaded application. | Must |
| APP-04 | A downloaded application behaves like 3DButler started from a launcher: Dock integration on macOS (LCH-04), "Quit" (LCH-08), log file and failure dialog (LCH-09), one instance (LCH-10). | Must |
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
  shown name "3DButler"). Its entry module `src/threedbutler_app/__main__.py` starts 3DButler as a
  launcher does (`--launched`: log file, dialog, Dock) and with the hidden option `--packaged`, which
  hides the settings page's section "Launcher" (APP-03). The module is not part of the Python package
  installed with uv.
- macOS format: a disk image (DMG) with `3DButler.app` and a link to the Applications folder, signed
  ad hoc only (Q-169), named `3DButler-<version>.dmg`.
- Release workflow `.github/workflows/release.yml`: runs when the user publishes a release on GitHub
  (Q-141), builds on macOS, starts the built application with isolated settings and a free port,
  waits for the health check, stops it with "Quit" in the web interface and checks that it ended
  (APP-05, script `.github/scripts/smoke_test_app.py`), then attaches the DMG to the release.

## Decisions for 8e (Windows; implementation details, recorded for the review)

- Format: the Windows installer (MSI) Briefcase builds by default, named `3DButler-<version>.msi`,
  unsigned (Q-169; Briefcase's `--adhoc-sign` means no signature on Windows). Briefcase downloads the
  WiX Toolset it needs on the build machine.
- The installer installs for the current user only (`system_installer = false`), like the launcher of
  8b; without the setting it would ask "just me or all users". To verify in the check by hand: no
  administrator rights are asked for.
- The installer creates the Start menu entry "3DButler" with the application icon (APP-03).
- Release workflow: a second job on `windows-latest`, building with the same pinned Briefcase, then the
  start check of 8d on `build/threedbutler-app/windows/app/src/3DButler.exe` with `--no-browser`
  (the environment variable `BROWSER` used on macOS is not reliable for keeping Windows from opening
  its default browser), then attaching the MSI to the release.
- The tests of the start check script also run on Windows (SPEC-028).
- README: a section "Downloading the application (Windows)" with the warning "Windows protected your
  PC" (APP-06); the exact wording of the dialog and its buttons is to verify in the check by hand.

## Sub-steps (Q-171)

- 8d: spike on the packaging tool (Q-168) with an ADR, then the macOS application; checked by the user.
- 8e: the Windows application; checked by hand by a friend of the user.
- 8f: the Linux application; checked by the user.

## Open questions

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
