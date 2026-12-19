# SPEC-023: Fusion (F3D, F3Z) archive files

- Status: Implemented in version 0.9.1 (sub-step 9b), built 2026-12-19 (FUS-01 to FUS-05, AC-1 to AC-5
  covered by `tests/test_step_9b.py`); reviewed and approved by the user 2026-12-19. Approved by the user 2026-12-19. Earlier: Deferred
  (decision 2026-12-13, Q-036: one spec per file type, later)
- Owner: (user)
- Related: SPEC-003 (FIL-02, FIL-08, FIL-10), SPEC-012 (FCP-01 to FCP-03, the same idea for FCStd),
  SPEC-009 (PRV-03, PRV-05), SPEC-005 (OVR-08), SPEC-041 (FIX-01), SPEC-018 (other files)

## Purpose

Support for `.f3d` files, archives exported from Autodesk Fusion. Until this spec is implemented, they
are listed as other files (SPEC-018).

## Facts (checked against the user's collection, read-only, 2026-12-19)

- One F3D file (about 15 MB), in a model folder that also has STL and 3MF files. Details: `local/collection-notes.md` (git-ignored, not in the repository).
- It is a zip archive. Among its entries is `FusionAssetName[Active]/Previews/small.png`, a PNG of
  256 x 256 pixels. Whether every F3D file has this entry, and under this folder name: to verify; only
  one file was available.
- The collection holds no `.f3z` files (Fusion archives with referenced designs).
- Opening uses the system's default application (FIL-10). Fusion runs on macOS and Windows only; on
  Linux, or without Fusion, the system shows its own choice or message.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| FUS-01 | Classify `.f3d` (case ignored) as CAD file (FIL-02, registry of FIL-08), with the format name "Autodesk Fusion archive" and the short name "F3D". Consequences as for OpenSCAD (SPEC-022 OPE-01): model candidate, loose model file for FIX-01, CAD file for LIB-14 and LIB-14a. | Must |
| FUS-02 | "Open" opens the file in the system's default application, as for every CAD file (FIL-10). | Must |
| FUS-03 | Add the type to the overview's file type filter (OVR-08). | Must |
| FUS-04 | Picture as thumbnail (Q-197): for a model without printable files, use the PNG stored in its F3D file, like FCP-01 to FCP-03 for FCStd (read each time, nothing written into the library, at most 2 MB, anything else counts as "no picture"). The entry read is the first one ending in `/Previews/small.png`. A model with FCStd and F3D pictures uses the FCStd picture (FCP-01 first). | Must |
| FUS-05 | Classify `.f3z` (case ignored) as CAD file, format name "Autodesk Fusion archive with references", short name "F3Z", treated like F3D (FUS-01 to FUS-03) but without picture until a file can be checked (Q-198). | Must |

## Acceptance criteria

- **AC-1** (FUS-01): Given a folder holding only `box.f3d`, when the library is rescanned, then the
  folder is adopted as a model and `box.f3d` is listed as CAD file.
- **AC-2** (FUS-02): Given that model, when the user selects "Open" on `box.f3d`, then the system is
  asked to open the file with its default application.
- **AC-3** (FUS-03): Given models with and without F3D files, when the user filters by "F3D", then only
  the models with an F3D file are shown.
- **AC-4** (FUS-04): Given a model with only `box.f3d` containing a picture, when the
  overview opens, then its card shows that picture; with an additional `box.stl`, the thumbnail is
  made from `box.stl`; a broken or picture-less F3D shows the placeholder and nothing fails.
- **AC-5** (FUS-05): Given a folder holding only `box.f3z`, when the library is rescanned, then the
  folder is adopted as a model, `box.f3z` is listed as CAD file and the card shows the placeholder.

## Considerations

- **Effect on the user's collection:** none visible: the only F3D file lies in a model that already
  has STL and 3MF files, so its thumbnail does not change (with FUS-04 too).
- **FUS-04 (Q-197):** small, because the FCStd picture code (SPEC-012) can be reused with another entry
  name. Which entry to read: the first entry ending in `/Previews/small.png`, since the folder name
  before it may vary (to verify with more files). Checked 2026-12-19: the code reads the picture of the
  collection's F3D file (12613 bytes). The order between FCStd and F3D pictures in a model that has both:
  FCStd first (alphabetical within each type), as in FUS-04.

## Out of scope

- A 3D view of F3D geometry (Fusion's format is not open).

## Open questions

- Q-197: answered: yes (user, 2026-12-19).
- Q-198: answered: yes, without picture (user, 2026-12-19).
- Q-199: answered: 9b, together with SPEC-022 (user, 2026-12-19).
