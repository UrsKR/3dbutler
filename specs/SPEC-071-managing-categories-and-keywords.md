# SPEC-071: Managing categories and keywords in the same way

- Status: In Review; roadmap step 26e
- Owner: (user)
- Related: areas "Categories" (CAT-05, CAT-12, DEP-02, DEP-08, DEP-09, DEP-14, DEP-15, DEP-20, DEP-22, TRL-12), "Keywords" (KEY-05,
  KEY-11, INE-25, INE-30), "Editing in place" (INE-32 to INE-34), "Overview" (OVR-19, OVR-39 of SPEC-070)

## Purpose

Categories and keywords are renamed in different places today: a category with a pen in the line above the results, and only while it
is selected; keywords on a page behind the link "All keywords", which sounds as if the side bar showed only some of them. Both get
the same way: a pen in the side bar that leads to a page for managing them.

## User story

As a user who tidies up the library, I want to manage categories and keywords in the same way, so that I find one if I know the other.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| OVR-40 | In the side bar of the overview, a pen icon behind the heading "Categories" leads to the Categories page and one behind "Keywords" to the Keywords page, with the tooltips "Manage categories" and "Manage keywords". Each is only there if there is something to manage. | Must |
| OVR-41 | The link "All keywords" and the pen in the line above the results (DEP-08) go away. | Must |
| DEP-23 | The Categories page looks and works like the Keywords page: a table with one row per category and the number of its models and groups, which leads to the overview, filtered by the category. | Must |
| DEP-24 | It lists the categories of every level as a tree, in the order and with the numbers of the side bar (DEP-02), but always completely open. "Uncategorized" is not in it, since it cannot be renamed. | Must |
| DEP-25 | A click on a category opens the category panel (DEP-14) for renaming, moving, inserting a level and merging, with the same rules and messages as today (DEP-08, DEP-09, DEP-15, DEP-20, DEP-22). As for a keyword, a pen icon appears behind it while the pointer is on its row or it has the focus (INE-30). | Must |
| DEP-26 | After saving, the page is shown with the new tree and a message that names the old and the new path. | Must |

## Acceptance criteria

- **AC-1** (OVR-40, OVR-41): Given a library with categories and keywords, then the pen behind "Categories" leads to the Categories
  page and the one behind "Keywords" to the Keywords page. There is no "All keywords", and no pen above the results, also with a
  category selected. Given a library without keywords, then there is no pen for them.
- **AC-2** (DEP-23, DEP-24): Given "Handle" in Home / Kitchen / Drawers, "Lid rack" in Home / Kitchen and a model without category,
  then the Categories page shows Home with "2 models", Kitchen below it with "2 models" and Drawers below that with "1 model", and no
  "Uncategorized". The number of Kitchen leads to the overview, filtered by Home / Kitchen.
- **AC-3** (DEP-25, DEP-26): Given the Categories page, when "Kitchen" is clicked, then the panel has the path "Home / Kitchen". When
  it is changed to "Home / Cooking" and saved, then the models are in `Home/Cooking/`, the page shows Cooking in place of Kitchen, and
  the message names both paths.
- **AC-4** (DEP-25): Given the path of a category is changed to one that is refused, e.g. because of a name clash, then the panel says so
  in red, and nothing can be saved.

## Decisions

- **Both are managed on a page, not in the side bar itself** (user, 2026-12-28). So there is no pen for the selected category only, and
  every category can be renamed without selecting it first.

## Changes to the areas

When this is built, DEP-08 speaks of the Categories page in place of the pen in the result heading, KEY-05 of the pen in place of "All
keywords", and OVR-39 loses its sentence about the pen. OVR-20 in `specs/deferred.md`, the shortened list of keywords, no longer
refers to "All keywords".

## Out of scope

- Adding an empty category: a category exists only as long as something is in it (CAT-05).
- Changing the category of several models at once (Q-314).

## Open questions

- **Q-520:** On the Keywords page, every row has a trash icon that removes the keyword from all models. Do categories get something
  like it? Proposal: no. A category below another one can already be dissolved by giving it the path of the level above, and a trash
  icon on a folder could be taken for deleting the models in it.
