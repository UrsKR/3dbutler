# SPEC-060: Splitting a model into several models

- Status: Implemented (step 20a, 2026-12-25; covered by `tests/test_step_20a.py` and `tests/ui/test_ui_20a.py`;
  approved and checked by the user, "good for now"). The user interface is reviewed at the end of step 20
- Owner: (user)
- Related: SPEC-050 (the answer "Several models"), SPEC-041 (FIX-01), SPEC-043 (own files into member
  folders), SPEC-001 (LIB-05, LIB-16), SPEC-014 (groups)

## Purpose

A folder with files of several unrelated models, such as a reward bundle of 20 miniatures, is adopted as one
model, and nothing reports it. The user needs a way to turn it into separate models.

## User story

As a maker with bundles in one folder, I want to split such a model into the models it really holds, after
checking and correcting the proposal, so that I can find, tag and print each one.

## Facts

- FIX-01 groups files by their exact name without extension. Checked with invented files (2026-12-25): for
  `goblin`, `goblin_supported`, `orc_body`, `orc_arm`, `knight`, `wizard` it proposes 6 models instead of 4.
- No rule on names finds the right answer in all cases, so the user can always correct the proposal.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| SPL-01 | The details page of a model offers "Split into models" when the proposal of SPL-02 has at least two models. It is not offered for a member of a group, whose folder cannot hold models of its own (GRP-10). | Must |
| SPL-02 | It opens a page with the proposed models and their files. The model files directly in the folder are grouped in one of two ways, which the user can switch: "By name" (preselected): files with the same name without extension belong together, and so does a file whose name continues another file's name after a space, `_`, `-`, `.` or `(` (`goblin_supported` joins `goblin`); "By first word": files whose names start with the same word belong together (`orc_body` and `orc_arm`). Case is ignored. Other files join the model whose name they share. | Must |
| SPL-03 | The user can correct the proposal: change a model's name, combine selected models into one, and move a file to another model or to a new one. A model file can also be set to **Ignore and don't ask again** ("Separate models", SPL-11) or stay as the group's own ("A group"). | Must |
| SPL-04 | The user chooses the result: "Separate models" (preselected), where the folder becomes a category level, or "A group", where the folder becomes a group with the new models as members and the remaining files as its own files. | Must |
| SPL-05 | Each new model gets a folder of its name (LIB-05) inside the present folder. Files are moved there and keep their names. Sub-folders are not touched. | Must |
| SPL-10 | With "Separate models", the page asks for every other file that belongs to no model, one by one or for all together (Q-328): **Leave** (preselected; it stays and is reported as today), **Move to** one of the models, **Copy to every model** (none stays in the folder itself), **Ignore and don't ask again** (SPL-11) or **Delete** (for good, as in SPEC-029). "Leave", "Copy" and "Delete" are not offered for model files. | Must |
| SPL-11 | An ignored file stays where it is and is noted by name in `3dbutler-ignore.json` in its folder. A rescan treats it as if it were not there: it is not reported, and an ignored model file makes its folder neither a model nor unclear (SPEC-050 U1). The problems list ends with a section "Ignored", shown whenever there are ignored files, with "Ask again" for each, which removes the note. SPEC-050 CLN-06 extends the same file to whole folders. | Must |
| SPL-06 | Before anything changes, the page shows the new folders and which file goes where; which files are copied, ignored or deleted; only "Split" with that list in view starts the change. "Cancel" changes nothing. | Must |
| SPL-07 | Each new model takes over the details of the old one: description, keywords, creator, licence and source links; part names and the chosen thumbnail follow their files (Q-329). The old model's record is removed, or replaced by the group record, which takes its title and description. | Must |
| SPL-08 | The change is safe (LIB-16): if a step fails, or a file has changed since the page was opened, everything is as before and a message names the reason. Files are deleted last, after everything else has succeeded; if one cannot be deleted, it stays and the message names it. | Must |
| SPL-09 | Afterwards the overview shows the category level with the new models, or the new group's page opens. | Must |

## Acceptance criteria

- **AC-1** (SPL-01, SPL-02): Given model "Bundle" with the six files above, then "By name" proposes goblin (2
  files), knight, orc_arm, orc_body and wizard; "By first word" proposes goblin, knight, orc and wizard.
- **AC-2** (SPL-03): Given "By name", when the user combines orc_arm and orc_body as "Orc", then the list shows
  one model "Orc" with both files.
- **AC-3** (SPL-04, SPL-05, SPL-07): Given "Bundle" in Minis with creator and licence, when it is split into
  separate models, then `Minis/Bundle/goblin/` holds `goblin.stl` and `goblin_supported.stl` under their old
  names, "goblin" has that creator and licence and the category Minis / Bundle, and there is no model "Bundle".
- **AC-4** (SPL-04): Given the same with `readme.txt`, when it is split as a group, then the group "Bundle" has
  the new models as members and `readme.txt` as its own file.
- **AC-5** (SPL-06): When the user cancels, nothing on disk has changed.
- **AC-6** (SPL-08): Given a file that cannot be moved, then all files are back in their place, the old record is
  unchanged and the message names the file.
- **AC-8** (SPL-10): Given "Bundle" with `license.txt`, `offer.pdf` and `notes.txt`, when they are set to "Copy to
  every model", "Delete" and "Ignore", then every new model has `license.txt` and
  `Bundle/` itself has none, `offer.pdf` is gone, and
  `notes.txt` is still in `Bundle/` and not reported.
- **AC-9** (SPL-03, SPL-11): Given "Bundle" with `test_print.stl` set to "Ignore and don't ask again", when it is
  split into separate models and the library is rescanned, then `test_print.stl` is still in `Bundle/`, `Bundle/`
  is a category level, and nothing is reported; after "Ask again", the folder is reported again.
- **AC-7** (SPL-01): Given a model with one file name in two formats, or a member of a group, then "Split into
  models" is not offered.

## Notes from building (2026-12-25)

- A name that is already taken, by another new model or in the folder, is refused with a message instead of
  getting a ` (2)`, so that the page shows the real folder names; proposed names are free from the start.
- Splitting needs at least two models, or one when a model file stays in the folder (ignored or the group's own).
- When two levels are merged (SPEC-048 DEP-22), their ignore notes are joined and are no name clash.

## Out of scope

- Files in sub-folders (SPEC-059); splitting a member of a group.
- Combining several models into one.

## Open questions

- Q-328: answered: the user is asked; model files can be ignored too (SPL-03, SPL-10, SPL-11) (user, 2026-12-25).
- Q-329: answered: every new model gets all details of the old one (SPL-07) (user, 2026-12-25).
