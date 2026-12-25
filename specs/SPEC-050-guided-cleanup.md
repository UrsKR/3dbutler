# SPEC-050: What is this folder? Sorting an unsorted library

- Status: Implemented (approved by the user, 2026-12-25), step 20c built and checked by the user
  2026-12-25; step 20d built and checked by the user 2026-12-25; step
  20e built and checked by the user 2026-12-25; step 20f, added by the user, built and checked by the
  user the same day; step 20g, the review of the user interface (CLN-19 to CLN-22), built and checked by the
  user 2026-12-25; Q-344 to Q-351 answered (rewritten 2026-12-25 after the user agreed to the direction; steps 20c
  to 20e; Q-334 to Q-337 answered the same day). Earlier drafts: a wizard over the problems list (2026-12-21, 2026-12-23).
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

| Folder | Before step 20b | Reported |
|--------|-------|----------|
| Bundle: six files of four unrelated models | adopted as one model | no |
| `Dragon/STL/`, `Dragon/Supported/` | adopted as two models "STL" and "Supported" | no |
| `Lamp/` with `lamp.stl` and `images/` | adopted; `images/` neither shown nor imported | no |
| `Box/` with `box.3mf` and `Lid/lid.stl` | neither adopted nor imported | yes |

  Since step 20b, `images/` belongs to "Lamp"; the other three are unchanged.
- A single loose file makes a whole category unclear (checked with invented folders, 2026-12-25): `Minis/` with
  `dice.stl` and the folders `Orc/`, `Elf/` and `Troll/` looks to 3D Butler exactly like `Box/`.
- "STEP" is a file format as well as a word: "Doorstep" and "Step stool" contain it.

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
- Q-249, Q-336, Q-340: no answer for many folders at once; every folder is answered by itself (user, 2026-12-25,
  after trying it in step 20c). Q-250: no undo of a session. Q-331: "Ignore" is
  kept in a file in the folder. Q-332: clear folders are adopted right away. Q-333: bundles are
  not recognised; the user splits them (user, 2026-12-25).
- Q-334: combining can also be started by hand. Q-335: nothing is preselected for U1. Q-337: three steps, 20c to 20e (user, 2026-12-25).

- Q-338 to Q-343, step 20d (user, 2026-12-25): a loose model file does not keep a U4 folder from being asked about;
  part names survive combining; the title is the folder's name; the link stands in the overview; ignored files and
  folders are listed in the settings, not in the overview or in the top bar.

## Terms

A folder is **unclear** when it has no record, is not ignored, lies in no model folder, and one of these is true:

- **U1, model inside model:** it holds model files and also has sub-folders with model files.
- **U2, split by kind of file:** it holds no model files itself, has at least two sub-folders with model files,
  and the name of each of these contains, as a whole word, a file format known to 3D Butler (STL, 3MF, ...) or
  "supported", "unsupported" or "presupported"; the plural ("STLs") counts too. "Doorstep" does not count, and "Step stool" next to "Doorstep" is not U2.

**Not unclear:** a folder without a record that has loose model files and already holds models or groups with a
record, at any depth. It is a category level; it stays in the problems list with "Create model folder(s)" for the
loose files (SPEC-041), so that no answer can turn a sorted category into one model.

A folder with a model record that contains another model's record is unclear as well (**U3**). So is a folder like U2 whose
sub-folders have already been adopted as models, all or some (**U4**), unless the user chose to keep them separate
(CLN-12). Files directly in a U4 folder do not matter, model files included: the names show that it is no category
(Q-338).

Details settled while building step 20c (2026-12-25): the sub-folders of U1 may lie at any depth. After "Several models" for U2, a note in the file of
CLN-06 keeps it from being asked about again. Models made by an answer get the keyword "auto-adopted" like those of a
rescan, since their details are missing as well. Answers other than "Ignore" that lose details (CLN-07) lead
to a confirmation page; "A group" for U3 names the outer model's details that a group cannot hold.

A bundle is not recognised (Q-333): the user splits it on the model's page (SPEC-060) or in the import list
(CLN-10).

## Requirements

### Step 20c: the library

| ID | Requirement | Priority |
|----|-------------|----------|
| CLN-01 | A rescan adopts clear folders as today (ADD-01; Q-332) and does not adopt unclear ones. The rescan report and the overview say how many folders are unclear, with a link to the questions (worded by CLN-22). Of unclear folders inside each other, only the highest counts. | Must |
| CLN-02 | The page of the questions shows one folder at a time: its path, its files and sub-folders, why 3D Butler asks, its place in the whole ("3 of 14"), and the question "What is this folder?" with the answers of CLN-03. It also offers "Show folder", "Later" (asked again next time) and "Stop". | Must |
| CLN-03 | The answers, each with a line that says what it changes on disk: **One model** (one record; its sub-folders are part of it, SPEC-059); **Several models** (own files are split as in SPEC-060, with its page and consent; sub-folders with model files become models where they are, or are asked about if unclear; a single own file, as `box.3mf`, gets a folder of its name); **A group** (a group record; each sub-folder with model files becomes a member, the folder's own files belong to the group); **Ignore and don't ask again**, below "Ignore" (CLN-06). "A group" is offered only when there are sub-folders with model files. In a group's member folder, only "One model" and "Ignore" are offered. | Must |
| CLN-04 | For U1 nothing is preselected, since "One model" would be wrong for a category with a loose file; the page shows the number of sub-folders with model files and their names (Q-335). For U2 and U3, "One model" is preselected: it moves nothing and can be changed later by splitting (Q-319). Nothing happens before the user confirms an answer. | Must |
| CLN-05 | ~~One answer for all remaining folders with the same reason.~~ | Withdrawn (user, 2026-12-25): the risk of a mistake is too high. Every folder gets its own answer, in the library and for U4 (Q-340). |
| CLN-06 | An ignored folder and everything below it is neither adopted, shown nor reported. This is noted in a small file in the folder, `3dbutler-ignore.json`, which can instead name single files to ignore there (built in step 20a, SPEC-060 SPL-11). The settings list the ignored files and folders, and the folders whose models are kept separate (CLN-03 for U2, CLN-12), with "Ask again", which removes the note (Q-331, Q-343); the section is shown only when there is something in it. The message after ignoring or keeping separate says so. | Must |
| CLN-07 | For U3, "One model" removes the inner models' records, keeping the part names given there (Q-339), and "A group" makes them members with their details kept. The confirmation names the models whose details would be lost. | Must |
| CLN-08 | Every answer is safe (LIB-16): if it fails, everything is as before and the reason is shown. | Must |
| CLN-09 | "Model folder inside another model folder" (the three texts of SPEC-004 D-16) is no longer listed as a problem where it is asked about. All other problems stay in the problems list with their fixes (SPEC-041). | Must |

### Step 20d: combining models

| ID | Requirement | Priority |
|----|-------------|----------|
| CLN-12 | For U4 (`Dragon/` with the models "STL" and "Supported"), the question is "Do these belong together?", with the answers **One model** (preselected), **A group** and **Keep them separate** (not asked again; noted in the file of CLN-06). Until it is answered, the models stay in the library as they are. "One model" moves no file: the models' records are replaced by one for the folder, and the former models become parts (SPEC-059); part names the user gave stay, other files get the sub-folder's (Q-339). A page shows the result before anything changes: the title, which is the folder's name (Q-341), the files with their parts, and the details. Keywords and source links are joined. For description, creator and license, a single value is taken over; where the models differ, the user chooses. The new record has the earliest "Added" date and the first chosen thumbnail. | Must |
| CLN-13 | The same page can be opened by the user with the link "Combine into one model" in the overview, when a category level is selected and nothing else is filtered. It is offered only when the level holds nothing but models, at least two, directly in its sub-folders (Q-342), and always combines all of them. It is the counterpart of "Split into models" (Q-334). | Should |

### Step 20e: importing a folder

| ID | Requirement | Priority |
|----|-------------|----------|
| CLN-10 | "Import folder" applies the same test. Unclear folders are rows of their own, marked "What is this folder?", with the answers of CLN-03; "Ignore" means "Do not import". Every other row with several differently named model files can be switched from "One model" to "Several models" by the user. This replaces skipping them, and always importing U1 as a group (GRP-27). | Must |
| CLN-11 | The answers change only the copy; the source stays unchanged. For "Several models", the split is planned as in SPEC-060 and carried out while copying. | Must |

**Before step 20e** (checked with invented folders, 2026-12-25): in the list, `Box/` and `Minis/` (U1) were "Not imported", with
everything in them; `Dragon/` (U2) gives two models "STL" and "Supported"; a bundle is one row and one model. When `Box/`
or `Minis/` is the chosen folder itself, it is always imported as a group; a chosen `Dragon/` gives the list of its two
sub-folders. `3dbutler-ignore.json` in the source has no effect, and of a model record in the source, the
creator and keywords are not taken over.

Added after the user's answers to Q-344 to Q-347 (user, 2026-12-25):

| ID | Requirement | Priority |
|----|-------------|----------|
| CLN-14 | Each unclear row of the list has a selection field with its answers, preselected as in CLN-04 and CLN-12. The import takes the rows that are ticked and answered. Afterwards the list is shown again with the remaining rows: those without an answer, those not ticked and those that failed, with the reason. Rows answered with "Do not import" leave the list. This repeats until the list is empty or the user stops (Q-344). 3D Butler remembers what is done only until it is closed or another folder is chosen. | Must |
| CLN-15 | "Several models" in the list uses the split proposed from the file names (SPL-02), without a page to edit it. The row shows the resulting models before the import. Once, in a clearly visible place above the list and not in every row, the page says that models can be split or combined later in the library, and that the source stays unchanged (Q-344, Q-345). | Must |
| CLN-16 | Files and folders ignored in the source (CLN-06) are not imported; the page names them under "Not imported" (Q-347). | Must |
| CLN-18 | If the folder entered at the top of the page is itself unclear, the page asks "What is this folder?" for it, with the same answers and preselection; it is no longer always imported as a group (GRP-27) or shown as a list of its sub-folders (Q-346). | Must |

Details settled while building step 20e (2026-12-25):

- A folder with loose model files that already holds models with a record is asked about as U1 when importing. In the
  library it stays in the problems list, but an import would leave everything in it out.
- "Several models" for an unclear folder imports the models of its own files and its clear sub-folders. Unclear
  sub-folders and groups in it come back as rows of their own.
- Files that belong to none of the models, and sub-folders without model files, are not imported with "Several models"; the
  row and the result name them. In the library they stay where they are.
- If the models of "Several models" are named after kinds of files, the note of CLN-03 is written in the library, so
  that they are not asked about again.
- A row is imported completely or not at all (ADD-45).
- A folder with a group record is a row with "A group" as its only answer. Its details follow in step 20f.
- When the list is imported as one group (GRP-28), each row can only be one model or not be imported (CLN-03).
- For the chosen folder itself (CLN-18), its title becomes a level of the category with "Several models". "Do not import"
  is not offered, since the page has "Cancel". When importing into a group, "One model" is the only answer (MEM-04).
- "Update list" keeps the ticks and answers. "Show all folders again" starts from the beginning.

### Step 20f: taking over details when importing

Added by the user (2026-12-25, Q-347). The "Added" date is that of the import (Q-348). A model whose details are taken over does not
get the keyword "auto-adopted", which marks models whose details are missing (Q-349).

| ID | Requirement | Priority |
|----|-------------|----------|
| CLN-17 | When an imported folder has a model record, the new model takes over its title, description, creator, license, keywords, source links, part names and chosen thumbnail. A group record is taken over in the same way, and its folder is imported as a group. The new records get IDs of their own. The category comes from the import as before. A record that cannot be read is reported, and the folder is imported without its details. The source stays unchanged. | Must |

Approved (user, 2026-12-25); what each answer does with the details follows the library:

- **One model**, a folder with a record: its details. Models inside it lose theirs, except for the part names given
  there, as in CLN-07.
- **One model**, several models named after kinds of files (U4): combined as in CLN-12. If description, creator or license differ,
  that detail is left empty, and the result names the model and what was left out (Q-350).
- **Several models:** each model made from the files of a folder with a record gets that record's details; part names and
  thumbnail follow their files (SPL-07). Sub-folders with a record of their own keep their details.
- **A group:** members with a record keep their details. If the folder itself has a model record, the group takes over title,
  description, thumbnail and the part names of its own files, as in the library.
- Title: the record's title instead of the folder name, also for the new folder (LIB-05). For the chosen folder itself it is
  the proposal in the field "Title", and what the user enters there counts.
- Keywords take the spelling the library already uses (KEY-04a). Unknown fields are kept (MOD-07).
- Part names and the thumbnail follow a file whose name has to be changed when copying (LIB-05).
- Models without a record in the same import get "auto-adopted" as before; the result says how many models came with
  their details.
- Details are always taken over; the list says which folders bring them along (Q-351).
- Settled while building step 20f (2026-12-25): if the files of a folder with a record give a single model with "Several models", it
  gets the record's title. The source links of a model with a record come from the record only, not from its link files
  again. Values of a wrong kind in a record are left out.

### Review of the user interface

Decided by the user after seeing all sub-steps of step 20 (2026-12-25, Q-352 to Q-359; the split page: SPEC-060 SPL-12 to SPL-15).

| ID | Requirement | Priority |
|----|-------------|----------|
| CLN-19 | "Import folder": the introduction has two sentences. "Import as one group" and "Category for all" are in a section "Options" that is closed unless one of them is in use. After an import, "To the overview" stands below the list of what is left; "Import another folder" is removed (Q-355). | Must |
| CLN-20 | The page before details are lost is titled "Make Vase one model?" with the button "Make it one model", or "Make Vase a group?" with "Make it a group" (Q-356). | Must |
| CLN-21 | File and folder names have the size of the text around them in the settings, in the import result and on the split page (Q-357). | Must |
| CLN-22 | The notice in the overview says "3D Butler is not sure about 6 folders. Tell it what they are", in the colour of hints; the last page of the questions is named accordingly (Q-353). | Must |

## Acceptance criteria

- **AC-1** (CLN-01): Given the four folders of the table above without records, when the library is rescanned,
  then "Lamp" and the bundle are adopted and the overview says that 3D Butler is not sure about 2 folders.
- **AC-2** (CLN-02 to CLN-04): Given `Box/` from the table, then nothing is preselected; when "One model" is chosen and
  confirmed, then `Box/` has one record, no file has moved, and its page lists `lid.stl` with the part "Lid".
- **AC-3** (CLN-03): Given `Box/`, when "A group" is confirmed, then the group "Box" has the member "Lid" and
  the own file `box.3mf`, and no file has moved.
- **AC-4** (CLN-03): Given `Set/` with `a.stl`, `b.stl` and `Set/Base/base.stl`, when "Several models" is
  chosen, then the split page opens for `a.stl` and `b.stl` and nothing moves before its confirmation; going back leads to the question again.
- **AC-5** (CLN-05): Withdrawn with CLN-05.
- **AC-6** (CLN-06): Given an ignored folder, when the library is rescanned, then it is neither adopted nor
  counted; after "Ask again" it is asked about.
- **AC-7** (CLN-07): Given a model record in `Box/` and in `Box/Lid/`, when "One model" is chosen, then the
  confirmation names "Lid"; with "A group", "Lid" keeps its details.
- **AC-9** (CLN-12): Given `Dragon/` with the models "STL" (creator A, keyword "red") and "Supported" (creator B,
  keyword "big"), when the user chooses "One model" and creator A, then "Dragon" is one model with both files in
  their places, the parts "STL" and "Supported", creator A and both keywords. With "Keep them separate", it is
  not asked about again.
- **AC-8** (CLN-10, CLN-11): Given the same folders outside the library, when they are imported with the answers
  one model for "Dragon" and "Box" and several models for the bundle, then the library holds them accordingly
  and the source is unchanged.
- **AC-10** (CLN-14): Given a list of four folders, when one is answered "Several models", one "Do not import", one
  has no answer and one is not ticked, then the first is imported and the list is shown again with the last two.
- **AC-11** (CLN-18): Given `Box/` is entered as the folder to import, then the page asks "What is this folder?" with
  nothing preselected, and nothing is imported without an answer.
- **AC-12** (CLN-15): Given a list with several unclear folders, then the hint that models can be split or combined
  later is shown once, above the list.
- **AC-13** (CLN-16): Given an ignored folder and an ignored file in the source, then neither is imported and both are
  named under "Not imported".
- **AC-14** (CLN-17): Given a folder with a model record (title, creator, keywords, a part name, a chosen thumbnail) in the
  source, when it is imported from a list, then the new model has these details, an ID of its own, the import's date
  as "Added" and no keyword "auto-adopted"; the source is unchanged.
- **AC-15** (CLN-17): Given a folder whose record cannot be read, when it is imported, then the model is created without
  details and the result names the folder.

## Out of scope

- Moving files out of the folder they are in; the user can still move models and levels (SPEC-048).
- Fixes for the other problems, beyond those of SPEC-041.
- Recognising bundles (Q-333).

## Open questions

- None. Q-334 to Q-343 are answered (see Decisions and `open-questions.md`).
