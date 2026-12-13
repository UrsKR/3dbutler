# SPEC-011: Settings

- Status: Approved (2026-12-13, scope of build step 1 per docs/roadmap.md)
- Related: SPEC-001, SPEC-010

## Purpose

Collects everything the user configures: library location and slicer.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| SET-01 | The system shall provide a settings page. | Must |
| SET-02 | The system shall allow setting the library root directory (LIB-01). | Must |
| SET-03 | The system shall allow setting the slicer path (SLC-01). | Must |
| SET-04 | The system shall store settings in a human-readable file in the operating system's standard per-user configuration directory (macOS: `~/Library/Application Support/3DButler/`; Windows and Linux: the platform's equivalent), not in the library. | Must |
| SET-05 | On first start without settings, the system shall guide the user through choosing a library root (and optionally a slicer) before showing the overview. | Must |
| SET-06 | When the library root is changed, the system shall rescan the new location; it shall not move existing files automatically. | Must |
| SET-07 | The system shall accept paths typed or pasted by the user and validate them immediately (exists, correct kind). | Must |
| SET-09 | The system shall allow choosing a directory or application via the operating system's native file dialog (triggered by the backend, since the UI runs in a browser). | Could |
| SET-08 | The system shall allow setting the network port of the local user interface, if the chosen architecture uses one (see ADR-0001). | Could |

## Acceptance criteria

- **AC-1** (SET-05): Given no settings file, when 3DButler starts, then the first-start dialog asks for the library root.
- **AC-2** (SET-02, SET-06): Given a library at path A, when the root is changed to path B containing other models, then the overview shows the models of B and the files in A are untouched.
- **AC-3** (SET-04): Given saved settings, when 3DButler is restarted, then the settings are still in effect.

## Open questions

- Q-022: answered: browser-based UI.
- Q-030: answered: terminal command, see SPEC-015; launchers deferred, SPEC-016.
