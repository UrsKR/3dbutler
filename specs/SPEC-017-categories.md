# SPEC-017: Categories and subcategories

- Status: Implemented (2026-12-15; deferred and withdrawn requirements excluded). CAT-08 withdrawn and category paths of any depth added by SPEC-048 (user, 2026-12-23). Earlier: Approved (2026-12-13, scope of build step 1 per docs/roadmap.md)
- Related: SPEC-001, SPEC-005, SPEC-007

## Purpose

The folders a model is stored beneath are not just storage: they classify the
model. 3D Butler names them **category** (first level below the library root)
and **subcategory** (second level). They work like keywords with a special
role, and they are the main navigation of the application, not the file
system tree (Q-034).

## Concept

```
<library root>/<category>/<subcategory>/<model directory>/
                Home   /  Kitchen     /  Lid rack/
```

- A model has **at most one** category and **at most one** subcategory;
  a subcategory always belongs to a category (`Home / Kitchen`).
  Ordinary keywords (SPEC-007) remain many per model.
- Category and subcategory are **derived from the model's location**; they are
  not stored in the sidecar, so that moving a directory in Finder cannot
  create a contradiction (LIB-10).
- Changing a model's category or subcategory **moves its directory** (LIB-15).
  Folders that become empty are deleted automatically (Q-040).
- Category and subcategory also appear in the keyword list (Q-046), marked
  as category / subcategory and not editable there.

## Check against the existing collection (2026-12-13, read-only)

Most model directories sit at the top level of nesting, some are nested (Q-033). Details: `local/collection-notes.md` (git-ignored, not in the repository).

| Location | Share of the models | Fits the pattern? |
|----------|---------------------|-------------------|
| `<category>/<subcategory>/<model>` | most | yes |
| `<category>/<model>` (no subcategory) | some | yes, if subcategory is optional, e.g. `Home/Battery stand` |
| `<model>` directly below the root (no category) | very few | only if category is optional |
| three folder levels | a few | no, e.g. `Toys & Gaming/Miniatures/Dark Lord/...` |

Further observations:
- The deeper models, and a spool holder folder with three versions as sub-folders
  (which fits formally), are not really subcategories: they are **variants of
  one model** (parts / supported / single; three versions). This is the case
  groups (SPEC-014) were meant for.
- One folder is used like a category for several models but also contains a
  model file itself (nested case, Q-033 B: you will sort it).
- One name is both a model (`<category>/<name>`) and an empty folder
  `<category>/<subcategory>/<name>`.
- One subcategory folder name ends with a space; display and comparison
  must trim, renaming must fix it.
- No subcategory name currently appears under two different categories.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| CAT-01 | The system shall treat the first directory level below the library root as category and the second level as subcategory of a model. | Must |
| CAT-02 | A model shall have zero or one category and zero or one subcategory; both are optional, and a subcategory requires a category (Q-043). | Must |
| CAT-03 | The system shall not store category and subcategory in the sidecar; they are derived from the model's location. | Must |
| CAT-04 | The system shall allow changing a model's category and subcategory, choosing existing ones or entering new ones; the model directory is moved accordingly (LIB-15, LIB-16). | Must |
| CAT-05 | The system shall delete category and subcategory directories that become empty through a move, rename or delete in 3D Butler. (Pre-existing empty directories are only reported, ADD-07.) | Must |
| CAT-06 | The system shall allow renaming a category or subcategory, which renames the directory and thus affects all models in it. (Since step 18c: any level, renamed or moved on one page, SPEC-048 DEP-08, DEP-09; since step 18d in a panel below the result heading, DEP-14.) | Should |
| CAT-07 | The system shall include category and subcategory in the text search and offer them as filters (OVR-13). | Must |
| CAT-08 | ~~The system shall show models located deeper than category/subcategory as "needs sorting" in the warnings after a rescan and not adopt them until the user has moved them (Q-044; SPEC-004 ADD-07).~~ | Withdrawn (user, 2026-12-23): models at any depth are adopted, SPEC-048 DEP-01 |
| CAT-10 | Subcategories are identified by category and name: `Home / Kitchen` and `Replacements / Kitchen` are different subcategories (Q-045). | Must |
| CAT-11 | (Withdrawn 2026-12-26 by the user, replaced by SPEC-062 TRL-05 and TRL-12: categories are no longer shown as keywords.) The system shall show category and subcategory in the keyword list of a model and in the list of all keywords (KEY-05), marked as such. They cannot be removed there; changing them is done via CAT-04. The list of all keywords is the Keywords page; subcategories appear there with their category (`Home / Kitchen`, CAT-10). The overview's keyword filter does not repeat them (decision 2026-12-14). | Must |
| CAT-12 | An ordinary keyword and a category or subcategory with the same name are different filters; the text search finds models with either (Q-050). | Must |
| CAT-09 | Category and subcategory names follow the naming rule of LIB-05 (Q-032); comparison ignores case and leading/trailing spaces. | Must |

## Acceptance criteria

- **AC-1** (CAT-01): Given `<root>/Home/Kitchen/Lid rack/3dbutler.json`, when scanned, then the model has category "Home" and subcategory "Kitchen".
- **AC-2** (CAT-02): Given `<root>/Home/Battery stand/3dbutler.json`, when scanned, then the model has category "Home" and no subcategory.
- **AC-3** (CAT-04, CAT-05): Given "Lid rack" is the only model in `Home/Kitchen`, when its subcategory is changed to "Storage", then the directory is `<root>/Home/Storage/Lid rack/` and `<root>/Home/Kitchen/` no longer exists.
- **AC-4** (CAT-07): Given models in `Home/Kitchen` and `Home/Bathroom`, when the filter "Home" is selected, then both are shown; when "Home / Kitchen" is selected, only the first.
- **AC-5** (CAT-08): ~~Given a candidate at `<root>/A/B/C/Model/`, when the user rescans the library, then it is listed as "needs sorting" and not adopted.~~ Withdrawn with CAT-08 (SPEC-048 AC-1).

- **AC-6** (CAT-04, D-1, D-2): Given "Lid rack" in `Home/Kitchen` and an existing directory `<root>/Garden/`, when the user moves it to category "garden" and no subcategory, then it is at `<root>/Garden/Lid rack/` (existing spelling reused), its details page works under the same address, and the overview counts it under "Garden".
- **AC-7** (LIB-16, D-3): Given a model directory `<root>/Garden Clip/` (no category), when another model is moved to category "Garden Clip", then nothing is changed and the message says that a model folder cannot contain another model.
- **AC-8** (LIB-16, D-4): Given the move on disk fails, then the model stays where it was, directories created for the move are removed again, and the message names the reason.
- **AC-9** (CAT-05, LIB-19, D-5): Given `Home/Kitchen` contains only "Lid rack" and a `.DS_Store`, when the model is moved to `Garden`, then `Home/Kitchen/` is deleted, and `Home/` too if nothing else is in it; a directory that still holds another file or a hidden file such as `.notes` is kept.

- **AC-10** (CAT-06, D-6): Given models in `Home/Kitchen`, when the user renames the subcategory "Kitchen" of "Home" to "Cooking", then the folder is `<root>/Home/Cooking/`, the models keep their files, sidecars and addresses, and the overview lists "Cooking" instead of "Kitchen"; `Replacements/Kitchen` is not affected (CAT-10).
- **AC-11** (CAT-06, LIB-16, D-7): Given categories "Home" and "Garden", when the user renames "Home" to "garden", then nothing is changed and the message says that "Garden" already exists and that models can be moved instead.
- **AC-12** (CAT-06, D-8): Given category "home", when it is renamed to "Home", then the folder is `<root>/Home/`.

## Decisions for build step 2h (confirmed by the user 2026-12-14)

- **D-1, where (CAT-04, DET-14):** the details page has a "Move" control next to the category line: a folder icon with an arrow, with "Move to another category" as accessible name and tooltip (user, 2026-12-15). It opens a page "Move <title>" with the fields Category and Subcategory, prefilled with the current values and offering existing names as suggestions (as on the "New model" page). An empty subcategory means none; both empty means "Without category". Saving moves the model at once; if the location does not change, nothing happens.
- **D-2, names (CAT-09, LIB-05):** existing category and subcategory directories are reused, ignoring case and leading/trailing spaces; new ones are named by the rule of LIB-05. The model directory keeps its current name: renaming it follows the title (step 2i). Changing only the case of an existing category is renaming a category (CAT-06, step 2j), not a move.
- **D-3, refusals (LIB-16, LIB-13, CAT-02):** nothing is changed and the reason is shown when: a directory with the model directory's name (case ignored) already exists at the target; the target category or subcategory directory is itself a model directory; a subcategory is given without a category; a name gives no usable directory name; the model directory no longer exists (rescan needed).
- **D-4, safe move (LIB-16):** the model directory is moved with a single rename on disk, which either happens completely or not at all. If it fails (e.g. a file is open in another program on Windows, or the target is on another drive), directories created for the move are removed again and the reason is shown. There is no copy-and-delete fallback.
- **D-5, empty directories (CAT-05, LIB-19):** after a successful move, the old subcategory and then the old category directory are deleted if they are now empty. A directory that contains only operating system metadata files (`.DS_Store`, `Thumbs.db`, `desktop.ini`) counts as empty; these files are deleted with it. Any other file, hidden or not, keeps the directory. If deleting fails, the directory stays and is reported as empty at the next scan (ADD-07); the move itself counts as done.

## Decisions for build step 2j (confirmed by the user 2026-12-15)

- **D-6, where (CAT-06):** when the overview is filtered to a category or a subcategory, the result line ("3 models in Home / Kitchen") shows a small pen icon next to the name (user, 2026-12-15: subtler than a text link). Its accessible name and tooltip are "Rename category" or "Rename subcategory". It opens a page with the field "New name", prefilled with the current name. Saving renames the folder at once and returns to the overview, filtered to the renamed category or subcategory. An unchanged name changes nothing. "Without category" and "Without subcategory" cannot be renamed.
- **D-7, refusals (LIB-16):** nothing is changed and the reason is shown when: another category (for a subcategory: another subcategory of the same category) has the new name, case ignored (no merging; models can be moved one by one with CAT-04; since SPEC-048 step 18g the levels are merged unless names clash, DEP-22); anything else at that level has the new name, e.g. a model folder or a file; the name gives no usable folder name (LIB-05); the category or subcategory no longer exists (rescan needed). A change of case only is allowed.
- **D-8, safe rename (LIB-16):** the folder is renamed with a single rename on disk (two steps via a temporary name for a change of case only). If it fails, nothing is changed and the reason is shown.
- **D-9, what changes:** only the folder name. Sidecars and files are not touched, models keep their addresses, and the index is updated without a full rescan. Ordinary keywords with the old name are not renamed (CAT-12).

## Open questions

- Q-043: answered: both optional.
- Q-044: answered: reported as "needs sorting"; the user sorts them. Groups revisited after the first version.
- Q-045: answered: yes, separate subcategories.
- Q-046: answered: they appear in the keyword list as well (CAT-11).
- Q-050: answered: no; filters distinguish them, text search finds both (CAT-12).
