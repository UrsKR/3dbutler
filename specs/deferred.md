# Deferred ideas

Ideas that have no spec of their own. Nothing here is planned; each needs the user's decision and a spec first. Larger deferred
features have a spec, see `README.md`.

## To consider later (user, 2026-12-26)

- The search finds several words in any order. Today they are searched for as typed, so "clip cable" does not find "Cable Clip"
  (OVR-04).
- Forgetting the last member of a group. Today the group stays as a card with "0 members" and is reported as "Group without
  members", because its folder still holds the forgotten model, which can be brought back.
- A sub-folder of a group with other files only, e.g. `images/`. Today it is reported as a problem, and its files are not
  shown on the page of the group.

## Not for the moment (user, 2026-12-26)

| ID | Idea | Area |
|----|------|------|
| KEY-08 | Keywords of a group itself. | Groups; Keywords |
| Q-314 | Moving all uncategorized models and groups into a category at once. | Categories |
| ADD-30 | Dropping files anywhere on the window. | Adding and importing |
| ADD-59 | The warning about models that are there already (ADD-51) also finds a file that was renamed: of the files with the same size, the contents are compared. | Adding and importing |
| MEM-17 | On the page of a group, several models of the library can be added at once (Q-510). | Groups |
| MEM-18 | On the page of a group, members of other groups can be chosen, too, marked with their group (Q-511). | Groups |
| CLN-35 | The names that mark a folder as a kind of files (CLN-25), e.g. "supported", are a list in the settings. It is filled in at first and can be changed (user, 2026-12-28). | What a folder is; Settings |
| UNP-01 | A button "Unpack" in the row of a ZIP file on the page of a model or group (Q-524, user, 2026-12-30). "Open" hands the archive to the program of the system. On macOS, this unpacks it next to the archive; on Windows, it shows the content, and "Extract All" is one step more; on Linux, it depends on the desktop (to verify). The next rescan finds the files. | File types |
| OVR-26 | "Creator" in the side bar offers other creators, too, not only "Own creations" (user, 2026-12-28). It would replace the decision "No filter by other creators". | Overview |

Organizing many models at once also includes SPEC-057 and SPEC-058, and further file types SPEC-024.

## Deferred earlier

| ID | Idea | Area |
|----|------|------|
| OVR-20 | A long list of keywords in the side bar is shortened to the most used ones; the Keywords page has them all. Only when a library has so many that the filters below move out of view. | Overview |
| PRV-09 | Colors and materials of 3MF files in the 3D view. | Previews and thumbnails |
| PRV-10 | A gallery of the images of a model. | Previews and thumbnails |
| STE-05 | 3D view of STEP files, with a CAD library that comes with 3D Butler, e.g. occt-import-js (to verify; Q-272). | Previews and thumbnails |
| FCP-04 | 3D view of FreeCAD files, e.g. with an installed FreeCAD. | Previews and thumbnails |
| OPE-05 | 3D view of OpenSCAD files with an installed OpenSCAD (Q-196). | Previews and thumbnails |
| GCO-06 | The path of the nozzle in G-code files, in 3D. | Previews and thumbnails |
