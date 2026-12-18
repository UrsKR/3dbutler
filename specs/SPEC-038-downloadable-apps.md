# SPEC-038: Downloadable applications

- Status: Draft (user, 2026-12-18: built in step 8 after the launchers of SPEC-016 work, Q-154)
- Owner: (user)
- Related: SPEC-016 (launchers, Dock, quit, log file, icon), SPEC-028 (GitHub Actions), SPEC-015
  (starting), Q-141 (releases are made manually), ADR-0001 (stack)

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

## Open questions

- Q-168: Packaging tool: PyInstaller, Briefcase or another? Proposal: decided by a short spike at the
  start of the first sub-step (which tool builds a working application with the web server and the
  tray icon on all three systems, and how large it gets), recorded in an ADR.
- Q-169: Signing: unsigned at first, with the README explaining the system warning (APP-06), and
  signing only when public interest shows (as for SPEC-037)? Proposal: yes.
- Q-170: Formats: macOS a disk image (DMG) with the `.app`; Windows an installer (MSI) or a zip;
  Linux an AppImage or a system package (.deb, .rpm)? Proposal: decided with the spike (Q-168), by
  what the tool supports; a single file per system preferred.
- Q-171: Sub-steps: one per system after SPEC-016 (8d macOS, 8e Windows, 8f Linux)? Manual checks as
  in Q-160 (Linux by the user, Windows by a friend). Proposal: yes.
