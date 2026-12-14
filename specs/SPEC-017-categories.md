# SPEC-017: Categories and subcategories

- Status: Approved (2026-12-13, scope of build step 1 per docs/roadmap.md)
- Related: SPEC-001, SPEC-005, SPEC-007

## Purpose

The folders a model is stored beneath are not just storage: they classify the
model. 3DButler names them **category** (first level below the library root)
and **subcategory** (second level). They work like keywords with a special
role, and they are the main navigation of the application, not the file
system tree (Q-034).

## Concept

```
<library root>/<category>/<subcategory>/<model directory>/
                Home   /  Kitchen     /  Lid holder/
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

87 model directories at top level of nesting, plus 14 nested ones (Q-033):

| Location | Models | Fits the pattern? |
|----------|--------|-------------------|
| `<category>/<subcategory>/<model>` | 63 | yes |
| `<category>/<model>` (no subcategory) | 16 | yes, if subcategory is optional, e.g. `Home/Battery holder`, `Printing/Filament Clip` |
| `<model>` directly below the root (no category) | 2 | only if category is optional: `NFC Project`, `Gridfinity` (the latter is also a nested case) |
| three folder levels | 6 | no: `Toys & Gaming/Miniatures/Demon Lord/...` (4), `Toys & Gaming/Miniatures/Elesh Norn/...` (2) |

Further observations:
- The six deeper models, and `Printing/TUSH Spool Holder/{Original, Skinny, TUSH++}`
  (which fits formally), are not really subcategories: they are **variants of
  one model** (parts / supported / single; three spool holder versions). This
  is the case groups (SPEC-014) were meant for.
- `Gridfinity` is used like a category for six models but also contains a
  model file itself (nested case, Q-033 B: you will sort it).
- `Battletech` is both a model (`Toys & Gaming/Battletech`) and an empty
  folder `Toys & Gaming/Miniatures/Battletech`.
- `Toys & Gaming/Deck Boxes ` ends with a space; display and comparison
  must trim, renaming must fix it.
- No subcategory name currently appears under two different categories.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| CAT-01 | The system shall treat the first directory level below the library root as category and the second level as subcategory of a model. | Must |
| CAT-02 | A model shall have zero or one category and zero or one subcategory; both are optional, and a subcategory requires a category (Q-043). | Must |
| CAT-03 | The system shall not store category and subcategory in the sidecar; they are derived from the model's location. | Must |
| CAT-04 | The system shall allow changing a model's category and subcategory, choosing existing ones or entering new ones; the model directory is moved accordingly (LIB-15, LIB-16). | Must |
| CAT-05 | The system shall delete category and subcategory directories that become empty through a move, rename or delete in 3DButler. (Pre-existing empty directories are only reported, ADD-07.) | Must |
| CAT-06 | The system shall allow renaming a category or subcategory, which renames the directory and thus affects all models in it. | Should |
| CAT-07 | The system shall include category and subcategory in the text search and offer them as filters (OVR-13). | Must |
| CAT-08 | The system shall show models located deeper than category/subcategory as "needs sorting" in the discovery report and not adopt them until the user has moved them (Q-044). | Must |
| CAT-10 | Subcategories are identified by category and name: `Home / Kitchen` and `Replacements / Kitchen` are different subcategories (Q-045). | Must |
| CAT-11 | The system shall show category and subcategory in the keyword list of a model and in the list of all keywords (KEY-05), marked as such. They cannot be removed there; changing them is done via CAT-04. The list of all keywords is the Keywords page; subcategories appear there with their category (`Home / Kitchen`, CAT-10). The overview's keyword filter does not repeat them (decision 2026-12-14). | Must |
| CAT-12 | An ordinary keyword and a category or subcategory with the same name are different filters; the text search finds models with either (Q-050). | Must |
| CAT-09 | Category and subcategory names follow the naming rule of LIB-05 (Q-032); comparison ignores case and leading/trailing spaces. | Must |

## Acceptance criteria

- **AC-1** (CAT-01): Given `<root>/Home/Kitchen/Lid holder/3dbutler.json`, when scanned, then the model has category "Home" and subcategory "Kitchen".
- **AC-2** (CAT-02): Given `<root>/Home/Battery holder/3dbutler.json`, when scanned, then the model has category "Home" and no subcategory.
- **AC-3** (CAT-04, CAT-05): Given "Lid holder" is the only model in `Home/Kitchen`, when its subcategory is changed to "Storage", then the directory is `<root>/Home/Storage/Lid holder/` and `<root>/Home/Kitchen/` no longer exists.
- **AC-4** (CAT-07): Given models in `Home/Kitchen` and `Home/Bathroom`, when the filter "Home" is selected, then both are shown; when "Home / Kitchen" is selected, only the first.
- **AC-5** (CAT-08): Given a candidate at `<root>/A/B/C/Model/`, when discovery runs, then it is listed as "needs sorting".

## Open questions

- Q-043: answered: both optional.
- Q-044: answered: reported as "needs sorting"; the user sorts them. Groups revisited after the first version.
- Q-045: answered: yes, separate subcategories.
- Q-046: answered: they appear in the keyword list as well (CAT-11).
- Q-050: answered: no; filters distinguish them, text search finds both (CAT-12).
