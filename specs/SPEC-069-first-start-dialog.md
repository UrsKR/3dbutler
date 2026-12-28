# SPEC-069: The first start as a dialog

- Status: Approved (user, 2026-12-28); roadmap step 26c, built in 1.4.19, waits for the user's check
- Owner: (user)
- Related: areas "Settings, start, window" (SET-05, SET-07, SET-09, SET-15, SET-17, SET-20, SET-21, LCH-08), "Dialogs, appearance,
  guidance" (DLG-02, DLG-05 to DLG-08, DLG-11, DLG-12, GDE-01, GDE-07, GDE-11), "Overview" (OVR-25)

## Purpose

On the first start, the user sees 3D Butler itself and in front of it one question, where the models are, in place of a separate
page that looks different from everything that follows.

## User story

As a new user, I want to see at once what kind of program I have started, so that I know what I choose a folder for.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| SET-29 | On first start, the welcome is a dialog in front of the overview, with the same text, field and checks as the welcome page has today (SET-07, SET-09, SET-15, SET-17). It takes the place of this page. | Must |
| SET-30 | The overview behind it is that of an empty library: top bar, search and an empty side bar, without "There are no models yet.". It is only a picture and cannot be used. There is no library behind it: no folder is created and nothing is written before the user saves. | Must |
| SET-31 | The dialog cannot be closed without choosing a folder; Esc does nothing in it. On the left, it has "Quit 3D Butler", which quits after the usual question (LCH-08). | Must |
| SET-32 | After saving, the dialog is gone and the overview shows the models of the chosen folder. The sample model and the box "How your library is organized" follow as before (GDE-01, GDE-07). | Must |
| SET-33 | If the folder is refused or the settings cannot be saved, the dialog stays with the reason and what was entered. | Must |
| SET-34 | As before, every page that needs the library and the settings lead here as long as no folder is chosen, and it works without JavaScript. | Must |

## Changes to the areas

When this is built, SET-05 speaks of the dialog in place of the welcome page, and SET-29 to SET-34 are added to the area. DLG-05
gets the exception of SET-31. Unchanged are the page for a missing library folder (SET-19) and the settings page for a damaged
settings file (SET-21).

## Acceptance criteria

- **AC-1** (SET-29, SET-30): Given a first start, then the overview is visible with the dialog "Welcome to 3D Butler" in front of it.
  The field for the folder has the focus. The search and the icons of the top bar can be reached neither with the mouse nor with
  the keyboard.
- **AC-2** (SET-30): Given a first start, when 3D Butler is quit without choosing a folder, then there is neither a settings file nor
  a new folder.
- **AC-3** (SET-31): Given the dialog, when Esc is pressed twice, then it is still open. When "Quit 3D Butler" is chosen and
  confirmed, then 3D Butler has stopped.
- **AC-4** (SET-32): Given a folder with two models, when it is saved, then the overview shows them, without the dialog and with the
  box "How your library is organized". Given a new folder, then it shows the sample model.
- **AC-5** (SET-33): Given the path of a file, when it is saved, then the dialog says why it cannot be used, and the path is still
  there.
- **AC-6** (SET-29): Given the dialog, when "Choose ..." is chosen, then the folder browser opens in front of it. Esc there closes only
  the folder browser.
- **AC-7** (SET-34): Given a first start, then the addresses of the settings and of the Keywords page lead to the dialog. After a
  folder was chosen, the address of the first start leads to the overview.

## Decisions

- **Behind the dialog is only the picture of an empty overview,** no temporary library (user, 2026-12-28). Nobody can add models to a
  folder that disappears later, and nothing has to be cleaned up.
- **The dialog cannot be closed without choosing a folder** (user, 2026-12-28), since nothing behind it works without a library.

## Out of scope

- Proposing a folder for the library.
- Choosing the appearance on the first start.

## Open questions

None. Q-514 and Q-515 were answered by the user (2026-12-28); see `specs/open-questions.md`.
