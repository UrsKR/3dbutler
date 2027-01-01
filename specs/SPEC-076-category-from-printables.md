# SPEC-076: Category from the PDF of Printables

- Status: Approved (user, 2027-01-01); roadmap step 34, to be built after step 30
- Owner: (user)
- Related: SPEC-019 (RDM-01, RDM-11); areas "Adding and importing" (ADD-64, DEP-11, DEP-12, DLG-23), "Categories" (CAT-09, DEP-06, DEP-13)

## Purpose

A download from Printables often lies directly in "Downloads", so 3D Butler has no category to propose. The PDF in it names one. The user has
categories of their own, though, so theirs come first.

## What the PDF says

All six PDFs of Printables at hand, from 2021 to 2025, have a line with the category below the summary, always with two levels
(checked 2026-12-31), e.g.:

- `Household > Kitchen`
- `Toys & Games > Board Games`
- `Seasonal designs > Winter & Christmas & New Year's`

To verify: whether every PDF has such a line, and whether a long one is broken into two.

## User story

As a maker who downloads models from Printables, I want 3D Butler to propose a category that fits my library, so that I have less to type.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| PCA-01 | 3D Butler reads the category from a PDF of Printables. If there is none, or several PDFs contradict each other, the PDF proposes nothing. | Must |
| PCA-02 | Categories of the library come first, ignoring case: if the whole path exists, it is proposed. Otherwise, if exactly one category at any depth has the name of the last level, this one is proposed with its whole path. | Must |
| PCA-03 | For a single model, the path in the PDF is proposed if PCA-02 finds nothing. As for any path, the line below the field says which levels are new (DEP-13). | Must |
| PCA-04 | "Add model" and "Add folder / archive" show the proposal in the category field. What the user types there stays, also an emptied field. If the model is added to a group, there is no category (DLG-23). | Must |
| PCA-05 | In "Add folder / archive", the folders above the download or archive come first (DEP-12, ADD-64); the PDF is only used if they propose nothing. | Must |
| PCA-06 | In the list of several folders, the PDF is only used for a folder without a category from its path (DEP-11), and only to propose a category of the library (PCA-02). Otherwise, the category stays empty. One category given for all still applies to all. | Must |
| PCA-07 | Folders that are in the library already keep their place: neither a start nor a rescan uses the category in a PDF. | Must |

## Acceptance criteria

In all of them, the PDF names "Household > Kitchen", unless stated otherwise.

- **AC-1** (PCA-02, PCA-04): Given the category "Home / Kitchen" in the library, when a folder with the PDF lies directly in "Downloads" and is chosen in
  "Add folder / archive", or its files are chosen in "Add model", then the category field shows "Home / Kitchen". The same goes for "home / KITCHEN".
- **AC-2** (PCA-02): Given "Home / Kitchen" and "Household / Kitchen", then "Household / Kitchen" is proposed.
- **AC-3** (PCA-02, PCA-03): Given "Home / Kitchen" and "Garden / Kitchen", or no category "Kitchen", then "Household / Kitchen" is proposed, and the line
  below the field names the levels that are new.
- **AC-4** (PCA-05): Given the folder `Garage/Shelves/pot-lid-holder` with the PDF, then "Garage / Shelves" is proposed, also if "Home / Kitchen" exists.
- **AC-5** (PCA-04): Given a category that the user has typed or emptied, when the preview is shown again or other files are chosen, then it stays.
- **AC-6** (PCA-06): Given a list with a folder with the PDF directly in the chosen one, then its category is "Home / Kitchen" if the library has this, and
  empty if it has no category "Kitchen". Given the same folder in `Garage/`, then it is "Garage".
- **AC-7** (PCA-01): Given a PDF without a category, or two PDFs with different ones, then the proposal is as without a PDF.
- **AC-8** (PCA-07): Given a folder with the PDF at the top level of the library, when it is adopted by a rescan, then it stays where it is, without a category.

## Technical notes

- The category is already recognized today, as the end of the summary; it only has to be kept.
- Characters that are not possible in a folder name are replaced as in any title (LIB-05). A "/" in a name must not become another level.

## Out of scope

- A table that translates the categories of Printables into those of the user.
- Categories from Thingiverse and MakerWorld: none were seen in their files.
- Changing the category of a single row in the list.

## Decisions

All by the user, 2026-12-31:

- **Categories of the library come first** (Q-542). Taken over literally, "Household" would soon stand next to "Home". Of five models with such a PDF that
  the user had sorted already, this rule would have found the right category for three.
- **In a list, only existing categories** (Q-543): there, the category cannot be corrected for a single row before the import.
- **The user's own folders win against the PDF** (Q-544): a folder was chosen on purpose, while the PDF only knows the general category. The drawback is accepted:
  a folder such as "New stuff" wins as well, as it does today.

## Open questions

None. Q-542 to Q-544 were answered by the user (2026-12-31); see `specs/open-questions.md`.
