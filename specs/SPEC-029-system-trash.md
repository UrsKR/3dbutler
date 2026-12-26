# SPEC-029: Deleting files and models

- Status: Implemented (2026-12-16, build step 3++). Earlier: Approved (2026-12-16; option A, deleting on the edit page). Resumed 2026-12-16 at the user's request. Earlier: Deferred (2026-12-14, Q-080)
- Related: SPEC-000 (NFR-06), SPEC-001 (LIB-16, LIB-19), SPEC-002 (MOD-08), SPEC-003 (FIL-06, FIL-09), SPEC-009, SPEC-018 (OTH-03)

## Purpose

Delete single files or whole models from within 3D Butler, instead of going
through the file manager and rescanning.

## How files are deleted (Q-118: option A, decided by the user 2026-12-16)

The spec was deferred in 2026-12-14 because Python's standard library cannot move
files to the system trash on all three platforms. Deleting files for good needs no
extra package (`Path.unlink`, `shutil.rmtree`). Two options:

- **A, delete for good (chosen):** standard library only, no new
  dependency. A deleted file cannot be restored from 3D Butler or the trash; the
  confirmation (NFR-06) is the only safeguard.
- **B, system trash (not chosen):** package Send2Trash (PyPI, checked 2026-12-16: version 2.2.0
  of 2026-11-12, BSD-3-Clause, no required dependencies), recorded as an amendment
  to ADR-0001. Mistakes can be undone in the file manager; some volumes (e.g.
  network drives) may have no trash.

No new dependency is added.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| TRS-01 | The system shall allow deleting a file of a model on the edit page, after a confirmation that names the file (formerly FIL-06; NFR-06). The sidecar cannot be deleted this way. | Must |
| TRS-01a | After a file is deleted, its entry is dropped from `file_info`; if it was the chosen thumbnail file, the thumbnail choice returns to automatic (SPEC-009); `updated_at` is set. | Must |
| TRS-01b | If a file cannot be deleted (e.g. locked by another program), nothing is changed and the reason is shown. | Must |
| TRS-02 | The system shall allow deleting a model, from its edit page (formerly MOD-08). The user chooses between (a) "Delete model and files": the model directory with everything in it is deleted, and (b) "Forget this model": the folder is ignored, its files and its sidecar stay (since step 23a: SPEC-061 DLG-13; before, "Remove from 3D Butler only" deleted only the sidecar). The confirmation names the model and the number of files that would be deleted. Since step 25c, models and groups are deleted with the trash icon at the title of the details page (SPEC-063 INE-11). | Must |
| TRS-02a | ~~Option (b) leaves a folder with model files and no sidecar, which the next rescan would adopt again (SPEC-004 ADD-01). The confirmation says so.~~ | Withdrawn: a forgotten folder is not adopted again (SPEC-061 DLG-13, user, 2026-12-25) |
| TRS-02b | After a model is deleted, the overview is shown with a message naming the model; its cached thumbnail is removed (PRV-13). | Must |
| TRS-03 | Category and subcategory directories that become empty through TRS-02 are deleted (LIB-19). | Must |
| TRS-04 | If deleting a model directory fails midway, the system shall report which files are left; it does not try to restore deleted files (with option A this is not possible). | Must |

## Acceptance criteria

- **AC-1** (TRS-01, TRS-01a): Given model "Shelf" with `old.stl` (part "old") and `new.stl`, when the user deletes `old.stl` on the edit page and confirms, then `old.stl` is gone, the sidecar has no entry for it, and the file list no longer shows it; when the user cancels, nothing changes.
- **AC-2** (TRS-01a): Given `old.stl` is the chosen thumbnail file, when it is deleted, then the thumbnail choice is automatic.
- **AC-3** (TRS-01b): Given deleting the file fails, then the file is still in place and the message names the reason.
- **AC-4** (TRS-02, TRS-03): Given model "Lid rack" is the only model in `Home/Kitchen`, when the user deletes it with "Delete model and files" and confirms, then `<root>/Home/Kitchen/` no longer exists and the model is not in the overview.
- **AC-5** (TRS-02): replaced by SPEC-061 AC-10 ("Forget this model").
- **AC-6** (TRS-02): Given the user cancels the confirmation, then nothing changes.
- **AC-7** (TRS-01, D-1): Given single-part model "Clip" with `clip.stl` and `notes.txt`, then its edit page lists both files with a delete icon, and the details page offers no delete action.

Tests run only on temporary directories (CLAUDE.md).

## Decisions (confirmed by the user 2026-12-16)

- **D-1 Deleting a file (user: on the edit page, for consistency):** a delete icon per
  file on the edit page: in the "Part names" list, and for single-part models (which
  have no such list, SPEC-027 D-6) in a plain "Files" list in its place.
  Confirmation by a dialog naming the file, drawn by the page and titled "3D Butler"
  (not the browser's own dialog, which shows the server address; user, 2026-12-16). Deleting is its own action;
  unsaved changes on the edit page must be saved first (as SPEC-034 D-2).
- **D-2 Deleting a model:** since step 25c a trash icon at the title (SPEC-063 INE-11); before, a "Delete model" button at the bottom of the edit page,
  set apart from "Save", leading to a confirmation page with the two choices of TRS-02.
- **D-3 How:** option A (delete for good), see above.

## Open questions

- Q-118: answered 2026-12-16: option A; files and models are deleted on the edit page; deleting whole models included now.
