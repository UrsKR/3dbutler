# SPEC-078: Details of 3MF files

- Status: Approved (user, 2027-01-01); roadmap step 36
- Owner: (user)
- Related: areas "File types" (GCO-02, GCO-07, ZIP-02, ZIP-08), "Details pages and editing" (DET-02, DET-10), "Previews and thumbnails" (PRV-07, PRV-11)

## Purpose

A 3MF file often says more than its shape: which print profile it holds, which slicer saved it, and it has pictures of the plates or of the printed model. The
page shows this, so that files of a model can be told apart without opening a slicer. Suggested in pull request 1.

## User story

As a maker with several 3MF files of one model, I want to see what is in each of them, so that I open the right one in the slicer.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| TMD-01 | For every 3MF file that says something about itself, the page has a block "3MF details" with the name of the file: title, print profile, designer, slicer, and the dates on which it was created and changed. What is missing is left out; a file with none of it and no pictures has no block. | Must |
| TMD-02 | The blocks stand with those of G-code files, in the same places on the pages of models and groups (GCO-02). The row of the file links to its block, as in GCO-07. | Must |
| TMD-03 | The block shows the pictures in the file: first the photos of the model, then those of the print profile, then one of each plate. Helper pictures of the slicer are left out. | Must |
| TMD-04 | A click on a picture shows it in the view, as for a picture in a ZIP archive (ZIP-02). | Should |
| TMD-05 | License, description and the uploader of the print profile are not in the block. What 3D Butler takes over of them is in the fields of the model (RDM-04, RDM-17, RDM-18). | Must |
| TMD-06 | Every file shows its own details, also if the files of a model contradict each other. | Must |
| TMD-07 | The files are only read: nothing is written into the library, and nothing of it changes the record. A file that cannot be read has no block, and the page works all the same. | Must |
| TMD-08 | At first, only the heading of a block is shown. A click on it, or on the link in the row of the file, opens it. | Must |

## Acceptance criteria

- **AC-1** (TMD-01, TMD-02): Given `tray.3mf` with the title "Pen Tray", the profile "0.2mm layer", a designer, a slicer and two dates, then the page shows
  them in "3MF details: tray.3mf", and the row of the file links there. Given `plain.3mf` without any of it, then it has neither block nor link.
- **AC-2** (TMD-02): Given a group with its own `frame.3mf` and a member with `clip.3mf`, then its page shows both blocks below the members.
- **AC-3** (TMD-03): Given a file with a photo, a picture of the profile, pictures of two plates and their small versions, then the block shows four pictures in this order.
- **AC-4** (TMD-04): When a picture is clicked, then the view shows it, and the grouping of the files stays.
- **AC-5** (TMD-05): Given a file with a license, a description and an uploader, then none of them is in the block.
- **AC-6** (TMD-06): Given two files with different designers, then each block names its own.
- **AC-7** (TMD-07): Given a damaged 3MF file, then it has no block, and the library is unchanged after the page was opened.
- **AC-8** (TMD-08): Given a model with two 3MF files, when its page is opened, then both blocks are closed. When the link in the row of one is clicked, then this one is open.

## Technical notes

Seen in 100 3MF files of a collection (2027-01-01):

- 77 name the slicer (`Application`), 64 have at least one picture of a plate. Six name a print profile.
- Photos are in `Auxiliaries/Model Pictures`, those of the profile in `Auxiliaries/Profile Pictures`, plates in `Metadata/plate_<n>.png`. Left out are
  `plate_<n>_small`, `plate_no_light_<n>`, `top_<n>`, `pick_<n>` and `Auxiliaries/.thumbnails`.
- The entries are in front of the mesh, so that reading all 100 files takes less than a second. Dates have the form `2026-02-28`.
- Only pictures of these kinds may be asked for, not any file in the archive.

## Out of scope

- Using a picture in a 3MF file as thumbnail.
- Print time, filament and printer of a 3MF file.

## Open questions

None. Q-549 was answered by the user (2027-01-01); see `specs/open-questions.md`.
