# Deferred ideas

Ideas that have no spec of their own. Unless a section says otherwise, nothing here is planned; each needs the user's decision and a spec first. Larger deferred
features have a spec with the status `Deferred`; `docs/roadmap.md` lists them.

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
| OVR-26 | "Creator" in the side bar offers other creators, too, not only "Own creations" (user, 2026-12-28). It would replace the decision "No filter by other creators". | Overview |

Organizing many models at once also includes SPEC-057 and SPEC-058, and further file types SPEC-024.

## 3D Butler in a Docker container (assessed 2027-01-01)

The container on the user's own computer is planned (user, 2027-01-01; on the roadmap). What is said about it here goes into its
spec, which is still to be written and approved. The container on a NAS or server stays deferred.

For users who do not want to install applications. There are two cases; what is said here comes from reading the code and a test run of
3D Butler without a window, not from a container.

**In both cases**

- Works as it is: browsing, searching, editing, renaming, tidying, deleting, "Add model" and "Add files". The 3D view and the thumbnails are drawn in
  the browser. Library, settings and cache folder can be given from outside, and `--no-browser` starts without a window.
- "Open" and "Show folder in file manager" start programs on the computer on which 3D Butler runs, so in the container. A download would have to
  take the place of "Open" (FIL-10, FIL-11).
- 3D Butler listens on 127.0.0.1 only (RUN-02). In a container, that is the container itself, so the port cannot be passed on.
- Window, launcher and port setting have no purpose. On Linux, the browser engine for the window is always installed; it should be left out.
- The folders for settings and cache must be kept outside the container. Owner of the files and time zone have to be set.

**On the user's own computer,** with the library on a network drive

- "One user, one computer" stays true: the port is only published on 127.0.0.1, and the protection against other websites (RUN-11) works as today.
- "Add folder / archive" works for folders that are handed to the container, e.g. the one for downloads, read-only.
- To verify: network drives in Docker on macOS and Windows, and on Linux in general.

**Container mode of the application** (for its spec)

- The image starts 3D Butler with `--container`. Like `--packaged`, the option is not in `--help`. Docker is not detected automatically.
- 3D Butler listens on all addresses of the container. The instructions publish the port on 127.0.0.1 of the computer only.
- "Download" takes the place of "Open". To decide: whether it is offered for program files, which "Open" refuses (FIL-11).
- "Copy path" takes the place of "Show folder", for models and groups, in "Sort" and in the list of problems. It gives the path on the computer, for
  which the library's path there has to be named in an environment variable, also for Windows. Without it, there is no "Copy path".
- "Quit 3D Butler" is left out in the top bar and on the first start (LCH-08, SET-31): the container is stopped with Docker, which could also start it
  again by itself. Launcher and port setting are left out, too. "Open in browser" needs no change: it is only shown in the window (WIN-06).
- The welcome says that 3D Butler runs in a container and what is different there.
- A line "Container mode" below "3D Butler" at the top left is on every page.
- The image must not use `--library`, since that skips the first start (RUN-07). The first start still asks what kind of folder it is (SET-35), but
  the folder is always the one handed to the container: models in any other one would be lost with the container.
- In the code, this is a strategy (user, 2027-01-01): two classes with the same interface, one for 3D Butler on this computer and one for the
  container. `--container` is evaluated once, at the start, and chooses one of them. It says which actions files and folders have and which of
  them the server accepts, whether 3D Butler can be quit and has launcher and port setting, on which address it listens, and which hints are
  shown. Templates and routes ask it, e.g. whether 3D Butler can be quit, and never whether it runs in a container. The present `Opener` is
  too narrow for that, since downloading and copying happen in the browser; the class for this computer uses it. The NAS could later be a third.

**On a NAS or server,** used from other computers

- Requests for any other address than 127.0.0.1 are refused (RUN-02); the allowed ones would have to be named.
- There is no password, so everybody in the network can change and delete models. Browsers do not send `Sec-Fetch-Site`, on which RUN-11 relies, to
  addresses with plain `http` other than the own computer. This changes the decision "One user, one computer" (area "Vision and constraints").
- "Add folder / archive" only sees folders of the server, and "Add model" refuses archives alone (ADD-70), so a downloaded ZIP archive cannot be
  added. Archives would have to be uploaded.
- "Quit 3D Butler" stops it for everybody.
- Libraries of Manyfold can be sorted by creator; 3D Butler would show the creators as categories. It does not read `datapackage.json`, the format of
  Manyfold for the details of a model. To verify: whether Manyfold writes this file into the folders of its models.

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
