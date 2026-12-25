# SPEC-046: Images as thumbnails

- Status: Implemented (step 11, 2026-12-21). Approved by the user 2026-12-21; version 1.1.0 (user: a larger, user-visible change). (Roadmap step 11; drafted 2026-12-21, Q-229 to Q-233 and Q-258 answered by the user
  2026-12-21)
- Owner: (user)
- Related: SPEC-009 (PRV-04, PRV-05, PRV-10), SPEC-006 (DET-09), SPEC-014 (GRP-14), SPEC-018 (OTH-01),
  SPEC-001 (LIB-09), SPEC-049

## Purpose

Many model folders contain screenshots or photos of the model. Feedback from a user (2026-12-21): such
pictures should be usable as the model's thumbnail. Today the thumbnail comes only from the chosen
preview file or the first 3MF, STL or OBJ (PRV-05); images are deferred (PRV-10).

## User story

As a maker, I want a picture from the model folder as the model's thumbnail, so that the overview shows
what the model really looks like.

## Decisions (user, 2026-12-21)

- Q-229: without a chosen thumbnail, 3D files come first; an image is used only when the model has no
  3MF, STL or OBJ.
- Q-258: among several images, the first in alphabetical order, as for 3D files (PRV-05).
- Q-260: a damaged image keeps the placeholder on its card; no fallback to the next source.
- Q-259: an image comes before the picture a FreeCAD or Fusion file stores (FCP-01, FUS-04), which is
  used only when there is no image either.
- Q-230: images appear as rows of the file list with the preview icon; clicking it shows the image in the
  place of the 3D view.
- Q-231: JPG (`.jpg`, `.jpeg`), PNG and WebP.
- Q-232: only images directly in the model folder; sub-folders are decided with SPEC-049. (Now they count too, SPEC-059 SUB-07; replaces AC-3.)
- Q-233: a member's image may be a group's thumbnail, as a member's 3D file may (GRP-14).
- Images get their own heading in the file list, separate from "Other files" (user, 2026-12-21).

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| IMG-01 | Images are files with the extensions `.jpg`, `.jpeg`, `.png` and `.webp` (case ignored) directly in a model or group folder (Q-231, Q-232). | Must |
| IMG-02 | An image can be chosen as thumbnail, as a 3D file can today (DET-09); for a group also an image of a member (GRP-14, Q-233). | Must |
| IMG-03 | The automatic thumbnail source becomes: the chosen thumbnail; otherwise the first 3MF, then STL, then OBJ (PRV-05); otherwise the first image in alphabetical order (Q-229, Q-258); otherwise the picture stored in a CAD file (FCP-01, FUS-04; Q-259). For groups, 3D files first as in GRP-14 (the group's own, then the members'), then images (the group's own, then the members'), then the picture stored in a CAD file of the group's own files. | Must |
| IMG-04 | The thumbnail of an image is a scaled-down copy in the cache outside the library (LIB-09), made and invalidated as 3D thumbnails are (PRV-04). The image itself is never changed. | Must |
| IMG-05 | In the file list, an image row has the preview icon; it shows the image in the place of the 3D view, scaled to fit (Q-230). The 3D files keep their preview icons. | Must |
| IMG-07 | The file list shows images in a group of their own, with the group row "Images · n", between "Printable files" and "Other files" (DET-04, OTH-01), on the details page of a model (a group's page lists its files without type groups, GRP-13; there images get the preview icon only). | Must |
| IMG-06 | A file that cannot be shown (damaged, or a format the browser or window cannot draw) shows a message in the view; its overview card keeps the placeholder, as for a damaged 3D file (Q-260). | Should |

## Acceptance criteria

- **AC-1** (IMG-02, IMG-04): Given a model with `photo.jpg` and `part.stl`, when the user chooses
  `photo.jpg` as thumbnail, then the overview card shows the photo and no file of the model changes.
- **AC-2** (IMG-03): Given a model with `b.png`, `a.jpg` and `part.stl` and no chosen thumbnail, then the
  thumbnail is rendered from `part.stl`; without `part.stl`, it is `a.jpg`.
- **AC-8** (IMG-03, Q-259): Given a model with `lid.FCStd` (with a stored picture) and `photo.png`, then the
  thumbnail is `photo.png`.
- **AC-3** (IMG-01): Given `Images/photo.jpg` in a model folder and no image directly in it, then no image
  is offered as thumbnail.
- **AC-4** (IMG-02, Q-233): Given a group whose member has `knight.png`, when the user chooses it as the
  group's thumbnail, then the group's card shows it.
- **AC-5** (IMG-05): Given the details page of a model with `photo.webp`, when the user clicks the image
  row's preview icon, then the image is shown in the place of the 3D view.
- **AC-7** (IMG-07): Given a model with `photo.jpg` and `README.txt`, then the file list shows `photo.jpg`
  under "Images · 1" and `README.txt` under "Other files · 1", in this order.
- **AC-6** (IMG-04): Given a cached image thumbnail, when the image is replaced by a different file of the
  same name, then a new thumbnail is made on next display.

## Technical note (for the implementation)

- 3D thumbnails are drawn in the browser and sent to the server as PNG (SPEC-009). An image can take the
  same way (drawn scaled on a canvas), so that no image library is needed on the server; to confirm when
  building.

## Out of scope

- Editing, cropping or rotating images; galleries.
- Images inside ZIP archives (SPEC-047).
- Fetching images from the internet (no network features, SPEC-000).

## Open questions

- Q-229 to Q-233, Q-258, Q-259: answered (Decisions above).
- Q-260: answered: a damaged image keeps the placeholder in the overview, no fallback (user, 2026-12-21).
