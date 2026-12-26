# SPEC-012: FreeCAD (FCStd) preview picture

- Status: Implemented (step 3d, version 0.3.1; approved by the user 2026-12-15; FCP-04 deferred). Narrowed by the user 2026-12-15 to the picture FreeCAD stores in the file
- Earlier: Deferred (decision 2026-12-13: simplicity first, previews limited to STL and 3MF for now)
- Related: SPEC-003, SPEC-009, SPEC-023 (FUS-04 uses the same mechanism for F3D files; since 0.9.1 the
  picture address is `/models/<id>/picture/<file>` for both)

## Purpose

Models that only have FreeCAD files currently show a placeholder (PRV-03). FreeCAD
can store a preview picture inside an `.FCStd` file when saving it. 3D Butler shows
that picture for such models. A 3D view of FCStd files is not part of this spec.

## Facts (checked against the user's collection, read-only, 2026-12-15)

- An `.FCStd` file is a zip archive. The picture is the entry
  `thumbnails/Thumbnail.png`.
- 15 of the 16 FCStd files in the collection contain it, each 256 x 256 pixels.
- Whether FreeCAD stores the picture depends on a FreeCAD preference; files saved
  without it keep the placeholder.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| FCP-01 | For a model without STL and 3MF files, the system shall use the picture stored in its FCStd files as the overview thumbnail: the first FCStd file (alphabetical, case ignored) that contains `thumbnails/Thumbnail.png`. Models with an STL or 3MF file never use it (user, 2026-12-15). | Must |
| FCP-02 | For such a model, the details page shall show the picture in place of the 3D view, with the file name and the note that it is the picture saved by FreeCAD (no rotation, no dimensions). The file list marks that FCStd file as the current thumbnail (SPEC-009 D-7). | Must |
| FCP-03 | The picture is read from the file each time it is needed; nothing is written into the library or the FCStd file. An entry that is not a PNG, larger than 2 MB, or a file that is not a readable zip archive counts as "no picture" (placeholder, PRV-03). | Must |
| FCP-04 | Rendering FCStd geometry in 3D (e.g. via a locally installed FreeCAD). | Deferred |

## Acceptance criteria

- **AC-1** (FCP-01): Given a model with only `lid.FCStd` containing a picture, when the overview opens, then its card shows that picture.
- **AC-2** (FCP-01): Given a model with `lid.FCStd` (with picture) and `lid.stl`, when the overview opens, then the thumbnail is made from `lid.stl`.
- **AC-3** (FCP-02): Given the model of AC-1, when its details page opens, then the picture is shown with "lid.FCStd" and the FreeCAD note, and the row of `lid.FCStd` shows the current-thumbnail icon.
- **AC-4** (FCP-03): Given an FCStd file without picture, or a broken one, when the pages open, then the placeholder is shown and nothing fails.

## Open questions

- (Former Q-016) Which approach is sufficient? Answered 2026-12-15: the stored picture (approach 1).
