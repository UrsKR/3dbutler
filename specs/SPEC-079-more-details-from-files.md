# SPEC-079: More details from files

- Status: Approved (user, 2027-01-01); roadmap step 37
- Owner: (user)
- Related: areas "Adding and importing" (RDM-01 to RDM-14, ADD-06, ADD-52, CLN-17), "Details pages and editing" (DET-02, LCS-01, LCS-05)

## Purpose

New models get creator, license, description and source link from the files of a download. So far, this works only for files in the exact form of three websites.
It is extended to 3MF files of any origin and to links in text files. Suggested in pull request 1.

## User story

As a maker who adds models from many sources, I want their files to fill in as much as they reliably say, so that I have less to type.

## Requirements

All rules for reading files stay as they are, unless stated here. In particular, a record in the folder counts instead of its files (RDM-03, CLN-17), nothing
entered is overwritten (RDM-05), and a field stays empty if files contradict each other (RDM-06).

### 3MF files

| ID | Requirement | Priority |
|----|-------------|----------|
| RDM-16 | Creator, license and the first sentence of the description are read from every 3MF file, not only from those of MakerWorld. The title (RDM-11) and the website as source link (RDM-09) still come only from files of MakerWorld. | Must |
| RDM-17 | If no file names a designer, the uploader of the print profile is entered as creator and marked as such in the text: "Maker Max (uploader)". It can be searched and edited like any other. If files name different designers, the field stays empty. | Must |
| RDM-18 | The license of a file that is not from MakerWorld is only taken over if 3D Butler recognizes it (RDM-07). For files of MakerWorld, RDM-13 holds. | Must |

### Links in text files

| ID | Requirement | Priority |
|----|-------------|----------|
| RDM-19 | If the files name the page of the model in a known place, only this link is used, as today: in a link file, in the first line of the README of Thingiverse or in the PDF of Printables. | Must |
| RDM-20 | Otherwise, all links in the `.txt` and `.md` files directly in the folder that lead to a page of these websites become source links, each once: MakerWorld, Printables, Thingiverse, Cults, Thangs, MyMiniFactory, GitHub and GitLab. Here, several links do not contradict each other. | Must |
| RDM-21 | If links are found by RDM-20, the bare address of MakerWorld (RDM-09) is not added. | Should |
| RDM-22 | Links to GitHub and GitLab never count when a new model is compared with the library (ADD-52), wherever they come from: many models share a library from there. | Must |

## Acceptance criteria

- **AC-1** (RDM-16): Given a 3MF file with the designer "Maker Max", the license "CC BY 4.0" and the description "A tray for pens. It has two parts.", but without the account
  of MakerWorld, when it is added, then creator, license and "A tray for pens." with the name of the file are filled, and the title and source links are as without it.
- **AC-2** (RDM-17): Given a file without designer, with the uploader "Maker Max", then the creator is "Maker Max (uploader)". Given another file with the designer "Jo", then it is "Jo".
- **AC-3** (RDM-17, RDM-06): Given two files with different designers and one uploader, then the creator stays empty.
- **AC-4** (RDM-18): Given such a file with the license "Ask me first", then the license stays empty.
- **AC-5** (RDM-19): Given the README of Thingiverse with its link in the first line and "based on" with another link below, then only the first one is a source link.
- **AC-6** (RDM-20): Given `notes.txt` with a page of Printables, the same one again, one of GitHub and one of another website, then the first and the third are source links.
- **AC-7** (RDM-21): Given a 3MF file of MakerWorld and `notes.txt` with a page of Thingiverse, then only the latter is a source link.
- **AC-8** (RDM-22): Given a model with a link to GitHub in the library, when another one with the same link and no file in common is added, then there is no question.
- **AC-9** (RDM-03): Given a folder with a record without creator and a 3MF file with a designer, when it is imported, then the creator stays empty.

## Technical notes

- `Designer`, `Description`, `LicenseTerms` and the dates are names of the 3MF Core Specification (checked 2027-01-01). Slicers for MakerWorld write `License` instead of
  `LicenseTerms`, and `ProfileUserName` for the uploader.
- Titles of other 3MF files are not used, since slicers also write "unsaved" there (seen in the language of the user).
- In the collection at hand, every 3MF file with a designer is from MakerWorld, and none has an uploader without a designer. So RDM-16 to RDM-18 can only be
  tested with generated files there.

## Out of scope

- The number of the model in 3MF files of MakerWorld as link, until there is a file with a usable one (Q-551). In the three files at hand, `DesignModelId` is "US" and 14
  other characters, from which the page cannot be found. The author of pull request 1 was asked for examples.
- Links in `.scad` files, until there are examples (Q-552). Libraries that come with a model also have links.
- Creator, license and parameters in the text of OpenSCAD files: their form is free.
- The number at the end of a folder name as link to Thingiverse: the README has it as well (user, 2027-01-01).

## Open questions

None. Q-550 to Q-552 were answered by the user (2027-01-01); see `specs/open-questions.md`.
