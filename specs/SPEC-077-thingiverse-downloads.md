# SPEC-077: Downloads from Thingiverse with their folders

- Status: In Review; roadmap step 35
- Owner: (user)
- Related: SPEC-019 (RDM-01, RDM-11, RDM-12); areas "Adding and importing" (ADD-03, ADD-48, DLG-31, DEP-12), "What a folder is" (CLN-01, CLN-04, CLN-25)

## Purpose

A download from Thingiverse keeps the model files in a folder `files`. 3D Butler takes this folder for the model: it is called "files", the name of the
download becomes a category, and the README, license and pictures are left behind.

## What such a download looks like

ZIP archive of a download of 2027-01-01, also after unpacking; the user expects all downloads to look like this:

- The archive is called `<title> - <number>.zip` and has no folder of that name inside.
- Directly in it are `README.txt`, `LICENSE.txt` and the folders `files` and `images`.
- `files` holds the model files (here 9 STL and 3MF files), `images` the pictures (here 14).
- The first line of `README.txt` has the title, the creator and the link (SPEC-019).

To verify: what `files` looks like if the creator has uploaded an archive or other files than models.

## User story

As a maker who downloads models from Thingiverse, I want such a download to become one model with its title, pictures and texts, so that I do not have to
sort its folders by hand.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| TDL-01 | A folder is a download from Thingiverse if it has a README or license file of Thingiverse (RDM-01) and a sub-folder `files` (ignoring case) with model files, and no record and no model files directly in it. It is one model, not a category. | Must |
| TDL-02 | "Add folder / archive" shows it as a single model, also as a ZIP archive, and as one row in the list of several folders. "Several unrelated models" is still offered if its model files allow it. | Must |
| TDL-03 | The title in the README is proposed as its title. Without a README, it is the name of the folder, as for any other. | Must |
| TDL-04 | When it is imported, the content of `files` goes directly into the folder of the new model, and the README and license file next to it. Sub-folders in `files` stay sub-folders. If two files have the same name, the second one gets a number. | Must |
| TDL-05 | The pictures go into the sub-folder `images` of the new model. | Must |
| TDL-06 | If it becomes several models, each gets the details from the texts (RDM-12). Pictures and texts are not imported then, and the list says so. | Must |
| TDL-07 | A download that lies in the library becomes one model where it is, at a rescan or after unpacking, and is titled by its folder (ADD-03). Nothing is moved or renamed. | Must |

## Acceptance criteria

All of them start from the folder `Pen Tray - 123` with `README.txt` (title "Pen Tray"), `LICENSE.txt`, `files/tray.stl`, `files/lid.stl` and `images/1.jpg`.

- **AC-1** (TDL-01 to TDL-05): When it is chosen in "Add folder / archive", also as a ZIP archive, then a single model with the title "Pen Tray" is shown. When
  it is imported, then the folder of the model has `tray.stl`, `lid.stl`, `README.txt`, `LICENSE.txt` and `images/1.jpg`, and no folder `files`. Creator,
  source link, license and description are filled (RDM-01), and the source is unchanged.
- **AC-2** (TDL-02): When the folder above it is chosen, then the list has one row for it, without a category made of its name.
- **AC-3** (TDL-03): Given there is no `README.txt`, then the title is "Pen Tray - 123".
- **AC-4** (TDL-06): When it is imported as several models, then "tray" and "lid" have the creator and license, and the row names what is not imported.
- **AC-5** (TDL-07): Given it lies in the library, when it is rescanned, then there is one model "Pen Tray - 123" with all files where they were, and no problem
  is reported for its folders.
- **AC-6** (TDL-01): Given a folder with `files/tray.stl` but without texts of Thingiverse, then everything is as before.
- **AC-7** (TDL-04): Given `files/README.txt` as well, then both are imported, and one of them has a number in its name.

## Out of scope

- Models called "files" that are in the library already.
- The title in a README that lies next to the model files: the user has probably tidied such a folder by hand (Q-545).
- Downloads of other websites with folders of their own.

## Decisions

All by the user, 2027-01-01:

- **The title of the README only counts for the structure above** (Q-545).
- **The content of `files` goes directly into the folder of the model** (Q-546), as the user has done it by hand so far.
- **The pictures go into `images`** (Q-547), so that they do not mix with the model files.
- **In the library, nothing is moved** (Q-548).

## Open questions

None. Q-545 to Q-548 were answered by the user (2027-01-01); see `specs/open-questions.md`.
