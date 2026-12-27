# Vision and constraints

- Status: Implemented (approved by the user 2026-12-27; Q-484 and Q-486 are in version 1.4.11)
- Replaces: SPEC-000 (see `id-map.md`)
- Based on: `docs/adr/ADR-0001-technology-stack.md`
- Related: all other areas. They are not repeated here; this spec says what holds for all of them.

## Vision

3D Butler looks after a personal collection of 3D printing models. It turns a folder full of downloads into a library that can
be looked through and searched: a model has a picture and can have keywords, a source and a license, and its files open with
one click, e.g. in the slicer.

## Users

One person on their own computer who prints models, downloaded or designed by themselves. No knowledge of programming is
needed.

## Glossary

Words with the same meaning in all areas. What only one area needs is explained there.

| Term | Meaning | More in |
|------|---------|---------|
| Library | All models that 3D Butler looks after, in one folder, the library folder. | Library, records and deleting |
| Model | One thing to print, e.g. "Cable clip", with its files and what is noted about it. It has a folder of its own, the model folder. | Library, records and deleting |
| Record | The file in a model or group folder in which 3D Butler keeps what is noted about the model or group. | Library, records and deleting |
| Group | Several models that belong together, e.g. the parts of a shelf system. They are its members. | Groups |
| Category | Where a model or group is in the library, e.g. `Home / Kitchen`. It is the same as the folders above it. | Categories |
| Keyword | A word that the user gives a model in order to find it again. | Keywords |
| Model file | A CAD file or a printable file. All others are other files. | File types |
| CAD file | A file in which the model is designed and can be changed, e.g. from FreeCAD. | File types |
| Printable file | A file that a slicer opens, e.g. STL or 3MF. | File types |
| Slicer | The program that makes instructions for the printer from a printable file. It is not part of 3D Butler. | File types |
| Source link | The address of the page on which the model was published. | Details pages and editing |
| Foundry | A website on which models are published. | Details pages and editing |
| Overview | The page that shows all models and groups and on which they are searched. | Overview |
| Details page | The page of a single model or group. | Details pages and editing |

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| NFR-01 | Everything works without internet access. 3D Butler loads nothing from the internet; all its pages, scripts and pictures come with it. Only links that the user clicks lead there. | Must |
| NFR-03 | 3D Butler sends no data to anyone, neither about the library nor about how it is used. | Must |
| NFR-04 | 3D Butler runs on macOS, Windows and Linux, with the same functions. What must differ is named in the areas, e.g. closing the window (WIN-04). | Must |
| NFR-05 | The library can be used without 3D Butler: it consists of ordinary folders with meaningful names, unchanged model files and records that can be read as text. | Must |
| NFR-06 | No file of the user is deleted without a question before, and none is overwritten. | Must |
| NFR-08 | With 1,000 models, the overview, a search and a filter are shown within a second, and a rescan takes a few seconds at most, on a usual computer. | Should |
| NFR-09 | Files of 250 MB and models with 100 files can be used like all others. | Must |
| NFR-10 | Names of folders and files with spaces, umlauts and characters such as `&`, `+` and `'` work on all systems. | Must |
| NFR-11 | All texts are in English and grammatically correct. In particular, they fit the number: "1 model", "2 models", "0 models". | Must |
| NFR-12 | After an update, the new version is seen at once, without loading the page anew by hand. | Must |
| NFR-13 | Paths within the library or another chosen folder are shown with "/" on all systems, e.g. `Home/Shelf`. Complete paths are shown as the system writes them. | Must |

## Acceptance criteria

| ID | For | Given / When / Then |
|----|-----|---------------------|
| AC-VIS-01 | NFR-01, NFR-03 | Given no internet access, then the overview, the details page with its 3D view, and the settings work as usual. None of these pages asks for anything from another address than that of 3D Butler. |
| AC-VIS-02 | NFR-05 | Given a library made with 3D Butler, when it is opened in the file manager, then every model is found by its category and title, its files open as usual, and its title and keywords can be read in the record. |
| AC-VIS-03 | NFR-08 | Given 1,000 models with three files each, when the overview is opened, searched and filtered by a keyword, then each result is there within a second. |
| AC-VIS-04 | NFR-09 | Given an STL file of 250 MB, then its page is shown at once, and the 3D view follows as soon as the file is loaded. Given a model with 100 files, then its page lists all of them. |
| AC-VIS-05 | NFR-10 | Given `Home/Küche & Bad/Max' clip + holder/`, when it is read, renamed, moved and previewed, then all of this works, and the names are shown unchanged. |
| AC-VIS-06 | NFR-11 | Given one model, two models and none, then the messages say "1 model", "2 models" and "0 models". |
| AC-VIS-07 | NFR-12 | Given an open page of the previous version, when 3D Butler has been updated and started and a page is opened, then it has the look and functions of the new one. |
| AC-VIS-08 | NFR-13 | Given Windows, then the overview shows `Home/Shelf`, and "More information" the complete path with `\`. |

## Decisions

- **One user, one computer:** no accounts, no access from other computers (RUN-02), no synchronisation.
- **The files are the truth, not a database,** so that nothing is lost if 3D Butler is no longer used (NFR-05, LIB-04).
- **3D Butler consists of web pages in a window of its own.** So it looks and works the same on all systems, and the 3D view
  is possible with little effort (ADR-0001, ADR-0004).
- **English only for now.** Further languages are deferred (SPEC-042).
- **No minimum version of the systems is promised.** Tested are the versions that GitHub offers (XPT-01). Older ones may
  work.

## Technical notes

- What differs between the systems, e.g. opening files and the places of settings and launchers, is kept together in the code
  (`system.py`, `launchers.py`, `dock.py`).
- NFR-12: scripts and style sheets have an address that changes with their content.
- NFR-11: numbers with nouns are written by `threedbutler.text.plural`.
- Measured on 2026-12-27 on the developer's Mac, with a generated library of 1,002 models: overview 0.4 s, search and keyword
  0.1 s, rescan 1 s; page of a model with 150 files 0.2 s; 3D view of an STL file of 262 MB after 7 s.
- To verify: whether the web views that show the window (WebView2, WebKit, Qt) contact their makers on their own. NFR-01 and
  NFR-03 speak of what 3D Butler itself does.

## Out of scope

- Slicing, controlling printers and keeping a list of prints.
- Changing CAD files or 3D files.
- Loading models or information about them from websites.
- Several users, and the same library on several computers at the same time.

## Open questions

None. Q-484 to Q-486 were answered by the user (2026-12-27); see `specs/open-questions.md`.
