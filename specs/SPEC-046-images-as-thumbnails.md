# SPEC-046: Images as thumbnails

- Status: Draft (roadmap step 11; user, 2026-12-21)
- Owner: (user)
- Related: SPEC-009 (PRV-05, PRV-10), SPEC-006 (DET-09), SPEC-014 (GRP-14), SPEC-001 (LIB-09)

## Purpose

Many model folders contain screenshots or photos of the model (JPG, PNG). Feedback from a user
(2026-12-21): such pictures should be usable as the model's thumbnail. Today the thumbnail comes only from
the chosen preview file or the first 3MF, STL or OBJ (PRV-05); images are deferred (PRV-10).

## User story

As a maker, I want a picture from the model folder as the model's thumbnail, so that the overview shows
what the model really looks like.

## Requirements (draft)

| ID | Requirement | Priority |
|----|-------------|----------|
| IMG-01 | A JPG or PNG file of a model or group can be chosen as thumbnail, as a 3D file can today (DET-09, GRP-14). Formats: Q-231. | Must |
| IMG-02 | Without a chosen thumbnail, the automatic order of PRV-05 and GRP-14 decides; whether images come into it, and where: Q-229. | Must |
| IMG-03 | The thumbnail of an image is a scaled-down copy in the cache outside the library (LIB-09); the image itself is never changed. | Must |
| IMG-04 | Images of the model are shown on its details page; how (in the 3D view's place, as a gallery, in the file list): Q-230. | Should |

## Acceptance criteria (draft)

- **AC-1** (IMG-01): Given a model with `photo.jpg` and `part.stl`, when the user chooses `photo.jpg` as
  thumbnail, then the overview card shows the photo.
- **AC-2** (IMG-03): Given a chosen image, then no file in the model folder is changed and the cache holds
  a scaled copy.

## Out of scope

- Editing, cropping or rotating images.
- Fetching images from the internet (no network features, SPEC-000).

## Open questions

- Q-229: without a chosen thumbnail, does an image come before the 3D files (a photo shows the real
  print), after them, or never automatically?
- Q-230: on the details page, where do images appear: in the place of the 3D view (switchable), as a
  gallery below it, or only as rows of the file list with a preview on click?
- Q-231: which formats: JPG and PNG only, or also WebP, GIF, HEIC (iPhone photos; whether the browsers
  and web views show HEIC is to verify)?
- Q-232: images in a sub-folder of the model (e.g. `Images/`): usable as thumbnail too? Today such
  sub-folders are not part of the model (SPEC-049).
- Q-233: for groups, may a member's image be the group's thumbnail, as a member's 3D file may (GRP-14)?
