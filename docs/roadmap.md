# Roadmap

Every step goes the same way: spec approved, tests written, built until all tests pass, checked by the user. Claude asks before starting a step.

## Next

In this order, which can still change. A step gets its number, the next free one, when work on it starts, and keeps it.

- Maintenance: the code for the launchers sorted by system, one part each for macOS, Windows and Linux; nothing changes for users
- A finer icon: small sizes, margins on macOS
- What a 3MF file says about itself, with its pictures, on the page of the model
- Details of new models from 3MF files of any origin, and links from text files
- Details from files for models that are in the library already, on request
- The download address stored by Windows and macOS as source link, if there is no other
- 3D Butler as a Docker container on the user's own computer, with a container mode: "Download" and "Copy path" in place of "Open" and "Show folder"

## Deferred

These may come later, each after a decision of the user. Smaller ideas are collected apart from this list.

- Descriptions with formatting (Markdown)
- Lychee slicer project files
- Faster reading of large 3MF files
- Languages of the user interface
- Updates for the Flatpak (Linux) without Homebrew; deferred indefinitely
- Installing and updating on Windows with a package manager (WinGet)
- 3D Butler as a Docker container on a NAS or server, used from other computers
- "Collapse all" and "Expand all" on the page of a group
- Keywords for several models at once
- Part names from file names by a regular expression

## Done

| Step | What it brought | Version |
|------|-----------------|---------|
| 1 | The first usable 3D Butler: overview with categories, search and filters, settings, importing a folder | |
| 2 | Details page: editing, keywords, files, part names, renaming and moving models; light and dark appearance | 0.2.0 |
| 3 | 3D view and thumbnails for STL and 3MF, pictures from FreeCAD files; tidying file names, deleting | 0.3.0 to 0.3.5 |
| 4 | Finding new model folders with a rescan, importing many folders at once | 0.4.0, 0.4.1 |
| 5 | Groups: recognizing, importing, showing and editing them, managing their members | 0.5.0 to 0.5.5 |
| 6 | Automated tests on Windows, Linux and macOS; links to licenses | 0.6.0 |
| 7 | Own creations: marked with an icon, with a filter of their own | 0.7.0 |
| 8 | Starting without a terminal; downloads for macOS, Windows and Linux; fixing folder problems with a click | 0.8.0 to 0.8.5 |
| 9 | OBJ, OpenSCAD and Fusion files; sorting a group's own files into members | 0.9.0 to 0.9.2 |
| 10 | A window of its own instead of a browser tab; the first proper release | 0.10.0 to 1.0.0 |
| 11 | Photos and screenshots as thumbnails | 1.1.0 |
| 12 | Installing with Homebrew on macOS | |
| 13 | "What's new" after an update | 1.1.0 |
| 14 | STEP and G-code files, with print details | 1.1.0 |
| 15 | Sections that can be collapsed | 1.1.0 |
| 16 | Part names in place of file names | 1.1.0 |
| 17 | The top bar stays visible while scrolling | 1.1.0 |
| 18 | Categories of any depth, changed where they are shown | 1.1.0 |
| 20 | "What is this folder?": sorting out untidy libraries, splitting and combining models | 1.2.0 |
| 21 | Changing keywords on the overview | 1.1.0 |
| 22 | Help for new users: explanations of the pages and a sample model | 1.3.0 |
| 23 | Dialogs instead of pages, and keys for them | 1.2.0 |
| 24 | The category as a trail in the top bar | 1.3.0 |
| 25 | Editing the details where they are shown | 1.3.0 |
| M1 to M3 | Maintenance: specs, code of the web interface and tests sorted by area, with corrections of the errors found on the way | 1.4.0 to 1.4.12 |
| 26 | Warning about models that are in the library already, faster import of many folders, adding models on the page of a group, a way back to the search results, the first start as a dialog, the filter in the top bar, pages for categories and keywords, protection against other websites | 1.4.16 to 1.4.22 |
| 27 | ZIP archives: adding them like folders, showing what is in them with previews, a filter for archives, and unpacking them in the library | 1.5.2 to 1.5.4 |
| 28 | A lasting hint about models that are not adopted yet | 1.5.5 |
| 29 | Automatic update of the Homebrew cask with each release | |
| 30 | Title, creator, source link, license and a short description from the files of a download; "Add model" only asks for files, title and category | 1.5.6 |
| 31 | A category proposed from the PDF in a download from Printables | 1.5.7 |
| 32 | Downloads from Thingiverse, with their folders for files and pictures, become one model | 1.5.8 |
| 33 | Installing and updating with Homebrew on Linux | |
| 34 | Editing files directly in the file table of the details page: part names, adding and deleting; the thumbnail shown by the icon of its preview | 1.6.1 |

The details of the steps, with their sub-steps such as 8c or 20a, are in this file as of the tag `v1.3.0`.

## Withdrawn

Never built, or removed again:

| Feature | Reason |
|---------|--------|
| Loading metadata from websites | user, 2026-12-17: entering it by hand is good enough |
| Handing files over to a slicer | 2026-12-14: "Open" already opens them in the slicer |
| Importing from websites | 2026-12-17: the websites block automated access, and 3D Butler does not use the internet |
| FreeCAD backup files as a file type | user, 2026-12-23 |
| Model folders inside model folders (step 19) | user, 2026-12-25: too close to groups; files in sub-folders and "What is this folder?" (step 20) took its place |
| Marking a folder as a group by hand | user, 2026-12-26 |
| Moving instead of copying when importing | user, 2026-12-26 |
| Starting 3D Butler at login | user, 2026-12-26 |
