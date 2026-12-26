# Previews and thumbnails

- Status: Draft (2026-12-26); for review by the user
- Replaces: SPEC-009, SPEC-012, SPEC-046, and parts of SPEC-006, SPEC-014, SPEC-020 to SPEC-023, SPEC-025 and SPEC-059 (see
  `id-map.md`)
- Related: file types (FIL-02, FCP-03); library, records and deleting (LIB-09, TRS-01); file and part names (LIB-14, PNF-05);
  groups (GRP-24, MEM-07); overview (OVR-12); details pages and editing (INE-21, DET-02a, DET-18)

## Purpose

The user recognizes a model by its shape, not by the names of its files. So the overview shows a small picture of every
model, and the details page shows its files in 3D.

## Terms

- **3D file:** an STL, 3MF or OBJ file.
- **Image:** a file of a type that FIL-02 lists as an image.
- **Stored picture:** the picture that a slicer, FreeCAD or Fusion has saved in a G-code, FCStd or F3D file (FCP-03).
- **View:** the place at the top right of a details page. It shows a 3D file, an image or a stored picture.
- **Thumbnail:** the small picture on the overview.

## Requirements

### The view

| ID | Requirement | Priority |
|----|-------------|----------|
| PRV-01 | A 3D file is shown in 3D, with everything in it. It can be rotated, zoomed and moved. "Reset view" shows it as at first. | Must |
| PRV-12 | Z points up. STL and OBJ files are taken as millimeters, 3MF files have the unit that is written in them, or else millimeters. Colors and materials are left out. | Must |
| PRV-06 | Below the view are the name of the file (PNF-05) and, for a 3D file, its width, depth and height in millimeters, rounded to 0.1. | Should |
| IMG-05 | An image is shown as a whole, scaled down if necessary. | Must |
| FCP-02 | A stored picture is shown with a note who saved it, e.g. "Picture saved by FreeCAD". | Must |
| DET-03 | When the page is opened, the view shows the file of the thumbnail. If there is none, it shows a neutral picture and says that there is no 3D preview. | Must |
| PRV-11 | In the file list, every 3D file, every image and every G-code file with a stored picture has "Preview", which shows it in the view. | Must |
| PRV-07 | While a file is loaded, the view says so, and the page can be used. A file of more than 300 MB is only loaded with "Show preview", which names its size. | Should |
| IMG-06 | If a file cannot be shown, the view says so and gives the reason in words that the user understands, e.g. that it is damaged or contains no objects. | Should |

### Which file becomes the thumbnail

| ID | Requirement | Priority |
|----|-------------|----------|
| DET-09 | What the view shows can be chosen as the thumbnail with "Use as thumbnail": a 3D file, an image or the stored picture of a G-code file. The choice is saved at once. For a group, it can also be a file of a member. | Must |
| PRV-05 | Without a choice, the thumbnail is automatic: the first file in the order below. Files directly in the model folder come before those in sub-folders, otherwise the alphabet decides, ignoring case. 3D files of more than 300 MB are passed over. | Must |
| GRP-14 | For a group, the order is the same. For each of the three kinds, the group's own files come before those of the members. | Must |
| PRV-14 | If the chosen file is gone, or cannot be a thumbnail any more, the thumbnail is automatic, and the page calls it so. If the file comes back, it is chosen again. | Must |
| PRV-15 | In the file list, the file of the thumbnail is marked "Current thumbnail". The heading of the files shows whether the thumbnail is automatic and names the order; if a file was chosen, a click there makes it automatic again. | Must |

| | Kind | Order |
|-|------|-------|
| 1 | 3D files | 3MF, then STL, then OBJ |
| 2 | Images | |
| 3 | Stored pictures | G-code, then FCStd, then F3D |

### Making thumbnails

| ID | Requirement | Priority |
|----|-------------|----------|
| PRV-04 | The overview makes the missing thumbnails of the entries that can be seen, one after another, and shows each as soon as it is ready. A 3D file is drawn as in the view at first; an image is scaled down as a whole. If the file changes, its thumbnail is made again. | Must |
| IMG-04 | No file of the library is changed for a thumbnail; it is stored outside the library (LIB-09). Stored pictures are not copied but read from the file. | Must |
| PRV-03 | An entry without such a file has the neutral picture (OVR-12), and so does one whose file cannot be shown or whose chosen file has more than 300 MB. No other file takes its place. | Must |
| PRV-13 | At a rescan, the thumbnails of models and groups that are gone are deleted. | Should |

## Acceptance criteria

| ID | For | Given / When / Then |
|----|-----|---------------------|
| AC-PRV-01 | PRV-01, PRV-06 | Given a cube of 20 mm as a binary STL, a text STL or an OBJ file, when the page is opened, then the cube is shown with "20 × 20 × 20 mm". It can be rotated with the mouse, and "Reset view" turns it back. |
| AC-PRV-02 | PRV-01 | Given a 3MF file with two objects, then both are shown. |
| AC-PRV-03 | PRV-12 | Given a 3MF file with the unit centimeter and a cube of edge 2, then it is "20 × 20 × 20 mm"; with inch and edge 1, "25.4 × 25.4 × 25.4 mm". |
| AC-PRV-04 | PRV-12 | Given an OBJ file that names a missing `.mtl` file, then its shape is shown. |
| AC-PRV-05 | PRV-11, IMG-05 | Given `part.stl` and `photo.webp`, when "Preview" is chosen for `photo.webp`, then the image is in the view as a whole. |
| AC-PRV-06 | PRV-11, FCP-02 | Given `clip.stl` and `clip.gcode` with a stored picture, when "Preview" is chosen for `clip.gcode`, then the picture is shown with "Picture saved by the slicer". The same goes for a member's file on the page of its group. |
| AC-PRV-07 | DET-03, FCP-02 | Given only `lid.FCStd` with a stored picture, then the view shows it with "Picture saved by FreeCAD", and its row is marked "Current thumbnail". |
| AC-PRV-08 | DET-03, PRV-03 | Given only a STEP, SCAD or F3Z file, then the card has the neutral picture, and the page says that there is no 3D preview. |
| AC-PRV-09 | PRV-07 | Given an STL file of more than 300 MB, then the view offers "Show preview" with its size, and loads nothing before that. |
| AC-PRV-10 | IMG-06, PRV-03 | Given an empty STL file, a text called `t.stl` or a damaged 3MF file, then the view says that it is no readable STL or 3MF file; an STL or OBJ file without triangles "contains no objects". Their cards have the neutral picture. |
| AC-PRV-11 | IMG-06 | Given a browser that can show nothing in 3D, then the view says that the browser cannot show 3D views. |
| AC-PRV-12 | PRV-05 | Given `b.stl`, `a.3mf`, `a.obj` and `a.png`, then the thumbnail is made from `a.3mf`; without it from `b.stl`, then from `a.obj`, then from `a.png`. |
| AC-PRV-13 | PRV-05 | Given `lid.FCStd` and `clip.gcode`, both with stored pictures, and `photo.png`, then the thumbnail is `photo.png`; without it, the picture of `clip.gcode`. |
| AC-PRV-14 | PRV-05 | Given `Parts/a.3mf` and `b.obj`, then the thumbnail is made from `b.obj`. |
| AC-PRV-15 | PRV-05 | Given `a.3mf` of more than 300 MB and `b.stl`, then the thumbnail is made from `b.stl`, and the page shows it at first. |
| AC-PRV-16 | GRP-14 | Given a group with its own `frame.obj` and a member with `a.3mf`, then the thumbnail is made from `frame.obj`; with its own `photo.png` instead, from `a.3mf`. |
| AC-PRV-17 | GRP-14 | Given a group whose only files are its own `frame.FCStd` or a member's `lid.FCStd`, with a stored picture, then its card and its page show this picture. |
| AC-PRV-18 | DET-09, PRV-15, IMG-04 | Given `photo.jpg` and `part.stl`, when "Use as thumbnail" is chosen for `photo.jpg`, then the card shows the photo, its row is marked, and only the record is changed. After "Choose the thumbnail automatically", it is made from `part.stl` again. |
| AC-PRV-19 | DET-09 | Given a group whose member has `knight.png` and `knight.gcode` with a stored picture, then each can be chosen as the thumbnail of the group, and its card shows it. |
| AC-PRV-20 | PRV-14 | Given `old.stl` is chosen and is deleted with the file manager, when the library is rescanned, then the thumbnail is made from another file, the page says "automatic", and nothing on it mentions `old.stl`. When it is back, it is chosen again. |
| AC-PRV-21 | PRV-15 | Given the thumbnail is automatic, then the tooltip in the heading names the whole order, with stored pictures last. |
| AC-PRV-22 | PRV-04 | Given a thumbnail made from `clip.stl`, when the file is replaced by another one of the same name, then the overview shows the new one after a rescan. The same goes for images and stored pictures, also of groups. |
| AC-PRV-23 | PRV-13 | Given thumbnails of the models A and B, when the folder of B is deleted with the file manager and the library is rescanned, then only that of A is left. |

## Decisions

- **Thumbnails are drawn in the browser,** with the same means as the view. So a thumbnail is made when the model is seen for
  the first time, not when it is added. The details page makes none.
- **A damaged file keeps the neutral picture,** although other files could be shown, so that the user notices it. A large
  file is not damaged; so it is only passed over.
- **The stored picture of a CAD file is only shown if there is nothing else,** and cannot be chosen: a 3D file or an image
  shows more.

## Technical notes

- A thumbnail is a PNG of 400 x 300 pixels with a transparent background, so that it fits light and dark. Pictures of more than
  2 MB are not accepted.
- The unit of a 3MF file is that of its main model part. How a unit in another part is to be combined with it is not
  specified; no file with different units was found.

## Out of scope

- Showing CAD files or the path of the nozzle in 3D; colors and materials.
- Editing or cropping images; galleries.
- Images in ZIP files (SPEC-047).

## Open questions

The requirements above are already worded as proposed here.

| ID | Found | Proposal |
|----|-------|----------|
| Q-457 | A group whose files are only CAD or G-code files with stored pictures has the neutral picture, on its card and its page. For its own files, SPEC-046 already demands the picture. Members were not decided. | As for a model: the group's own stored pictures, then those of the members (GRP-14). |
| Q-458 | If a file cannot be shown, the reason is often technical, e.g. "Offset is outside the bounds of the DataView." or "Error creating WebGL context.". | Plain words: "it is not a readable STL file", "this browser cannot show 3D views" (IMG-06). |
| Q-459 | An STL file without triangles gives an empty view with "0 × 0 × 0 mm" and an empty thumbnail. For OBJ files, the view says that the file contains no objects. | The same for STL, and the neutral picture on the card (IMG-06, PRV-03). |
| Q-460 | If the first file in the order has more than 300 MB, the card has the neutral picture and the view waits for "Show preview", although a smaller file could be shown. | The automatic choice passes over such files. If there is no other, it stays as it is (PRV-05). |
| Q-461 | If the chosen file is gone, the thumbnail is automatic, but "More information" still names the old file. | "automatic" (PRV-14). The record keeps the name in case the file comes back. |
| Q-462 | The tooltip with the automatic order ends with "otherwise first image"; stored pictures are missing. If only a stored picture is there, neither tooltip nor icon is shown. | It ends with "otherwise a picture stored in a G-code or CAD file", and is shown then, too (PRV-15). |
