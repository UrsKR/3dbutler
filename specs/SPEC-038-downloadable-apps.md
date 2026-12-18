# SPEC-038: Downloadable applications

- Status: Approved (user, 2026-12-18; Q-168 to Q-171 answered). Built in step 8 as 8d to 8f after the
  launchers of SPEC-016 work (Q-154)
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

## Sub-steps (Q-171)

- 8d: spike on the packaging tool (Q-168) with an ADR, then the macOS application; checked by the user.
- 8e: the Windows application; checked by hand by a friend of the user.
- 8f: the Linux application; checked by the user.

## Open questions

- Q-168: answered: a short spike at the start of 8d decides between PyInstaller, Briefcase or another
  tool (does the application start, serve its pages, handle the Dock on macOS; how large is it);
  recorded in an ADR (user, 2026-12-18).
- Q-169: answered: unsigned at first; the README explains the system warning (APP-06); signing is
  reconsidered when public interest shows (user, 2026-12-18).
- Q-170: answered: decided with the spike, by what the tool supports; one file per system (user,
  2026-12-18).
- Q-171: answered: sub-steps 8d macOS, 8e Windows, 8f Linux; checks by hand as in Q-160 (user,
  2026-12-18).
