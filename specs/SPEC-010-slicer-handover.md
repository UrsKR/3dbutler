# SPEC-010: Slicer handover

- Status: Withdrawn (2026-12-14, decided by the user). Opening a printable file with its default program ("Open", SPEC-006 DET-11, SPEC-003 FIL-10) already opens it in the slicer, so a configurable slicer and a separate handover are not needed. Kept for traceability; its requirement IDs are not reused.
- Related: SPEC-003, SPEC-006, SPEC-011

## Purpose

The goal of every model is to be printed. 3D Butler opens printable files
directly in the user's slicer.

## User story

As a maker, I want to click "send to slicer" on a model and have my slicer open
with the file loaded, so that I don't have to search for the file in the
slicer's open dialog.

## Target slicer (first version)

Creality Print 7.x (user decision, Q-020, Q-023). On the user's Mac it is
installed at `/Applications/Creality Print.app`. The path is configurable and
has an operating-system-specific default. How Creality Print accepts files on
start (command-line arguments, "open with") must be verified against the
installed application before SLC-02 is implemented; nothing about its
behaviour is assumed here. Default paths on Windows and Linux are to be
determined when implementing (not assumed).

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| SLC-01 | The system shall allow configuring the slicer as a path to an application in the settings (SPEC-011): on macOS an `.app` bundle or an executable, on Windows an `.exe`, on Linux an executable or AppImage. | Must |
| SLC-01a | The system shall propose an operating-system-specific default path for Creality Print (macOS: `/Applications/Creality Print.app`) and use it only if it exists. | Should |
| SLC-02 | The system shall open a selected printable file (3MF, STL) in the configured slicer by starting the slicer with the file path, using the platform's mechanism (e.g. macOS `open -a <app> <file>`; Windows and Linux: start the executable with the file as argument; to be verified with Creality Print). | Must |
| SLC-03 | The system shall pass the file from its place in the library (no copy), so that the user knows where the slicer's project is saved. | Should |
| SLC-04 | "Send model to slicer" without a file selection shall open the model's preferred printable file: the user-selected preview file if printable, otherwise the first 3MF, otherwise the first STL. If no printable file exists, the action is disabled with an explanation. | Must |
| SLC-05 | The system shall not offer the slicer action for CAD and other files. | Must |
| SLC-06 | The system shall show a clear message when no slicer is configured, the configured path does not exist, or the start fails, with a link to the settings. | Must |
| SLC-07 | The system shall validate the slicer path when it is saved (exists, is an application/executable). | Should |
| SLC-08 | Sending several printable files of a model to the slicer at once. | Deferred (Q-021) |
| SLC-09 | The system shall support more than one configured slicer and let the user choose one per action. | Could |

## Acceptance criteria

- **AC-1** (SLC-02): Given a configured slicer and a model with `clip.3mf`, when the user clicks "send to slicer" on that file, then the slicer starts (or comes to the front) with `clip.3mf` loaded.
- **AC-2** (SLC-06): Given no slicer configured, when the user clicks "send to slicer", then a message with a link to the settings is shown.
- **AC-3** (SLC-05): Given a model with only an FCStd file, when the details page opens, then "send to slicer" is disabled with the explanation "no printable file".

## Open questions

- Q-020: answered: Creality slicer.
- Q-023: answered: Creality Print 7.x, `/Applications/Creality Print.app`, configurable, OS-dependent.
- Q-037: Second slicer for resin printing (the collection contains Lychee `.lys` files)?
- Q-021: answered: later.
