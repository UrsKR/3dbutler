# Dialogs, appearance, guidance

- Status: Implemented (approved by the user 2026-12-26; the corrections of Q-463 to Q-468 are in version 1.4.9, the icons in 1.4.15)
- Replaces: SPEC-032, SPEC-052, SPEC-055, stage 23a of SPEC-061, and INE-24 of SPEC-063
- Related: editing in place (INE-05, INE-33); details pages and editing (DET-13, FED-12); adding and importing (DLG-20 to
  DLG-39); library, records and deleting (TRS-01, TRS-02); sorting out folders (CLN-07)

## Purpose

3D Butler looks and behaves the same everywhere: short decisions are made in a dialog over the page, with the same keys, in
light or dark. New users learn on the page itself how the library is organized, and after an update everybody learns once
what has changed.

## Terms

- **Dialog:** a window of 3D Butler over the page, which cannot be used meanwhile.
- **Main button:** the blue button that carries out what the dialog or page is for, e.g. "Save" or "Delete".
- **Box:** an explanation at the lower edge of a page, which can be used meanwhile.
- **Sample model:** the model 3DBenchy, which a new library starts with.

## Requirements

### Dialogs

| ID | Requirement | Priority |
|----|-------------|----------|
| DLG-01 | A short decision, after which the user goes on where they were, is a dialog over the page: settings, "Add model" and "Add folder / archive", choosing a group, deleting, showing new names, losing details (CLN-07), and the history of "What's new". The page below keeps its place, e.g. filters and scroll position. Work in several steps and long lists are pages: splitting, combining, "What is this folder?", the list of folders to import, and keywords. | Must |
| DLG-02 | If something is refused, the dialog stays open with the reason and with everything that was entered. | Must |
| DLG-03 | After confirming, the dialog closes and the page below shows the new state. If this page no longer exists, or the library is another one, the page that follows is shown, e.g. the overview. | Must |
| DLG-04 | What is done besides the main button, e.g. "Ask again" in the settings, leaves the dialog open. | Must |
| DLG-14 | Every question and every message of 3D Butler is shown by 3D Butler itself, not by the browser. The main button names the action, e.g. "Quit". Only the question about unsaved changes (DET-13) comes from the browser. | Must |
| DLG-15 | If 3D Butler does not answer when a dialog is to be opened or saved, a message says so. The page stays with everything that was entered. | Must |
| DLG-10 | When a dialog opens, its beginning is visible and its first field has the focus; in a question it is "Cancel", so that a plain Enter does nothing. The focus stays in the dialog and returns to where it was. | Must |
| DLG-16 | A long dialog scrolls in itself, never sideways. Its deciding buttons stay visible. | Must |
| DLG-12 | A dialog that has an address of its own can also be opened as a page, e.g. without JavaScript. It then works the same way. | Should |

### Keys and buttons

| ID | Requirement | Priority |
|----|-------------|----------|
| DLG-05 | Esc does what "Cancel" does, or "Close", "Back" or "Stop" in its place. A dialog closes at once; what was entered is lost without a question. Only the first two screens of the first start cannot be closed (SET-31). | Must |
| DLG-06 | Esc only closes what is on top: first a list of suggestions, a panel, a menu or the folder browser, then the dialog, then the box. | Must |
| DLG-07 | Cmd+Enter on macOS, Ctrl+Enter on Windows and Linux, presses the main button of the dialog on top, also from within a text field and also for deleting. It never does more than the button: if this is disabled, nothing happens, and questions are still asked. | Must |
| DLG-11 | Both keys also work when splitting and combining, in "What is this folder?" and in the list of folders to import. On the first start, Cmd+Enter or Ctrl+Enter also presses "Continue". | Must |
| DLG-08 | The buttons show their keys as the system writes them: "⌘↩" or "Ctrl+Enter", and "Esc". Screen readers get them as keys, not as part of the name. | Must |
| DLG-17 | The deciding buttons are at the end on the right, first "Cancel", then the main button. Other actions are on the left; only "Later" in "What is this folder?" is between the two. | Must |

### Appearance

| ID | Requirement | Priority |
|----|-------------|----------|
| APR-01 | In the settings, the user chooses "Light", "Dark" or "Follow system". At first, and as long as nothing is chosen, it is "Follow system". | Must |
| APR-02 | With "Follow system", a change of the system is followed at once, without loading the page again. | Must |
| APR-03 | The choice holds for every browser and for the window of 3D Butler on this computer. Saving it changes the page below at once, which is not loaded again if nothing else was changed. | Must |
| APR-04 | Everything can be read in light and dark: the contrast of text is at least 4.5:1. | Must |
| APR-05 | No page appears in the wrong appearance first. | Should |
| APR-06 | Chips are as wide as their text, and distances between headings, hints and choices are the same everywhere. | Should |

### Icons

| ID | Requirement | Priority |
|----|-------------|----------|
| ICO-01 | All icons in the pages, the dialogs and the folder browser are those of Lucide in the table below. The application icon and the license buttons stay as they are. | Must |
| ICO-02 | The icons used are part of 3D Butler, with the license of Lucide (ISC; MIT for the icons that come from Feather). Nothing is loaded from the internet (NFR-02). | Must |
| ICO-03 | Icons have the color of the text around them and so follow light and dark at once, including highlights and the parts with a color of their own. Their contrast to the background is at least 3:1 in both. The picture of a model without a thumbnail has a color for each appearance. | Must |
| ICO-04 | Every icon that does something has its name as tooltip and for screen readers. | Must |

| Where | Icon of Lucide |
|-------|----------------|
| Open in browser | `globe` |
| Rescan library | `refresh-cw` |
| Settings | `settings` |
| Quit 3D Butler | `power` |
| Edit, rename (all pens), pointer over what can be edited | `pencil` |
| Pointer over the keywords of a group, which cannot be edited (KWO-09) | `pencil-off` |
| Delete, remove from all models | `trash-2` |
| Add to a group, change group | `group` |
| Split into models | `split` |
| Add model to this group | `package-plus` |
| Own creation | `hammer` |
| Top bar of a details page, for the results it was opened from (OVR-28): a search, "Own creations", "New models" | `search`, `hammer`, `refresh-cw` |
| Use as thumbnail | `image` |
| Is the thumbnail | `image` with a small green `check` |
| Thumbnail is chosen automatically | `image` with a small blue `bot` |
| Show in the 3D view, picture of a model without a thumbnail | `box` |
| Reset view | `rotate-ccw` |
| Open file | `square-arrow-out-up-right` |
| Show in file manager | `folder-open` |
| Unpack a ZIP archive | `package-open` |
| Tidy name, tidy file names | `broom` |
| Add files | `file-plus` |
| Move own model files into member folders | `folder-input` |
| Folder browser: folder above | `folder-up` |
| Folder browser: folder in the list | `folder` |
| Folder browser: ZIP archive in the list (ADD-62) | `file-archive` |
| Menus and sections that can be collapsed | `chevron-down` |
| Remove a keyword | `x` |
| Link that opens in a new tab (ADD-57) | `arrow-up-right` |

### How this page works

| ID | Requirement | Priority |
|----|-------------|----------|
| GDE-02 | The footer of the overview and of every details page has "How this page works". On the overview it shows the box "How your library is organized", on a details page the box "How this page works" with a text for models or for groups. Other pages have neither. | Must |
| GDE-13 | A box is at the middle of the lower edge and does not block the page. While it is open, everything that it calls highlighted is highlighted as under the pointer: on the overview the lists of categories and keywords, on a details page every place that can be edited, for a group also "Add model to this group". | Must |
| GDE-05 | A box is closed with "Close" or Esc. It stays when the page is loaded again, but not on another page. If it is higher than the window, it scrolls and its buttons stay visible; the page can be scrolled so far that nothing remains under the box. | Must |
| GDE-01 | A new user gets each box once by itself: that of the overview after the first start, that of a model when they open the first page of a model. That of a group is only shown on request. Existing users get none by themselves. | Must |
| GDE-14 | The boxes lead to each other. "Show me a model" on the overview opens the sample model or, without it, the first model by title, with its box; without any model there is no such link. "How your library is organized" on a details page opens the overview with its box, where "Back to the model" or "Back to the group" leads back. | Must |
| GDE-03 | The box of the overview first says what a model, a category, a keyword and a group are, and then shows an example of how they are stored as folders. | Must |

### Sample model

| ID | Requirement | Priority |
|----|-------------|----------|
| GDE-07 | If the library folder chosen on first start is new or empty, the sample model is added without asking, once models were imported or "Add folder / archive" was left (SET-42), unless the user has a 3DBenchy (SET-43). The first start announces it, and the box of the overview mentions it as long as the model exists. Hidden files and system files do not count. If the folder holds anything else, if the library is changed later, or in a run with `--library`, there is no sample. | Must |
| GDE-08 | The sample model has one 3MF file, unchanged from its publisher, and every field is filled (see below). It is part of 3D Butler; adding it needs no internet access. | Must |
| GDE-09 | It is an ordinary model that can be edited, moved and deleted. 3D Butler never adds it again. | Must |
| GDE-11 | If it cannot be written, the library is opened all the same, and a message says why. | Must |

| Field | Value |
|-------|-------|
| Title | 3DBenchy |
| Category | 3D Printing / Benchmarks |
| Description | A small boat for testing and calibrating 3D printers. Probably the most printed 3D model of all. (This is an example, edit or delete it as you like.) |
| Keywords | benchmark, calibration, sample |
| Creator | Daniel Norée, Paulo Kiefe |
| License | CC0 1.0 |
| Source link | `https://www.3dbenchy.com/` |

### What's new

| ID | Requirement | Priority |
|----|-------------|----------|
| NEW-01 | After an update, a dialog "What's new in 3D Butler <version>" is shown on the first page that is opened. It has the changes of every version since the last one the user has seen, newest first. | Must |
| NEW-02 | Once closed, it does not come back for this version. Which version was seen is kept with the settings, not in the library. | Must |
| NEW-05 | After a first installation, there is no such dialog. | Should |
| NEW-06 | The footer of every page has the version and "What's new", which shows the changes of all versions with their dates, newest first. Versions without a description are left out. | Should |
| NEW-07 | The texts say in plain words what the user can do now or what behaves differently, without requirement IDs or build steps. They are part of 3D Butler and need no internet access. | Must |

### Pages that do not exist

| ID | Requirement | Priority |
|----|-------------|----------|
| GDE-18 | If an address leads nowhere, e.g. because a model or group was deleted, a page of 3D Butler says so and leads to the overview. | Should |

## Texts of the boxes

"How your library is organized":

> - A **model** is one thing you print, with all its files: CAD sources, printable files, pictures.
> - A **category** sorts your models, like "Home" or "Home / Kitchen".
> - A **keyword** describes a model in any category, like "gift" or "wall mount".
> - A **group** holds models that belong together, like the parts of a shelf system.
> - Click a highlighted category or keyword to see only its models.
>
> On your disk, models, categories and groups are folders:
>
> ```
> Home                    category
>   Kitchen               category
>     Lid rack            model
>       Lid rack.stl
>   Shelf system          group
>     Bracket             model
>     Board               model
> ```
>
> If 3D Butler is unsure what a folder is, it asks you.
>
> *(only with the sample model)* We added a sample model, 3DBenchy, so that you can look around.

"How this page works" for a model:

> - Click what is highlighted to change it: name, category, keywords, creator and the other details.
> - The pen at "Files" adds, names and deletes files.
> - Turn the 3D view with the mouse, zoom with the wheel.
> - The icons in a file's row show it in the 3D view or open it in its program.

"How this page works" for a group:

> - Click what is highlighted to change it: name, category and description. The keywords come from the members.
> - The pen at "Files of the group" adds, names and deletes the group's own files.
> - Every member is a model. Click its name to open its page.
> - The icon at "Members" adds a model from your library, a new one or a folder.
> - Turn the 3D view with the mouse, zoom with the wheel.

## Acceptance criteria

| ID | For | Given / When / Then |
|----|-----|---------------------|
| AC-DLG-01 | DLG-01, DLG-05, DLG-10 | Given a filtered overview, when the user opens the settings, chooses "Dark" and presses Esc, then nothing is saved, the filter is unchanged, and the settings icon has the focus. |
| AC-DLG-02 | DLG-02 | Given a library path that cannot be used, when the settings are saved, then the dialog stays open with the reason and the path. |
| AC-DLG-03 | DLG-03, APR-03 | Given the page of "Vase" with text typed in the panel of a field, then the settings cannot be opened before it is saved or canceled (INE-33). Given text typed in the search field of the overview, when "Dark" is saved in the settings, then the overview is dark and the text is still there. |
| AC-DLG-04 | DLG-03 | When another library is chosen on the page of "Vase", then the overview of that library is shown. When "Vase" is deleted, then the overview is shown. |
| AC-DLG-05 | DLG-04 | When "Ask again" is chosen for an ignored folder, then the settings stay open without it; after closing them, the page below shows the new state. |
| AC-DLG-06 | DLG-14, DLG-10 | When "New folder" is chosen in the folder browser, then its name is asked for in the folder browser. Enter creates it and shows it; Esc only closes the question. A name that is refused stays, with the reason. |
| AC-DLG-07 | DLG-15 | Given 3D Butler does not answer, when "Settings" is chosen, then a message says so, and the page is still there. |
| AC-DLG-08 | DLG-10, DLG-07 | Given the question before deleting a model, then plain Enter deletes nothing, and Cmd+Enter or Ctrl+Enter deletes it. |
| AC-DLG-09 | DLG-10, DLG-16 | Given a window of 900 x 500 pixels and ten versions since the last one seen, when 3D Butler is opened, then the dialog shows the title and the newest version, and "Close" is visible without scrolling. |
| AC-DLG-10 | DLG-16 | Given a window 420 pixels wide, then no dialog scrolls sideways, and the main button of each is visible. |
| AC-DLG-11 | DLG-12 | Given JavaScript is off, when "Settings" is chosen, then the settings are shown as a page and can be saved. |
| AC-DLG-12 | DLG-06 | Given the folder browser over the settings, when Esc is pressed, then only the folder browser closes. Given a box and an open panel, the first Esc closes the panel and the second the box. |
| AC-DLG-13 | DLG-07, DLG-11 | Given the first start with a path, when Cmd+Enter or Ctrl+Enter is pressed, then it is saved. The same goes for "Split", "Combine", "Continue" and "Import selected folders". Holding the key does nothing more. |
| AC-DLG-14 | DLG-08, DLG-17 | Given the settings, then "Cancel" with "Esc" is to the left of "Save" with "⌘↩" on macOS and "Ctrl+Enter" on Windows and Linux. For a screen reader, the button is called "Save". |
| AC-DLG-15 | APR-01, APR-02 | Given settings without a choice and a dark system, then every page is dark. When the system becomes light, then the open page does, too. |
| AC-DLG-16 | APR-01, APR-05 | Given "Dark" was saved and a light system, then every page is dark from the start, also in another browser. |
| AC-DLG-17 | APR-04 | Given light or dark, when the main pages, the dialogs and the boxes are measured, then the contrast of every text is at least 4.5:1. |
| AC-DLG-18 | APR-06 | Given a card of a group with three members, then "Group · 3 members" is a chip as wide as its text. |
| AC-DLG-19 | GDE-01, GDE-03, GDE-07, GDE-08 | Given a first start with a new or empty folder, when "Add folder / archive" was left with "Not now", then the overview shows its box with the sentence about 3DBenchy, and the library holds it in 3D Printing / Benchmarks with all fields. The box does not come back by itself. |
| AC-DLG-20 | GDE-01 | Given a new user has closed the first box, then the first page of a model shows its box, and the next one does not, also after a restart. Given settings of an older version, no box appears by itself. |
| AC-DLG-21 | GDE-02 | When "How this page works" is chosen on the overview, on the page of "Hook" and on that of the group "Shelf", then each shows its box. The keywords page and the settings have no such link. |
| AC-DLG-22 | GDE-13, GDE-05 | Given the box of "Hook", then all places that can be edited are highlighted. After editing the creator, the box is still there. After "Close", nothing is highlighted. |
| AC-DLG-23 | GDE-14 | Given the box of "Hook", when "How your library is organized" and then "Back to the model" are chosen, then the page of "Hook" is shown with its box. The same goes for a group with "Back to the group". |
| AC-DLG-24 | GDE-14 | Given a library without the sample model, then "Show me a model" opens the first model by title. In an empty library, there is no such link. |
| AC-DLG-25 | GDE-07 | Given a first start with a folder that holds a model, then no sample model is added. The same goes for a library that is changed to an empty folder later. |
| AC-DLG-26 | GDE-09 | Given the sample model is deleted, when 3D Butler is started again or the library is rescanned, then it stays gone. |
| AC-DLG-27 | GDE-11 | Given the sample model cannot be written, then the overview is shown with the reason, and nothing of it is left in the library. |
| AC-DLG-28 | NEW-01, NEW-02 | Given 1.1.0 was seen last and 1.3.0 is started, then the dialog shows 1.3.0 and then 1.2.0. After closing it, also with Esc, it does not appear again. |
| AC-DLG-29 | NEW-05 | Given a first start, then no "What's new" appears by itself. |
| AC-DLG-30 | NEW-06 | When "What's new" is chosen in the footer, then all versions with a description are listed, newest first. |
| AC-DLG-31 | GDE-18 | Given the address of a deleted group or `/abc`, then a page says "This page does not exist (any more)." and has a link to the overview. |
| AC-DLG-32 | ICO-01, ICO-04 | Given the overview, the page of a model, the page of a group, a page whose part names are edited and the folder browser, then every icon is the one of the table and has its name. |
| AC-DLG-33 | ICO-02 | The license of Lucide is part of the download and named in `LICENSE.md`, and no page loads anything from another computer. |
| AC-DLG-34 | ICO-03 | Given light and dark, then the contrast of every icon to its background is at least 3:1. When the appearance is changed, then the icons change without loading the page again. |

## Decisions

- **Esc closes a dialog without asking,** since its decisions are short.
- **Cmd+Enter or Ctrl+Enter also deletes,** since it takes two keys and the question names what will be lost.
- **A click next to a dialog does not close it,** so that nothing is lost by accident.
- **While something is saved or copied, a dialog cannot be closed,** so that the result is always seen.
- **The boxes explain what they lie on.** So they are no dialogs, and there is no tour in several steps.
- **Keywords are a page without these keys,** since every row there is an action of its own.
- **The icons are those of Lucide, not Font Awesome:** they are thin lines, as in 3D Butler from the start; the free icons of Font
  Awesome are mostly solid shapes (user, 2026-12-28). Only those used are bundled. Lucide has none for "is the thumbnail" and
  "chosen automatically"; these are put together from two each.
- **The pointers are PNG files,** since sources differ on whether SVG pointers are sharp on dense screens.
- **The sample model is 3DBenchy,** because many know it and its publisher has released it under CC0 1.0
  (`https://www.3dbenchy.com/license/`, checked 2026-12-26). No trademark in its name was found; the registers were only
  searched by the user.
- **The changes are written once,** in the metainfo file, so that the software centers of Linux show the same texts. Their
  wording is not tested but read before each version (NEW-07).

## Technical notes

- Settings without a last seen version come from 1.0.x and count as "1.0.0".
- The sample model has the same ID in every library, so that it is found under any title. Its file is
  `Single-part/3DBenchy.3mf` from `https://github.com/CreativeTools/3DBenchy`.

## Out of scope

- Other colors and themes; other languages (SPEC-042).
- Shortcuts for other actions, e.g. for opening the settings.
- A manual, videos, and a sample group.
- Looking for new versions.
- What the settings contain, choosing the library folder, and the notice that 3D Butler has stopped: area "Settings, start,
  window".

## Open questions

None. Q-463 to Q-469 were answered by the user (2026-12-26); see `specs/open-questions.md`.
