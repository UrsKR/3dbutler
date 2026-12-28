# Categories

- Status: Implemented (approved by the user 2026-12-26; its corrections are in version 1.4.0; the Categories
  page in 1.4.21)
- Replaces: SPEC-017, SPEC-048, SPEC-062, SPEC-071, except what other areas took over
- Based on: editing in place (`editing-in-place.md`)
- Related: library (folders, safe moves), groups, keywords, adding and importing, overview, details pages

## Purpose

The folders above a model say what the model is about. 3D Butler shows them as its **category** and uses them as the
main navigation. Changing a category moves folders, so the library stays usable without 3D Butler.

## Terms

```
<library folder>/Home/Kitchen/Drawers/Handle/
                 \___________________/ \____/
                     category path      model folder
```

- **Category path:** all folders between the library folder and a model or group folder, shown as
  `Home / Kitchen / Drawers`.
- **Level:** one folder of the path. A level can hold models, groups and further levels.
- **Uncategorized:** directly in the library folder, or directly in a level that also has levels below it.

## Requirements

### What a category is

| ID | Requirement | Priority |
|----|-------------|----------|
| CAT-01 | The category path of a model or group consists of the folders above its folder. It can have any number of levels. A member of a group has the path of its group; the group folder is not a level. | Must |
| CAT-02 | A category is optional: a model or group directly in the library folder has none. | Must |
| CAT-03 | The category path is never stored in a record; it always follows from the location. | Must |
| CAT-09 | New levels are named by the naming rule for folders (LIB-05). Levels are compared ignoring case and spaces at the start and end; where a level exists, its folder is used in its own spelling. | Must |
| CAT-10 | A level is identified by its whole path: `Home / Kitchen` and `Replacements / Kitchen` are different levels. | Must |
| DEP-04 | A folder with a model record or model files of its own is a model, a folder with a group record is a group, at any depth. Any other folder with models or groups below it is a level. What is unclear is asked (area "What a folder is"). | Must |
| CAT-05 | A level exists only as long as something is in it; levels that become empty are deleted as in LIB-19. | Must |
| CAT-12 | Categories and keywords are independent, even with the same name: they are different filters, and renaming one does not change the other. | Must |
| TRL-12 | Categories are not listed on the Keywords page. | Must |

### Finding models by category

| ID | Requirement | Priority |
|----|-------------|----------|
| DEP-02 | The side bar of the overview shows the levels as a tree with the number of models and groups at and below each of them. Selecting a level shows everything at and below it. The third level and deeper ones appear when the level above them is selected. | Must |
| DEP-03 | "Uncategorized" shows what lies directly in the library folder or, within a level that has levels below it, directly in that level. The top bar of the overview then reads e.g. "Overview / Home / Kitchen / Uncategorized" (OVR-35). The entry is left out when it would be empty. | Must |
| DEP-05 | The text search finds models and groups by their category path as it is shown, e.g. "kitchen" or "Home / Kitchen". | Must |
| TRL-01 | On the details page of a model or group, the top bar continues "Overview" with a link for each level: "Overview / Home / Kitchen". A link leads to the overview, filtered to that level. Without a category it reads "Overview / Uncategorized". If the page was opened from a search or filter, that takes the place of the category (OVR-27). | Must |
| TRL-02 | For a member, its group is the last entry of this trail and leads to the group's page. | Must |
| TRL-03 | The trail stays on one line. If there is not enough room, its entries are shortened with "..." and show their full name as tooltip; the icons on the right stay usable. | Must |
| TRL-04 | For screen readers the trail is a navigation landmark with a name of its own; the separators are not read out. | Must |
| TRL-10 | "Overview" and the entries of the trail are blue and underlined while the pointer is over them or they have the focus. | Must |

### Typing a path

| ID | Requirement | Priority |
|----|-------------|----------|
| DEP-06 | Wherever a category is chosen, one field takes the whole path, with "/" between the levels, and suggests the existing paths. Levels that do not exist yet are created on saving. An empty field means no category. | Must |
| DEP-13 | In the forms for adding and importing, a line below the field says while typing which levels exist and which will be created, e.g. "Existing: Home / Kitchen. New: Lids.". | Must |
| DEP-15 | In the category panel (DEP-14), the line says in a word or two what saving will do: "No change", "Move", "Rename", "Merge" or "Leave group". | Must |
| CAT-13 | A path that cannot be used is refused: the line gives the reason in red, saving is not possible, and the server checks again when saving. Reasons: an empty level (`Home //Kitchen`); a name that gives no usable folder name; a model folder, group folder or file within the path; a model, group or file of the same name already at the target; the folder that is to be moved no longer exists; for a level also an empty path and a name clash (DEP-22). | Must |
| CAT-15 | A hidden folder, or one the user told 3D Butler to ignore, cannot be part of a path, since its models would no longer be in the library: "Hidden folder in path", "Ignored folder in path". | Must |

### Changing the category of a model or group

| ID | Requirement | Priority |
|----|-------------|----------|
| CAT-04 | Changing the category of a model moves its folder to the new path; its name, files and record stay as they are, and so does the address of its page. A group is moved with all its members. Moving and renaming follow LIB-16; folders created for a move that fails are removed again. | Must |
| DEP-14 | A click on a category that can be changed opens the category panel (area "Editing in place"): a field "Path" with the whole path (DEP-06) and the line of DEP-15. | Must |
| TRL-05 | On a details page, the category stands in front of the keywords, in plain text, with the tooltip "Change category". After saving, the page is loaded again and shows the new path, also in the trail. | Must |
| DEP-19 | On the overview, the category on every card and list row can be changed, too. | Must |
| DEP-16 | For a member, the panel holds the path of its group. Any other path takes the member out of the group into that category; the line then says "Leave group". | Must |
| TRL-11 | "Leave group" is shown in red as a warning; saving stays possible. | Must |
| TRL-08 | The trail works without JavaScript. | Should |

### Changing a level

| ID | Requirement | Priority |
|----|-------------|----------|
| DEP-23 | The Categories page looks and works like the Keywords page (KEY-05, INE-30): a table with one row per level and the number of its models and groups, which leads to the overview, filtered by the level. The side bar leads to it (OVR-40). | Must |
| DEP-24 | It lists the levels as a tree, in the order and with the numbers of the side bar (DEP-02), but always completely open. "Uncategorized" is not in it, since it cannot be renamed. | Must |
| DEP-25 | A click on a level opens the category panel (DEP-14) for it. | Must |
| DEP-08 | Changing the last part of the path renames the level. Everything in it keeps its place below it. A change of case only is a rename as well. | Must |
| DEP-09 | Any other new path moves the level there with everything in it. | Must |
| DEP-20 | A path that continues the level's own path inserts levels: from `Home / Drawers` to `Home / Drawers / Inner`, everything in Drawers moves into the new level Inner, even if Drawers already has a level of that name. | Must |
| DEP-22 | The path of another existing level merges the two: everything directly in the level moves there, and the emptied level is removed. If a name exists in both, nothing is changed, and the line says "Name clash: <name>" ("... and <n> more"). Levels are not merged further down. | Must |
| DEP-26 | After saving, the page is shown with the new tree and a message that names the old and the new path. | Must |

## Acceptance criteria

| ID | For | Given / When / Then |
|----|-----|---------------------|
| AC-CAT-01 | CAT-01, CAT-02 | Given models in `Home/Kitchen/Drawers/Handle/`, `Home/Battery stand/` and `Loose/`, then their categories are "Home / Kitchen / Drawers", "Home" and none. |
| AC-CAT-02 | DEP-04 | Given `Home/Kitchen/Drawers/Handle/handle.stl`, when the library is rescanned, then "Handle" is a model and "Drawers" is a level, not a group. A folder with a group record at the fourth level is a group. |
| AC-CAT-03 | DEP-02, DEP-03 | Given "Handle" in Home / Kitchen / Drawers and "Lid rack" in Home / Kitchen, then Home / Kitchen shows both, Drawers only "Handle", and "Uncategorized" within Kitchen only "Lid rack", with "Overview / Home / Kitchen / Uncategorized" in the top bar. |
| AC-CAT-04 | DEP-05 | Given AC-CAT-03, when the user searches "drawers" or "Kitchen / Drawers", then "Handle" is found. |
| AC-CAT-05 | TRL-01, TRL-02 | Given member "Cloud" of group "Shelf" in `Home/Slatwall/`, then its page shows "Overview / Home / Slatwall / Shelf"; "Home" leads to the overview filtered to Home, "Shelf" to the group. For a model directly in the library folder: "Overview / Uncategorized". |
| AC-CAT-06 | TRL-03 | Given a path of six long levels in a narrow window, then the top bar keeps its height and all its icons, and nothing overlaps. |
| AC-CAT-07 | TRL-12, CAT-12 | Given "Hook" in `Home/Slatwall/` with the keyword "wall", then the Keywords page lists "wall" and neither "Home" nor "Slatwall". |
| AC-CAT-08 | CAT-09, DEP-06 | Given the level Home / Kitchen, when a model is moved to `home / kitchen / Lids`, then it is in `Home/Kitchen/Lids/`. |
| AC-CAT-09 | CAT-04, CAT-05 | Given "Lid rack" and a `.DS_Store` are all there is in `Home/Kitchen/`, and nothing else is in `Home/`, when the model is moved to `Garden`, then `Home/` is gone and the page of the model has the same address. With a file `.notes` in `Home/Kitchen/`, both folders stay. |
| AC-CAT-10 | CAT-13 | Given a model "Garden clip" directly in the library folder, when another model is moved to `Garden clip`, then the line says "Model folder in path" and nothing can be saved. |
| AC-CAT-22 | CAT-15 | Given an ignored folder `Old/` and a hidden folder `.attic/`, when a model, a group or a level is to be moved to `Old` or `.attic / Wall`, or a model is added there, then it is refused with the reason and nothing changes. |
| AC-CAT-11 | CAT-04, LIB-16 | Given the move fails on the disk, then the model is where it was, no new folders are left, and the message names the reason. |
| AC-CAT-12 | TRL-05, DEP-14, DEP-15 | Given "Hook" in Home / Slatwall, when the user clicks its category on its page, then the line says "No change"; after typing `Workshop / Wall` it says "Move"; Enter moves the model, and category and trail show the new path. |
| AC-CAT-13 | DEP-16, TRL-11 | Given member "Cloud" of group "Shelf" in Home / Slatwall, when `Workshop` is typed, then "Leave group" is shown in red; saving puts the model in `Workshop/Cloud/`, no longer a member. |
| AC-CAT-14 | CAT-04 | Given group "Shelf" with two members, when its category is changed to `Workshop`, then `Workshop/Shelf/` holds both. |
| AC-CAT-15 | DEP-19 | When the category of "Hook" is changed on its card on the overview, then its folder is moved, and the card shows the new path (AC-EDT-06). |
| AC-CAT-17 | DEP-08, CAT-10 | Given models in `Home/Kitchen/` and `Replacements/Kitchen/`, when Home / Kitchen is renamed to `Home / Cooking`, then its models are in `Home/Cooking/` with unchanged records, and Replacements / Kitchen is as before. `home` can be renamed to `Home`. |
| AC-CAT-18 | DEP-09 | Given the level Kitchen / Drawers and no Home / Kitchen / Drawers, when its path is changed to that, then everything in it is there and `Kitchen/` is gone. |
| AC-CAT-19 | DEP-20 | Given Home / Drawers with "Handle" and the level Small, when its path is changed to `Home / Drawers / Inner`, then both are in `Home/Drawers/Inner/`, which is all `Home/Drawers/` holds. If the move fails, everything is as before. |
| AC-CAT-20 | DEP-22 | Given Home / Drawers holding only the level Inner with "Handle", when the path of Inner is changed to `Home / Drawers`, then the line says "Merge", "Handle" is directly in Drawers, and Inner is gone. |
| AC-CAT-21 | DEP-22 | Given "Handle" in both Kitchen / Drawers and Home / Drawers, when the first is changed to `Home / Drawers`, then the line says "Name clash: Handle" in red and nothing can be saved. |
| AC-CAT-23 | DEP-23, DEP-24 | Given "Handle" in Home / Kitchen / Drawers, "Lid rack" in Home / Kitchen and a model without category, then the Categories page shows Home with "2 models", Kitchen below it with "2 models" and Drawers below that with "1 model", and no "Uncategorized". The number of Kitchen leads to the overview, filtered by Home / Kitchen. |
| AC-CAT-24 | DEP-25, DEP-26 | Given the Categories page, when "Kitchen" is clicked, then the panel has the path "Home / Kitchen". When it is changed to "Home / Cooking" and saved, then the page shows Cooking in place of Kitchen, and the message names both paths. |
| AC-CAT-25 | DEP-25, CAT-13 | Given the path of a level is changed to one that is refused, then the panel gives the reason in red, and nothing can be saved. |

## Decisions

- **Categories and keywords are managed on a page each, not in the side bar** (user, 2026-12-28), and in the same way, so that who knows
  one page knows the other. Every level can be renamed without selecting it first.
- **Categories have no trash icon** (user, 2026-12-28), since it could be taken for deleting the models in them.
- **Any depth instead of category and subcategory:** deep folder structures are common; reporting them as problems made
  long lists for existing libraries.
- **No empty levels:** a level is only a folder, and empty folders are removed. A level is added by moving or adding a
  model into it.
- **No guessing of groups:** with levels of any depth, a folder of models is just as likely a level. Groups are made by
  the user or when importing.
- **Merging refuses name clashes** instead of merging further down, to keep it simple and predictable.
- **The category is plain text next to the keywords,** not a chip, so that it is not taken for a keyword.

## Out of scope

- Changing the category of several models at once (Q-314, not for the moment).

## Open questions

None. Q-395 to Q-397 were answered by the user (2026-12-26); see `specs/open-questions.md`.
