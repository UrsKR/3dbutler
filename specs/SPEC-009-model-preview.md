# SPEC-009: Model preview

- Status: Implemented (2026-12-15; deferred and withdrawn requirements excluded). Earlier: Approved (2026-12-15)
- Related: SPEC-003, SPEC-005, SPEC-006, SPEC-012 (FreeCAD preview, deferred)

## Purpose

A preview is a must: the user recognises models by their shape, not by
their file names. Following "simplicity first" (decision 2026-12-13), the first
version previews STL and 3MF only. All other model files show a placeholder;
the FreeCAD preview is specified separately in SPEC-012 (deferred).

## User story

As a maker, I want to see what a model looks like, both as a small picture in
the overview and as a rotatable 3D view on the details page.

## Preview kinds

| Kind | Where | Source |
|------|-------|--------|
| Thumbnail | Overview cards | Rendered from the model's preview file (STL or 3MF) and cached outside the library (LIB-09) |
| Interactive 3D view | Details page | STL / 3MF, rotate / zoom / pan |
| Placeholder | Everywhere | Models or files without a previewable file (e.g. FCStd only) |

## Technical approach (decision by Claude, simplicity first)

Thumbnails are rendered in the browser with the same three.js viewer that is
used for the 3D view, then sent to the backend as PNG and cached (LIB-09).
This avoids a second, server-side rendering stack. Consequence: a thumbnail
is created the first time a model is shown in the browser, not during import.
To avoid an overview full of placeholders, the overview renders the missing
thumbnails of the cards on screen one after another in the background and
stores them (Q-106).

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| PRV-01 | The system shall render STL files (ASCII and binary) as an interactive 3D view with rotate, zoom and pan. | Must |
| PRV-02 | The system shall render 3MF files as an interactive 3D view, including all objects contained in the file. | Must |
| PRV-03 | The system shall show a neutral placeholder for files that are not STL or 3MF, and for models without such a file. | Must |
| PRV-04 | The system shall generate a thumbnail per model and cache it outside the library; the overview generates missing thumbnails of the visible cards in the background, one after another, and shows each as soon as it is ready (Q-106); the cache is invalidated when the preview file changes (modification time or size). | Must |
| PRV-05 | The thumbnail source shall be: the user-selected preview file (DET-09), otherwise the first 3MF, otherwise the first STL, otherwise the first OBJ (alphabetical order), otherwise the placeholder (OBJ added by SPEC-020, 2026-12-19). | Must |
| PRV-06 | The system shall show the model's dimensions (bounding box in mm) in the 3D view. | Should |
| PRV-07 | The system shall show a loading indicator and keep the user interface responsive while a file is loaded. Files above 300 MB are previewed only on demand (Q-107; the collection contains STLs of about 200 MB). | Should |
| PRV-11 | The 3D view sits at the top right of the details page, beside the record information and above the file list. Each STL and 3MF row of the file list has a "preview" icon that shows this file in the 3D view (Q-108). The bar below the view shows the file name, its dimensions, "Use as thumbnail" (D-7) and "Reset view". | Must |
| PRV-12 | The system shall show 3MF files in the unit declared in the file's main model part (`unit` of `<model>`: micron, millimeter, centimeter, inch, foot or meter; default millimeter, 3MF Core Specification section 3.4), converted to millimetres; unknown values count as millimetres (task 3a, user 2026-12-15). | Should |
| PRV-13 | When the library is rescanned, the system shall delete cached thumbnails of models that are no longer in the library, and leftovers of interrupted writes (task 3b, user 2026-12-15). | Should |
| PRV-08 | The system shall offer a "reset view" action. | Could |
| PRV-09 | Colours/materials from 3MF files. | Deferred |
| PRV-10 | Images from the model directory as preview / gallery. | Deferred; thumbnails from images: SPEC-046 (step 11) |

## Acceptance criteria

- **AC-1** (PRV-01, PRV-06): Given a binary STL of a 20 mm cube, when the details page opens, then a cube is shown, can be rotated with the mouse, and the dimensions show 20 x 20 x 20 mm.
- **AC-2** (PRV-01): Given an ASCII STL, when previewed, then it is shown like a binary STL.
- **AC-3** (PRV-02): Given a 3MF containing two objects, when previewed, then both objects are shown.
- **AC-4** (PRV-03): Given a model with only an FCStd file, when the overview opens, then its card shows the placeholder.
- **AC-5** (PRV-04): Given a cached thumbnail, when the preview STL is replaced by a different file, then a new thumbnail is generated on next display.
- **AC-8** (PRV-12): Given a 3MF declaring `unit="centimeter"` with a cube of edge 2, when previewed, then the dimensions show 20 × 20 × 20 mm; with `unit="inch"` and edge 1, 25.4 × 25.4 × 25.4 mm.
- **AC-7** (PRV-13): Given cached thumbnails of models A and B, when B's folder is deleted outside 3D Butler and the library is rescanned, then only A's thumbnail remains.
- **AC-6** (PRV-05): Given a model with `b.stl` and `a.3mf` and no selected preview file, when the thumbnail is generated, then it is rendered from `a.3mf`.

## Implementation decisions (step 3, proposed by Claude, confirmed by the user 2026-12-15)

- **D-1 Thumbnail cache.** PNG files in the user cache directory of the operating
  system (`3DButler/thumbnails`, outside the library, LIB-09). A file's name is
  derived from the model ID and the thumbnail source's name, size and
  modification time; a changed source therefore has no cached thumbnail (PRV-04,
  AC-5). Storing a new thumbnail deletes the older ones of the same model.
  Thumbnails of models deleted outside 3D Butler stay until the cache is cleared.
- **D-2 Thumbnail image.** 400 x 300 pixels, transparent background (fits light and
  dark appearance), same view direction as the 3D view. Uploads that are not PNG
  or larger than 2 MB are refused.
- **D-3 Large files.** Files above 300 MB get no thumbnail (placeholder); on the
  details page they show a "Show preview" button with the file size (PRV-07).
- **D-4 Orientation and dimensions.** Z points up, as in slicers. Dimensions are the
  bounding box as width x depth x height (X x Y x Z) in mm, rounded to 0.1 mm.
- **D-5 3MF units.** Revised 2026-12-15 (task 3a, PRV-12): the unit of the main model
  part applies to the whole file. The specifications do not say how a unit declared
  in another model part (slicer projects) is to be combined; all 100 3MF files of the
  user's collection use millimetres in every part (checked read-only 2026-12-15).
- **D-6 Choosing the previewed file.** The preview icon in a file row is a link that
  reloads the details page with that file (`?preview=<file>`). Unknown or
  non-previewable names fall back to the default (PRV-05).
- **D-7 Choosing the thumbnail file (DET-09, Q-110, Q-111).**
  - In the bar below the 3D view: when the shown file is not the thumbnail source,
    "Use as thumbnail" (icon, with the file name in its accessible name). One click
    saves it as the model's preview file at once: only this field (and the change
    time) is written, read fresh from the sidecar, so other changes are never
    overwritten; the page then shows the same file again.
  - In the file list: the row of the thumbnail source shows the "current thumbnail"
    icon (thumbnail icon with a green checkmark at its bottom right, accessible name
    and tooltip "Current thumbnail") to the left of the row's preview icon.
  - In the header line of the file list, next to "Add files", whenever the model has
    an STL or 3MF file: the "automatic" icon (thumbnail icon with a bot head at its
    bottom right). With the automatic choice it is shown as active (accent colour,
    not clickable), tooltip "The thumbnail is chosen automatically: first 3MF,
    otherwise first STL, otherwise first OBJ". With a file chosen by the user it is a button, tooltip
    "Choose the thumbnail automatically (first 3MF, otherwise first STL, otherwise first OBJ)", that
    removes the choice (PRV-05 applies). Since SPEC-046 (IMG-03) both texts end with
    ", otherwise first image".
  - A stored preview file that no longer exists or is not STL/3MF is ignored (PRV-05
    falls back) and counts as the automatic choice. The edit page has no thumbnail
    choice. (Icons decided by the user 2026-12-15.)
- **D-8 Where thumbnails are made.** Only the overview creates thumbnails (grid and
  list), one after another, for the cards that are on screen. The details page
  does not create them.

## Out of scope

- FreeCAD preview (SPEC-012)
- Showing sliced G-code toolpaths

## Open questions

- Q-017: answered: all objects together.
- Q-106: answered: thumbnails of visible cards are generated in the background (user, 2026-12-15).
- Q-107: answered: 300 MB (user, 2026-12-15), after measuring about 0.3 s for 100 MB and 0.6 s for 200 MB on an Apple M1 Pro.
- Q-108: answered: view at the top right, preview icon per row, thumbnail choice on the edit page (user, 2026-12-15).
