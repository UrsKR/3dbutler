# SPEC-050: What is this folder? Sorting an unsorted library

- Status: Draft, for the user's review (rewritten 2026-12-25 after the user agreed to the direction; steps 20c
  and 20d). Earlier drafts: a wizard over the problems list (2026-12-21, 2026-12-23).
- Owner: (user)
- Related: SPEC-059 (files in sub-folders), SPEC-060 (splitting), SPEC-004 (ADD-01, ADD-02, ADD-07, ADD-21),
  SPEC-001 (LIB-13, LIB-16), SPEC-014 (groups), SPEC-041 (folder fixes)

## Purpose

People need 3D Butler most when their collection is unsorted. Today a rescan decides alone what each folder
is. It refuses some folders, and it gets others wrong without saying so. Instead, 3D Butler asks about the
unclear folders before it adopts them.

## User story

As a maker with an unsorted collection, I want 3D Butler to ask me what an unclear folder is, propose an answer
and move files only with my consent, so that I get a tidy library in which I still find my way without 3D
Butler.

## The two situations

- **A, the library itself is unsorted:** the user makes an existing collection the library. It may be
  reorganised only lightly.
- **B, importing an unsorted folder:** the source is only read, and the user leaves the order in the library to
  3D Butler.

## Facts

- Checked with invented folders (2026-12-25):

| Folder | Today | Reported |
|--------|-------|----------|
| Bundle: six files of four unrelated models | adopted as one model | no |
| `Dragon/STL/`, `Dragon/Supported/` | adopted as two models "STL" and "Supported" | no |
| `Lamp/` with `lamp.stl` and `images/` | adopted; `images/` neither shown nor imported | no |
| `Box/` with `box.3mf` and `Lid/lid.stl` | neither adopted nor imported | yes |

- In the library that gave the feedback, models inside models are the most frequent problem, and folders deeper
  than category and subcategory the second (Q-326; user, 2026-12-25). SPEC-048 has solved the second.
- In a tidy real collection, about two thirds of the model folders hold several differently named model files
  (checked 2026-12-25). Counting the different first words of the names does not find bundles either: the four
  folders with 8 or more are all one model with many parts, while a real sample bundle of 42 files has a single
  first word, since all its names begin with the publisher's.

## Decisions (user, 2026-12-25)

- One question, "What is this folder?", replaces the wizard over the problems list.
- Unclear folders are asked about before they are adopted.
- **Light touch** in the library: every file keeps its name and stays below the folder it was in, and every move
  needs the user's consent. A user who does not want files moved can ignore the folder, or choose one model or a
  group instead.
- Q-249: one answer for many folders, except "Several models". Q-250: no undo of a session. Q-331: "Ignore" is
  kept in a file in the folder. Q-332: clear folders are adopted right away. Q-333: bundles are
  not recognised; the user splits them (user, 2026-12-25).

## Terms

A folder is **unclear** when it has no record, is not ignored, lies in no model folder, and one of these is true:

- **U1, model inside model:** it holds model files and also has sub-folders with model files.
- **U2, split by kind of file:** it holds no model files itself, has at least two sub-folders with model files,
  and the name of each of these contains a file format known to 3D Butler (STL, 3MF, ...) or "supported" or
  "unsupported".

A folder with a model record that contains another model's record is unclear as well (**U3**).

A bundle is not recognised (Q-333): the user splits it on the model's page (SPEC-060) or in the import list
(CLN-10).

## Requirements

### Step 20c: the library

| ID | Requirement | Priority |
|----|-------------|----------|
| CLN-01 | A rescan adopts clear folders as today (ADD-01; Q-332) and does not adopt unclear ones. The rescan report and the overview say how many folders need an answer, with the action "Sort folders". Of unclear folders inside each other, only the highest counts. | Must |
| CLN-02 | "Sort folders" shows one folder at a time: its path, its files and sub-folders, why 3D Butler asks, its place in the whole ("3 of 14"), and the question "What is this folder?" with the answers of CLN-03. It also offers "Show folder", "Later" (asked again next time) and "Stop". | Must |
| CLN-03 | The answers, each with a line that says what it changes on disk: **One model** (one record; its sub-folders are part of it, SPEC-059); **Several models** (own files are split as in SPEC-060, with its page and consent; sub-folders with model files become models where they are, or are asked about if unclear); **A group** (a group record; each sub-folder with model files becomes a member, the folder's own files belong to the group); **Ignore and don't ask again**, below "Ignore" (CLN-06). "A group" is offered only when there are sub-folders with model files. In a group's member folder, only "One model" and "Ignore" are offered. | Must |
| CLN-04 | "One model" is preselected: it moves nothing and can be changed later by splitting (Q-319). Nothing happens before the user confirms an answer. | Must |
| CLN-05 | "One model", "A group" and "Ignore" can be applied to all remaining folders with the same reason (U1 to U3) at once, after a confirmation that lists them. "Several models" cannot, since every move needs its own consent (Q-249). | Should |
| CLN-06 | An ignored folder and everything below it is neither adopted, shown nor reported. This is noted in a small file in the folder, `3dbutler-ignore.json`, which can instead name single files to ignore there (built in step 20a, SPEC-060 SPL-11). "Sort folders" lists the ignored folders and files with "Ask again", which removes the note (Q-331). | Must |
| CLN-07 | For U3, "One model" removes the inner models' records and "A group" makes them members with their details kept. The confirmation names the models whose details would be lost. | Must |
| CLN-08 | Every answer is safe (LIB-16): if it fails, everything is as before and the reason is shown. | Must |
| CLN-09 | "Model folder inside another model folder" is no longer listed as a problem, since it is asked about. All other problems stay in the problems list with their fixes (SPEC-041). | Must |

### Step 20d: importing a folder

| ID | Requirement | Priority |
|----|-------------|----------|
| CLN-10 | "Import folder" applies the same test. Unclear folders are rows of their own, marked "What is this folder?", with the answers of CLN-03; "Ignore" means "Do not import". Every other row with several differently named model files can be switched from "One model" to "Several models" by the user. This replaces skipping them, and always importing U1 as a group (GRP-27). | Must |
| CLN-11 | The answers change only the copy; the source stays unchanged. For "Several models", the split is planned as in SPEC-060 and carried out while copying. | Must |

## Acceptance criteria

- **AC-1** (CLN-01): Given the four folders of the table above without records, when the library is rescanned,
  then "Lamp" and the bundle are adopted and the overview says that 2 folders need an answer.
- **AC-2** (CLN-02 to CLN-04): Given `Box/` from the table, then "One model" is preselected; when it is
  confirmed, then `Box/` has one record, no file has moved, and its page lists `lid.stl` with the part "Lid".
- **AC-3** (CLN-03): Given `Box/`, when "A group" is confirmed, then the group "Box" has the member "Lid" and
  the own file `box.3mf`, and no file has moved.
- **AC-4** (CLN-03): Given `Set/` with `a.stl`, `b.stl` and `Set/Base/base.stl`, when "Several models" is
  chosen, then the split page opens for `a.stl` and `b.stl` and nothing moves before its confirmation; going back leads to the question again.
- **AC-5** (CLN-05): Given five U1 folders, when "One model" is applied to all, then the confirmation lists them
  and each gets one record.
- **AC-6** (CLN-06): Given an ignored folder, when the library is rescanned, then it is neither adopted nor
  counted; after "Ask again" it is asked about.
- **AC-7** (CLN-07): Given a model record in `Box/` and in `Box/Lid/`, when "One model" is chosen, then the
  confirmation names "Lid"; with "A group", "Lid" keeps its details.
- **AC-8** (CLN-10, CLN-11): Given the same folders outside the library, when they are imported with the answers
  one model for "Dragon" and "Box" and several models for the bundle, then the library holds them accordingly
  and the source is unchanged.

## Out of scope

- Moving files out of the folder they are in; the user can still move models and levels (SPEC-048).
- Fixes for the other problems, beyond those of SPEC-041.
- Recognising bundles (Q-333).

## Open questions

- None (Q-248 to Q-250, Q-326, Q-327, Q-331 to Q-333 answered; see Decisions).
