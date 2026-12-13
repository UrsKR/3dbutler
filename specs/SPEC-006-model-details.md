# SPEC-006: Model details page

- Status: Draft
- Related: SPEC-002, SPEC-003, SPEC-007, SPEC-008, SPEC-009, SPEC-010

## Purpose

One page per model that shows everything 3DButler knows about it and offers
all actions on it.

## User story

As a maker, I want one page per model where I can see its preview, files,
origin and license, edit its data and send it to the slicer.

## Layout (proposal)

```
+--------------------------------------------------------------+
| < Overview        Cable Clip                     [Edit]      |
+-------------------------------+------------------------------+
|                               | Original title, creator      |
|   3D preview (SPEC-009)       | License                      |
|   file selector below         | Source link (opens browser)  |
|                               | [Fetch metadata]             |
|                               | Keywords: [desk] [cable] [+] |
+-------------------------------+------------------------------+
| Description (Markdown)                                       |
+--------------------------------------------------------------+
| Files                                                        |
|  CAD        cable-clip.FCStd   120 KB   [Open in FreeCAD]    |
|  Printable  cable-clip.3mf     340 KB   [Preview] [Slicer]   |
|  Printable  cable-clip.stl     1.2 MB   [Preview] [Slicer]   |
|  [Add files]  [Open folder]                                  |
+--------------------------------------------------------------+
```

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| DET-01 | The system shall provide a details page for every model, reachable from the overview and via a stable address based on the model's UUID. | Must |
| DET-02 | The system shall show all fields of the model record (SPEC-002). | Must |
| DET-03 | The system shall show the preview of a selected file (SPEC-009); initially the model's preview file, otherwise the first printable file. | Must |
| DET-04 | The system shall list all files grouped by category with the information from FIL-04. | Must |
| DET-05 | The system shall allow editing title, description, keywords, source link, original title, creator and license, and saving or discarding the changes. | Must |
| DET-06 | The system shall open the source link in the system's default browser. | Must |
| DET-05a | Saving a changed title renames the model directory and files (LIB-14); the user sees a preview of the old and new file names before saving (LIB-14a). | Must |
| DET-07 | The system shall offer "send to slicer" for each printable file and for the model as a whole (SPEC-010). | Must |
| DET-08 | The system shall offer "fetch metadata" when a source link is present (SPEC-008). | Must |
| DET-09 | The system shall allow choosing which file is used for the model's thumbnail. | Should |
| DET-10 | The system shall render the description as Markdown, without loading remote content (no remote images). | Should |
| DET-11 | The system shall offer "open folder" and "add files" (FIL-05, FIL-09). | Should |
| DET-12 | Other models of the same group. | Deferred (SPEC-014) |
| DET-13 | The system shall warn before leaving the page with unsaved changes. | Should |
| DET-14 | The system shall show the model's category and subcategory and allow changing them (CAT-04). | Must |
| DET-15 | The system shall show the license as a short summary and a link to the license text (SRC-12). | Must |
| DET-16 | The system shall list other files in their own section (SPEC-018). | Must |

## Acceptance criteria

- **AC-1** (DET-01): Given a model, when its details address is bookmarked and the model is renamed, then the bookmark still opens the model.
- **AC-2** (DET-05): Given the edit mode, when the user changes the title and saves, then the overview and the sidecar show the new title.
- **AC-3** (DET-06): Given a source link, when the user clicks it, then the default browser opens with that URL.
- **AC-4** (DET-03): Given a model with only a CAD file, when the page opens, then a placeholder is shown.

## Open questions

- none beyond those in the referenced specs
