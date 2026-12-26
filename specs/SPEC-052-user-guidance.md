# SPEC-052: New user experience

- Status: Partly implemented: 22a (GDE-01 to GDE-11) built 2026-12-26, check by the user open; 22b (GDE-12 to GDE-15) open. Approved (user, 2026-12-26; GDE-12 added by the user the same day; GDE-13 to GDE-15, the texts and the build steps approved by the user 2026-12-26, Q-385; roadmap step 22; first draft "User guidance", 2026-12-21; rewritten and extended by the
  sample model at the user's request, 2026-12-26)
- Owner: (user)
- Related: SPEC-011 (SET-05, first start), SPEC-001 (library structure), SPEC-002 (model record), SPEC-014 (groups),
  SPEC-036 (licenses), SPEC-050 ("What is this folder?"), SPEC-055 (What's new, NEW-05, NEW-06), SPEC-061 (dialogs)

## Purpose

Feedback from a user (2026-12-21) shows that the library's structure is not self-explanatory: "Would be nice to have a clear
indication about the expected folder structure", "Is everything inside a folder one model?". Since step 20, 3D Butler asks
about folders it is unsure of, so a long introduction is no longer needed: one dialog explains categories, models and groups. A new,
empty library also starts with a sample model, so that the user sees what a complete model looks like.

## User story

As a new user, I want to see at a glance how 3D Butler organizes my models and what a well-kept model looks like, so that I can
start without trial and error.

## Requirements

### How your library is organized

| ID | Requirement | Priority |
|----|-------------|----------|
| GDE-01 | After the library folder is chosen on first start (SET-05), a dialog "How your library is organized" is shown once, over the overview. | Must |
| GDE-02 | A link "How your library is organized" in the footer of every page, next to "What's new", opens the same dialog. It is not on the settings page. | Must |
| GDE-03 | The dialog starts from the terms the application uses, not from folders (user, 2026-12-26): it explains in one short sentence each what a category, a model and a group are, then shows with an example tree of invented names how they are stored as folders, and says that 3D Butler asks when it is unsure. | Must |
| GDE-04 | ~~Help texts at the places where questions arise.~~ Dropped: since step 20, 3D Butler asks where it is unsure (Q-256). | Withdrawn (user, 2026-12-26) |
| GDE-05 | The dialog is one page without steps and is closed with "Close" or Esc. | Must |
| GDE-06 | Existing users do not get the dialog after the update; the list of changes in "What's new" mentions it (Q-257). | Must |

### The details page explained

| ID | Requirement | Priority |
|----|-------------|----------|
| GDE-12 | New users also get an explanation of the details page: what can be edited in place and how (labels, category, keywords, name), files, 3D view (GDE-13 to GDE-15). It uses the sample model 3DBenchy or, if that is not in the library, the first model of the user's library. | Must |
| GDE-13 | The explanation is a small box "How this page works" in the lower right corner of a model's details page, closed with "Close" or Esc. It does not block the page. While it is open, every place where a click edits is highlighted and shows its pen icon, so that the box needs no arrows. | Must |
| GDE-14 | The dialog "How your library is organized" has a button "Show me a model", which opens the page of 3DBenchy or, without it, of the first model by title, with the box. In a library without models there is no button. | Must |
| GDE-15 | A new user who has not seen the box gets it once, on the first details page of a model they open. Existing users do not; they reach it through the footer and the button of GDE-14. | Must |

### Texts (approved by the user 2026-12-26)

Dialog "How your library is organized":

> - A **model** is one thing you print, with all its files: CAD sources, printable files, pictures.
> - A **category** sorts your models, like "Home" or "Home / Kitchen".
> - A **group** holds models that belong together, like the parts of a shelf system.
>
> On your disk, each of them is a folder:
>
> ```
> Home                    category
>   Kitchen               category
>     Lid rack            model
>       Lid rack.stl
>   Shelf system          group
>     Bracket             model
>     Board               model
> ```
>
> If 3D Butler is unsure what a folder is, it asks you.
>
> *(only with the sample model)* We added a sample model, 3DBenchy, so that you can look around.

Box "How this page works":

> - Click what is highlighted to change it: name, category, keywords, creator and the other details.
> - The pen at "Files" adds, names and deletes files.
> - Turn the 3D view with the mouse, zoom with the wheel.
> - The icons in a file's row show it in the 3D view or open it in its program.

### Sample model

| ID | Requirement | Priority |
|----|-------------|----------|
| GDE-07 | On first start, if the chosen library folder is new or empty, a sample model is added without asking (Q-383). The dialog of GDE-01 then says so in one sentence. A folder that already holds anything visible gets no sample model; hidden files and those of the system (`.DS_Store`, `Thumbs.db`, `desktop.ini`) do not count. The first-start page says that a new or empty directory gets a sample model. Not in a run with `--library`. | Must |
| GDE-08 | The sample model is 3DBenchy as one 3MF file, unchanged from its publisher, with every field filled: title, category, description, keywords, creator, license and source link (Q-384). | Must |
| GDE-09 | The sample model is an ordinary model: it can be edited, moved and deleted, and 3D Butler never adds it again. It has the same ID in every library, so that it is found under any name (GDE-14). | Must |
| GDE-10 | The file is part of the application; adding it needs no internet access. | Must |
| GDE-11 | If the sample model cannot be written, the library is opened all the same and a message says why. | Must |

Content of the sample model (Q-384):

| Field | Value |
|-------|-------|
| Title | 3DBenchy |
| Category | 3D Printing / Benchmarks |
| Description | A small boat for testing and calibrating 3D printers. Probably the most printed 3D model of all. (This is an example, edit or delete it as you like.) |
| Keywords | benchmark, calibration, sample |
| Creator | Daniel Norée, Paulo Kiefe |
| License | CC0 1.0 |
| Source link | https://www.3dbenchy.com/ |

## Facts checked (2026-12-26)

- The license page of the official site says: "#3DBenchy by CreativeTools is licensed under a Creative Commons CC0 1.0 Universal
  license"; attribution is not required (https://www.3dbenchy.com/license/). The site also calls it "in the Public Domain".
  The license field therefore says "CC0 1.0". The site names Daniel Norée and Paulo Kiefe as the creators.
- The site says nothing about a trademark in the name. To verify before release.
  Checked again when preparing step 22: neither the license page nor the reports found on the web about the change to CC0
  mention a trademark. CC0 itself does not cover trademarks. The trademark registers were not searched.
  The name is kept (user, 2026-12-26); a search in the registers, e.g. TMview, is to be done before the release.
- The publisher's repository (https://github.com/CreativeTools/3DBenchy, linked from the site) holds the model as
  `Single-part/3DBenchy.3mf` (3.1 MB) and `Single-part/3DBenchy.stl` (11.3 MB). The 3MF file is used, since it adds less to every download. The
  repository itself has no license file; the statement of the site applies.
- Verified (2026-12-26): the 3MF file holds one body in millimeters (60 x 31 x 48 mm, 225,154 triangles), is shown well in the
  3D view within two seconds and gets a thumbnail; "CC0 1.0" is recognized and shown with its button. SHA-256 of the file:
  `74ec6ee3dba54a4973bad319c13e4d7df20a860ef82209912adceedeb8e8e643`.

## Acceptance criteria

- **AC-1** (GDE-01, GDE-05): Given a first start, when the library folder is saved, then the overview appears with the dialog;
  after closing it and restarting, it does not appear again.
- **AC-2** (GDE-02): Given any page, when the user clicks "How your library is organized" in the footer, then the dialog opens.
- **AC-3** (GDE-06): Given settings of an earlier version, when 3D Butler starts, then the dialog is not shown.
- **AC-4** (GDE-07, GDE-08): Given a first start with an empty folder, then the library holds "3DBenchy" in
  "3D Printing / Benchmarks", the dialog mentions it, its page shows all fields, and the license links to its text.
- **AC-5** (GDE-07): Given a first start with a folder that does not exist yet, then it is created and gets the sample model.
- **AC-6** (GDE-07): Given a first start with a folder that holds a model folder, then nothing is added and
  the dialog does not mention a sample.
- **AC-7** (GDE-09): Given the sample model is deleted, when 3D Butler is restarted, rescans or is updated, then it stays gone.
- **AC-8** (GDE-07): Given existing settings, when the library folder is changed to an empty one, then no sample is added.

- **AC-9** (GDE-13, GDE-14): Given a new library with 3DBenchy, when the user clicks "Show me a model", then its page
  opens with the box and the highlighted places; a click on "Creator" edits it while the box stays; after "Close" nothing is
  highlighted.
- **AC-10** (GDE-15): Given a new user who closed the first dialog, the first details page shows the box, the next one
  does not, also after a restart. Given settings of an earlier version, no details page shows it by itself.

## Build steps

- **22a:** the dialog "How your library is organized" and the sample model (GDE-01 to GDE-11).
- **22b:** the explanation of the details page (GDE-12 to GDE-15).

## Out of scope

- A full manual, video tutorials or a tour over several steps.
- A sample group.
- Other languages (SPEC-042, deferred).

## Open questions

None. Q-255 to Q-257 and Q-383 to Q-385 are answered (user, 2026-12-26); see `specs/open-questions.md`.
