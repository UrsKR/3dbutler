# SPEC-065: Unpacking ZIP archives when importing

- Status: In Review; roadmap step 27a, built before SPEC-047 (user, 2026-12-30). All questions are answered; the approval is open
- Owner: (user)
- Related: SPEC-047 (contents of ZIP archives); SPEC-073 (unpacking in the library); areas "Adding and importing" (ADD-40 to ADD-49, DEP-12), "What a folder is",
  "File types" (OTH-04), "Settings, start, window" (SET-09)

## Purpose

Many models are downloaded as ZIP archives. Today, they have to be unpacked by hand before "Add folder" can import them. This spec lets
"Add folder" take the archive itself.

## User story

As a maker who has just downloaded a ZIP archive, I want to add it to my library directly, so that I need not unpack it and clean up
afterwards.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| ADD-31 | "Add folder / archive" also takes a ZIP archive. Everything then goes on as if the user had unpacked it and chosen the folder: a single model, an unclear folder or a list of several folders, with the same questions and warnings. | Must |
| ADD-62 | "Add folder" is called "Add folder / archive" from now on, in the menu, as the title of the dialog and wherever a text or link names it. The dialog asks for a "Folder or ZIP archive". For this, the folder browser also shows ZIP files. A path can be typed or pasted as before. | Must |
| ADD-63 | If everything in the archive lies in one folder, this folder counts as the chosen one. Otherwise, the archive counts as a folder with its name, without `.zip`. | Must |
| ADD-64 | The category is proposed from the folders above the archive, as in DEP-12. An archive that lies in the library can be chosen, too; then it is the category of the model or group it belongs to. | Must |
| ADD-65 | The archive stays where it is, unchanged. It is not copied into the library. | Must |
| ADD-66 | The archive is unpacked outside the library, and this copy is deleted after the import, when another folder or archive is chosen, and when 3D Butler is started. While it is unpacked, the dialog says so. | Must |
| ADD-67 | An archive is refused with the reason if it is damaged, has a password, is packed in a way 3D Butler cannot read, or needs more room than there is. The message about the room names how much is needed and how much is free. Nothing is left behind. | Must |
| ADD-68 | Nothing is ever written outside the folder for unpacking, whatever names the archive holds. Characters that are not allowed are replaced as in LIB-05. If two files would get the same name, ignoring case, the second one gets a number as in FIL-05a. | Must |
| ADD-69 | The unpacked files keep their date from the archive (ADD-49). What ZIP-07 names is left out. | Should |
| ADD-70 | If only ZIP archives are chosen in "Add model", or dropped there, this is refused with a hint and a link to "Add folder / archive". Together with a model file, an archive is copied as it is, as before. An archive can also still be added to a model that is there already (FIL-05). | Must |

## Acceptance criteria

- **AC-1** (ADD-31, ADD-63, ADD-64, ADD-65): Given `Home/Hook.zip` in Downloads with `hook.stl` and `photo.jpg`, when it is chosen in "Add
  folder / archive", then the dialog proposes "Hook" in Home. When the user confirms, then the library has the model "Hook" with these two files
  and no archive, and `Hook.zip` is unchanged.
- **AC-2** (ADD-63): Given `download-123.zip` with only the folder `Hook/`, then the title is "Hook".
- **AC-3** (ADD-31): Given an archive with `Knight/` and `Dragon/`, each with an STL file, then both are listed as for a folder. Given one
  with `box.3mf` and `Lid/lid.stl`, then the dialog asks "What is this folder?".
- **AC-4** (ADD-31, ADD-55): Given the library has "Hook" with the same `hook.stl`, then the usual question comes before it is added.
- **AC-5** (ADD-62): When "Choose ..." is used in "Add folder / archive", then ZIP files are shown and can be chosen. Where the library folder is
  chosen, they are not shown.
- **AC-6** (ADD-66): After an import, after another folder was chosen, and after quitting in between and starting again, nothing unpacked
  is left.
- **AC-7** (ADD-67): Given a damaged archive, one with a password and one that needs more room than there is, then each is refused with its
  own reason, the path stays in the field, and nothing unpacked is left.
- **AC-8** (ADD-68): Given an archive with `../../evil.stl`, `a:b.stl`, `part.stl` and `Part.stl`, then nothing is written outside the
  folder for unpacking, and the last three become `a-b.stl`, `part.stl` and `Part (2).stl`.
- **AC-9** (ADD-69): Given files from 2001 in the archive, then those in the library are from 2001, too.
- **AC-10** (ADD-64, ADD-65): Given `more.zip` in the model "Hook" in Home / Kitchen, when it is chosen in "Add folder / archive", then Home / Kitchen is
  proposed, and afterwards `more.zip` is still in "Hook".
- **AC-11** (ADD-70): Given only `Hook.zip` is chosen in "Add model", then it is refused with a link to "Add folder / archive". With `hook.stl`, both
  are copied. When `Hook.zip` is added in "Edit files" of a model, then it is copied as it is.

## Technical notes

- The archive is unpacked into the folder for data that can be made again (LIB-09). From then on, the code for folders does the work.
  While it is imported, an archive therefore needs its room twice: once there and once in the library.
- The title and the category cannot be read from the path of the unpacked copy, only from that of the archive.
- Python's `extractall` keeps all files inside the target folder (checked with `../` and absolute paths), but it neither keeps dates nor
  replaces characters. So the files are written one by one.

## Decisions (user, 2026-12-30)

- **The archive is not kept in the library** (Q-490): it would double the room, and the original is still where it was.
- **An archive is treated like a folder** (Q-491), with no rules of its own. Whoever knows one import knows the other.
- **Only "Add folder / archive" takes archives** (Q-492). There, 3D Butler gets the path; in "Add model", the browser would first have to send a
  copy of an archive that can have several GB.

## Out of scope

- ZIP archives inside a chosen folder or in another archive (Q-523). They are treated as other files, as before.
- An action of its own for archives that are in the library already (Q-524): SPEC-073.
- Asking for a password. Other formats, e.g. 7z and RAR (Q-237).

## Open questions

None. Q-490 to Q-492 and Q-522 to Q-524 were answered by the user (2026-12-30); see `specs/open-questions.md`.
