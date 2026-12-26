# SPEC-011: Settings

- Status: Implemented (2026-12-15; deferred and withdrawn requirements excluded). Earlier: Approved (2026-12-13, scope of build step 1 per docs/roadmap.md).
  Revised 2026-12-14: slicer path (SET-03, SET-10 and the slicer parts of SET-05, SET-07, SET-11, SET-14, AC-5) withdrawn with SPEC-010 and removed from the code 2026-12-14 (Q-090); the folder browser lists directories only. An old settings file with a slicer path still loads; the value is ignored.
  Revised 2026-12-13: SET-09 to SET-14 (path picker) added at the user's request and approved (build step 1b). Decision: built-in folder browser (B), reversible, see ADR-0002.
  Revised 2026-12-14: SET-15 to SET-19 (creating a missing library directory) added at the user's request and approved (build step 1c).
- Related: SPEC-001, SPEC-010

## Purpose

Collects everything the user configures: the library location. (The slicer path was withdrawn with SPEC-010.)

## File picker: the technical constraint

The user interface runs in a browser (ADR-0001). For security reasons, a browser
never tells a web page the full path of a file or folder the user selects; it
only hands over the file contents. A picker for *paths* therefore has to be
provided by 3D Butler's local backend, in one of two ways. Decision (Q-062): **B**, structured so that it can be switched to A later (ADR-0002).

- **A: Native dialog.** The backend opens the operating system's own folder /
  file dialog on the computer, and returns the chosen path to the page.
  Familiar look; but the dialog may open behind the browser window, and each
  platform needs its own mechanism (to verify per platform: e.g. AppleScript
  on macOS, a PowerShell dialog on Windows, zenity/kdialog on Linux, or Tk as
  a common fallback if available in the Python build).
- **B: Built-in folder browser.** 3D Butler shows its own dialog inside the page,
  listing directories (read-only) from the backend. Same behaviour on all
  platforms and easy to test; looks different from the system dialog.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| SET-01 | The system shall provide a settings page. | Must |
| SET-02 | The system shall allow setting the library root directory (LIB-01). | Must |
| SET-03 | ~~The system shall allow setting the slicer path (SLC-01).~~ | Withdrawn 2026-12-14 with SPEC-010; removed from the code (Q-090) |
| SET-04 | The system shall store settings in a human-readable file in the operating system's standard per-user configuration directory (macOS: `~/Library/Application Support/3DButler/`; Windows and Linux: the platform's equivalent), not in the library. | Must |
| SET-05 | On first start without settings, the system shall guide the user through choosing a library root (and optionally a slicer) before showing the overview. | Must |
| SET-06 | When the library root is changed, the system shall rescan the new location; it shall not move existing files automatically. | Must |
| SET-07 | The system shall accept paths typed or pasted by the user and validate them immediately (slicer: exists; library: exists as a directory or can be created, SET-15). | Must |
| SET-09 | The settings page and the first-start page shall offer a "Choose ..." button next to the library directory field, which opens a picker for directories (Q-062). The chosen path is written into the field and validated as in SET-07; the user still saves explicitly. | Must |
| SET-10 | ~~The same shall be offered for the slicer path. The picker shall allow choosing an application: on macOS an `.app` bundle (technically a directory, but selected as one item, not opened), on Windows an `.exe`, on Linux an executable file or AppImage.~~ | Withdrawn 2026-12-14 with SPEC-010; removed from the code (Q-090) |
| SET-11 | The picker shall start in the currently entered path if it exists, otherwise in a sensible default: the user's home directory for the library; the platform's application directory for the slicer (macOS: `/Applications`). | Should |
| SET-12 | Cancelling the picker shall leave the field unchanged. Typing or pasting a path (SET-07) remains possible. | Must |
| SET-13 | The picker shall not show hidden directories by default and shall offer a switch to show them (Q-064). | Should |
| SET-14 | The picker shall list directories only; in the slicer picker it also lists applications (SET-10). Other files are not shown (Q-064). On Windows, the available drives are offered as starting points. | Must |
| SET-15 | When the user saves a library directory that does not exist, the system shall create it, including missing parent directories (Q-067), instead of refusing it. | Must |
| SET-16 | Before saving, the immediate validation (SET-07) shall say that the directory does not exist and will be created, and name the directories that will be created, so that a typing mistake is noticed (Q-066). | Must |
| SET-17 | If the directory cannot be created (no permission, invalid path, read-only or missing drive), the system shall refuse to save, explain why, and leave nothing half-created. | Must |
| SET-18 | The path picker (SET-09) shall offer a "New folder" action that creates a directory inside the currently shown one (Q-069). | Should |
| SET-19 | When the configured library directory is missing at start (LIB-11), the "library not found" page shall offer a "Create it" action that lists the directories to be created and creates them only when the user triggers it (Q-068). | Must |
| SET-08 | The system shall allow setting the network port of the local user interface, if the chosen architecture uses one (see ADR-0001). | Could |

## Acceptance criteria

- **AC-1** (SET-05): Given no settings file, when 3D Butler starts, then the first-start dialog asks for the library root.
- **AC-2** (SET-02, SET-06): Given a library at path A, when the root is changed to path B containing other models, then the overview shows the models of B and the files in A are untouched.
- **AC-3** (SET-04): Given saved settings, when 3D Butler is restarted, then the settings are still in effect.

- **AC-4** (SET-09, SET-12): Given the settings page, when the user chooses "Choose ..." next to the library field and selects a directory, then its full path appears in the field and is validated; when the user cancels instead, then the field is unchanged.
- **AC-5** (SET-10): Given macOS and the slicer picker opened in `/Applications`, when the user selects `Creality Print.app`, then the field contains `/Applications/Creality Print.app` (the bundle is selected, not opened).
- **AC-7** (SET-13, SET-14): Given a directory with `.hidden/`, `Visible/` and `notes.txt`, when the library picker shows it, then only `Visible/` is listed; after switching on hidden directories, `.hidden/` is listed as well.
- **AC-8** (SET-15, SET-16): Given the library field contains `<tmp>/new/3D Models` and `<tmp>/new` does not exist, when the user leaves the field, then a notice says that `<tmp>/new` and `<tmp>/new/3D Models` will be created; when the user saves, then both exist, the setting is saved, and the overview shows an empty library (since step 22a, on first start, with the sample model: SPEC-052 GDE-07).
- **AC-9** (SET-17): Given a path below a directory without write permission, when the user saves, then an error explains that the directory cannot be created, the setting is unchanged, and no directory was created.
- **AC-10** (SET-19): Given the configured library directory is missing, when the overview is opened, then nothing is created and the page offers "Create it" with the list of directories; when the user triggers it, then the directories exist and the overview shows an empty library.
- **AC-11** (SET-18): Given the picker shows a directory, when the user creates the new folder "Fresh", then it exists inside the shown directory and is listed.
- **AC-6** (SET-11): Given the library field contains an existing path, when the picker opens, then it shows that directory.

## Open questions

- Q-022: answered: browser-based UI.
- Q-030: answered: terminal command, see SPEC-015; launchers deferred, SPEC-016.
- Q-062: answered: B, reversible (ADR-0002).
- Q-063: answered: yes, the picker is reused for other path inputs (ADD-20).
- Q-064: answered: hidden directories off with a switch; directories only, plus applications in the slicer picker.
- Q-065: answered: build step 1b.
- Q-066: answered: created directly on Save; the notice is the warning.
- Q-067: answered: missing parents are created too.
- Q-068: answered: never automatic at start; "Create it" action (SET-19).
- Q-069: answered: "New folder" in the picker, Should.
- Q-070: answered: `--library` with a missing path is refused (RUN-07).
