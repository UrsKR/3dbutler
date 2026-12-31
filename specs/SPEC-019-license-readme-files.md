# SPEC-019: Details from the files of a download

- Status: Approved (user, 2026-12-31); roadmap step 30. Earlier: Deferred (2026-12-13, Q-041: no use case yet)
- Owner: (user)
- Related: areas "Details page" (DET-02, DET-05, DET-06, DET-10, LCS-01, LCS-05), "Adding and importing" (ADD-01, ADD-06, ADD-40, ADD-52, CLN-17)

## Purpose

Downloads often bring files that name the creator, the source link and the license. 3D Butler has fields for all three, but they stay empty
until the user copies them there by hand.

## What such files look like

Seen in several downloads of each website (2026-12-30):

| Website | File | Creator | Source link | License | First sentence |
|---------|------|---------|-------------|---------|----------------|
| Thingiverse | `README.txt`, `LICENSE.txt` | yes | yes | yes, without version | after "Summary:", often missing |
| Printables | PDF with the title "Printables PDF" | yes | yes, behind "VIEW IN BROWSER" | yes, as a link to the text of the license | below "Summary" |
| MakerWorld | in the 3MF file itself | yes | no, only an internal number | yes | in the description, partly behind an advertisement of the creator |

- **Thingiverse:** The first line of `README.txt` is `<title> by <creator> on Thingiverse: <link>`. `LICENSE.txt` is
  `This thing was created by Thingiverse user <creator>, and is licensed under <license>`, with the long name, which 3D Butler recognizes (LCS-05).
- **Printables:** The file is called `<number>-<title>-<long code>.pdf`, but is recognized by its title in the file, also after renaming.
  Creator and title are above "VIEW IN BROWSER". Links lead to the page of the model and to the license, e.g.
  `http://creativecommons.org/licenses/by-nc-sa/4.0/`; for CC0 it is `https://creativecommons.org/share-your-work/public-domain/cc0/`.
- **MakerWorld:** The entries `Designer`, `License` and `Description` are in the `metadata` of the 3MF file. They stay when a slicer saves the file.
  A file counts as one of MakerWorld if it names the creator and their account (`DesignerUserId`); slicers write these entries, too, but leave at least one
  of them empty (seen in 98 files, 2026-12-31).
  Its ZIP archives of STL files hold nothing but these (checked by the user, 2026-12-31).

To verify: how the PDF of Printables shows other licenses than Creative Commons.

## User story

As a maker who downloads models, I want 3D Butler to take creator, source link, license and a short description from the files that came with
them, so that I do not have to copy them by hand.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| RDM-01 | 3D Butler finds creator, source link, license and the first sentence in the files above, if they have the form described there. | Must |
| RDM-02 | When a model is added or adopted, its empty fields are filled with what was found, without asking. This applies wherever link files are read as well (ADD-06). | Must |
| RDM-03 | Models that have a record already are left as they are: neither a start nor a rescan fills their fields, nor does adding files to them. | Must |
| RDM-04 | The description is the first full sentence, followed by a new line with "(from README.txt)", with the name of the file. A sentence ends with ".", "!" or "?" or with the summary. If there is none, the description stays empty. | Must |
| RDM-05 | What the user or a record has entered is never overwritten. | Must |
| RDM-06 | If files of a model contradict each other, e.g. two 3MF files of different creators, this field stays empty. | Must |
| RDM-07 | A link is only used if it is a complete `http` or `https` address (DET-06), a license only if 3D Butler recognizes it (LCS-05). A file that cannot be read or has another form is no problem; nothing is found in it. | Must |
| RDM-08 | The files themselves are never changed. | Must |
| RDM-09 | The source link of a 3MF file from MakerWorld is `https://makerworld.com`, since the file does not name the page of the model. | Must |
| RDM-10 | A source link that was found counts when a new model is compared with the library (ADD-52). An address that only names a website, such as `https://makerworld.com`, never counts; otherwise, all models from there would seem to be the same. | Must |
| RDM-11 | When files with a PDF of Printables are added or imported, the title in the PDF is the proposed title, in place of the name of the folder or model file. The title field shows it, and the user can change it. This applies to "Add model", to "Add folder / archive" and to each folder in its list. The title in a record (CLN-17) or typed by the user stays; if PDFs contradict each other, the proposal is as without them. | Must |

## Acceptance criteria

- **AC-1** (RDM-01, RDM-02, RDM-04): Given "Pen Tray" with `README.txt` "Pen Tray by Maker Max on Thingiverse: https://www.thingiverse.com/thing:1",
  "Summary:", "A tray for pens. It has two parts." and `LICENSE.txt` "... licensed under Creative Commons - Attribution", when it is added, then
  creator, source link and license are filled, and the description is "A tray for pens." and, on a new line, "(from README.txt)".
- **AC-2** (RDM-01): Given a PDF of Printables, also with another name, then creator, link of the model and "CC BY-NC-SA 4.0" are found.
- **AC-3** (RDM-01, RDM-09): Given a 3MF file of MakerWorld, then creator and license are found, and the source link is `https://makerworld.com`. Given
  a 3MF file without the entries of MakerWorld, then nothing is found.
- **AC-4** (RDM-02, RDM-05): Given a folder with such a PDF, when it is added with "Add model", with "Add folder / archive" or by a rescan, then the
  fields are filled. Given the user has typed a description in "Add model", or the folder has a record with the creator "Max", then these stay.
- **AC-5** (RDM-01): Given the title "Tray by the window", then the creator is what follows the last " by ".
- **AC-6** (RDM-06): Given two 3MF files of MakerWorld with different creators and the same license, then the creator stays empty, and the license is filled.
- **AC-7** (RDM-07): Given another PDF, a damaged PDF, a README with other text or the link `javascript:alert(1)`, then nothing is found there, and
  the model is added as usual.
- **AC-8** (RDM-03): Given a model of the library with empty fields and a PDF of Printables, when 3D Butler is started, the library is rescanned or
  a file is added to the model, then its record is unchanged.
- **AC-9** (RDM-10): Given a model from MakerWorld in the library, when another one from there is added, then there is no question whether it is in the
  library already. Given a model with the link of a PDF of Printables in the library, when a folder with the same PDF is added, then the question names it.
- **AC-10** (RDM-11): Given a folder `77-pen-tray_model_files` with `tray.stl` and a PDF of Printables with the title "Pen Tray (with a Lid)", when it is
  chosen in "Add folder / archive", also as a ZIP archive, or its files are chosen or dropped in "Add model", then the title field shows
  "Pen Tray (with a Lid)", and the model gets this title. In the list, the row has it as well. A title that the user has typed stays, and so does that of a record.

## Technical notes

- For PDFs, the library pypdf (Q-537): BSD license, only Python, needs no further libraries with the Python versions of 3D Butler. Tried with six
  PDFs of Printables from 2022 on: all were read, each in less than 0.1 seconds.
- Files from outside are not trusted: only files up to a fixed size are read, and every error counts as "nothing found".
- When a folder becomes several models, a README, license file or PDF counts for each of them, as a link file does (ADD-06), and a 3MF file only for
  its own model.
- If a folder brings a record along, this counts instead of its files, as it does for link files (CLN-17).
- What is found depends on the form that the websites use today. If they change it, nothing is found any more, but nothing wrong is entered.

## Out of scope

- Files in ZIP archives that are not unpacked.
- Showing the whole text of a README; "Open" does this (Q-532).
- The complete legal text of a license (Q-535), the tags of Printables as keywords.
- Looking anything up on a website: 3D Butler does not use the internet.
- Filling the fields of models that are in the library already.

## Decisions

- **The fields are filled without asking, but only for new models** (user, 2026-12-31, Q-534). The name of the file at the end of the description shows
  where it comes from.
- **The title of the PDF becomes the title** (user, 2026-12-31): the folder of a download from Printables has a technical name.
- **pypdf reads the PDFs** (user, 2026-12-31, Q-537). Without it, the name of the creator could not be read reliably.
- **MakerWorld gets its website as source link** (user, 2026-12-31, Q-538). It says where the model is from and gives the button of the Standard Digital
  File License its initial (LCS-12).

## Open questions

Q-541: licenses of MakerWorld without "CC". Q-532 to Q-538 were answered by the user (2026-12-30 and 2026-12-31); see `specs/open-questions.md`.
