# SPEC-052: New user experience

- Status: Approved (user, 2026-12-26; GDE-12 added by the user the same day, its form to be refined before step 22 starts, Q-385; roadmap step 22, built after step 25; first draft "User guidance", 2026-12-21; rewritten and extended by the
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
| GDE-12 | New users also get an explanation of the details page: what can be edited in place and how (labels, category, keywords, name), files, 3D view. It uses the sample model 3DBenchy or, if that is not in the library, the first model of the user's library. Form and moment: Q-385. | Must |

### Sample model

| ID | Requirement | Priority |
|----|-------------|----------|
| GDE-07 | On first start, if the chosen library folder is new or empty, a sample model is added without asking (Q-383). The dialog of GDE-01 then says so in one sentence. A folder that already holds anything visible gets no sample model. | Must |
| GDE-08 | The sample model is 3DBenchy as one 3MF file, unchanged from its publisher, with every field filled: title, category, description, keywords, creator, license and source link (Q-384). | Must |
| GDE-09 | The sample model is an ordinary model: it can be edited, moved and deleted, and 3D Butler never adds it again. | Must |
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
- The publisher's repository (https://github.com/CreativeTools/3DBenchy, linked from the site) holds the model as
  `3DBenchy.3mf` (3.1 MB) and `3DBenchy.stl` (11.3 MB). The 3MF file is used, since it adds less to every download. The
  repository itself has no license file; the statement of the site applies.
- To verify when building: that the 3MF file is shown well in the 3D view and gets a thumbnail.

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

## Out of scope

- A full manual, video tutorials or a tour over several steps.
- A sample group.
- Other languages (SPEC-042, deferred).

## Open questions

- Q-385: form of the explanation of the details page (hints pointing at its parts, or a dialog), when it appears, and whether
  existing users can call it up. To be refined after step 25, when the page has its final form.

Q-255 to Q-257, Q-383 and Q-384 are answered (user, 2026-12-26); see `specs/open-questions.md`.
