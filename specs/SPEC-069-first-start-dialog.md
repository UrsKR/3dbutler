# SPEC-069: The first start as a dialog

- Status: Approved (user, 2026-12-28), also the split into three screens; roadmap step 26c, built in 1.4.19, waits for the user's check
- Owner: (user)
- Related: areas "Settings, start, window" (SET-05, SET-07, SET-09, SET-15, SET-17, SET-20, SET-21, LCH-08), "Dialogs, appearance,
  guidance" (DLG-02, DLG-05 to DLG-08, DLG-11, DLG-12, GDE-01, GDE-07, GDE-11), "Overview" (OVR-25)

## Purpose

On the first start, the user sees 3D Butler itself, and in front of it a dialog with three screens, in place of a separate page that
looks different from everything that follows:

1. the welcome, with the choice how to begin,
2. the folder, with a text that fits the choice,
3. importing models or adopting those that are there, depending on the choice.

## User story

As a new user, I want to see at once what kind of program I have started, so that I know what I choose a folder for.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| SET-29 | On first start, the welcome is a dialog in front of the overview. Its first screen has the text below and the choice (SET-35), its second one the folder (SET-45). It takes the place of the welcome page. | Must |
| SET-30 | The overview behind it looks as it does after a start with an empty folder: 3DBenchy with its picture, its category and its keywords in the side bar, without the box "How your library is organized". It is only a picture and cannot be used. There is no library behind it: no folder is created and nothing is written before the user saves. | Must |
| SET-31 | The first two screens cannot be closed without choosing a folder; Esc does nothing in them. The first one has "Quit 3D Butler" on the left, which quits after the usual question (LCH-08). | Must |
| SET-32 | After the second screen, the folder is saved, and the third one follows from the choice (SET-38, SET-39). It has no "Back", since the library exists by then. The box "How your library is organized" appears once no dialog is open any more (GDE-01). | Must |
| SET-33 | If the folder is refused or the settings cannot be saved, the second screen stays with the reason and what was entered. | Must |
| SET-34 | As before, every page that needs the library and the settings lead here as long as no folder is chosen, and it works without JavaScript. | Must |
| SET-35 | The first screen offers "A new or empty folder" and "The folder with your current collection". Choosing one leads straight to the second screen, without another button, as in "Add model to this group" (MEM-09). Neither has the focus at first, so that none looks selected (Q-518). | Must |
| SET-45 | The second screen asks for the folder, with a title and a text that fit the choice (below). On the left, it has "Back", which leads to the first screen; what was entered is lost (as in MEM-16). "Continue" saves the folder. | Must |
| SET-36 | **A new or empty folder** must not exist yet or be empty; hidden files and system files do not count (GDE-07). Any other folder is refused. | Must |
| SET-37 | **The current collection** must be a folder with at least one printable file or CAD file in it or in its sub-folders, at any depth. Any other folder is refused. If it has other files but no models, the message suggests a new folder in it. | Must |
| SET-41 | A refusal says what is wrong and, if the folder fits the other choice, says that "Back" leads to it. As with every path, this is said below the field as soon as it is left (SET-07). | Must |
| SET-38 | After a new or empty folder, the third screen is "Add folder" (ADD-40) in front of the overview, which is still empty. Only here, its title is "Import your models", and its button "Cancel" is called "Not now" and leads to the overview. | Must |
| SET-44 | After "Not now" in "Add folder", or Esc, a hint at the top right points to "Add": "You can import your models here at any time." It does not block the page. It goes away with its button "Close", with Esc or when "Add" is opened, and does not come back. | Must |
| SET-42 | The sample model is added last: when the overview is opened and no import is running, so after the import or after "Add folder" was left without importing. This also applies if 3D Butler was quit before that. | Must |
| SET-43 | If the library then has a 3DBenchy of the user, the sample model is not added, so that theirs is the only one, also if they changed it. It counts as one if it has the same file, the same source link or the same title as the sample model (ADD-51 to ADD-53), also as a member of a group. The user is not asked. | Must |
| SET-39 | After the current collection, a dialog asks, e.g., "Adopt the 42 models in this folder?" and says that each gets a small file with its details and that nothing is moved or renamed. "Adopt" does what "Rescan library" does (ADD-01), with the same report afterwards, including the unclear folders (CLN-01). "Not now" changes nothing. | Must |
| SET-40 | If there is nothing to adopt, because all models have been managed with 3D Butler before or all folders are unclear, there is no question, and the overview is shown. After "Not now", the overview offers the same again in place of "There are no models yet.", as long as no model is shown and there is something to adopt. | Must |

## Text

Screen 1:

> **Welcome to 3D Butler!**
>
> 3D Butler helps you organize your 3D models: the files for printing, the CAD files and the documents that go with them.
>
> Where do you want to keep your models?
>
> - [ **A new or empty folder:** you get a sample model to look at and can import your existing models next. ]
> - [ **The folder with your current collection:** 3D Butler adopts the models in it and suggests changes that make it more
>   manageable. ]
>
> 3D Butler changes nothing in your collection without your consent.
>
> [ Quit 3D Butler ]

Screen 2 after "A new or empty folder":

> **Choose a new or empty folder**
>
> 3D Butler will keep your models in this folder. If it does not exist yet, it is created.
>
> Library folder: [ ... ] [ Choose ... ]
>
> [ Back ] [ Continue ]

Screen 2 after "The folder with your current collection":

> **Choose the folder with your current collection**
>
> Choose the folder that has all your models in it or in its sub-folders. Nothing in it is changed yet.
>
> Library folder: [ ... ] [ Choose ... ]
>
> [ Back ] [ Continue ]

Screen 3 is "Import your models" (SET-38) or, e.g., "Adopt the 42 models in this folder?" (SET-39).

## Changes to the areas

When this is built, SET-05 speaks of the dialog in place of the welcome page, and SET-29 to SET-45 are added to the area. DLG-05
gets the exception of SET-31, GDE-07 the time of SET-42 and the exception of SET-43, and LIB-12 names the sample model accordingly.
Unchanged are the page for a missing library folder (SET-19) and the settings page for a damaged settings file (SET-21).

## Acceptance criteria

- **AC-1** (SET-29, SET-30): Given a first start, then the overview is visible with the dialog "Welcome to 3D Butler!" in front of it.
  Behind it are 3DBenchy with its picture and the category "3D Printing / Benchmarks". The search and the icons of the top bar can
  be reached neither with the mouse nor with the keyboard.
- **AC-2** (SET-30): Given a first start, when 3D Butler is quit without choosing a folder, then there is neither a settings file nor
  a new folder.
- **AC-3** (SET-31): Given either of the first two screens, when Esc is pressed twice, then it is still open. When "Quit 3D Butler" is
  chosen on the first one and confirmed, then 3D Butler has stopped.
- **AC-4** (SET-32, SET-38, SET-42): Given "A new or empty folder" was chosen, when a new folder is entered and "Continue" is chosen,
  then "Import your models" opens, without "Back", and the library is still empty. After "Not now", the overview shows the sample model
  and the box "How your library is organized".
- **AC-5** (SET-33): Given the path of a file on the second screen, when "Continue" is chosen, then the screen says why it cannot be
  used, and the path is still there.
- **AC-6** (SET-45): Given the second screen, when "Choose ..." is chosen, then the folder browser opens in front of it. Esc there
  closes only the folder browser.
- **AC-7** (SET-34): Given a first start, then the addresses of the settings and of the Keywords page lead to the dialog. After a
  folder was chosen, the address of the first start leads to the overview.
- **AC-8** (SET-35, SET-45): Given the first screen, then it has no field for a folder. When one of the two is chosen, then the second
  screen has the title and the text that fit it. "Back" leads to the first screen, and nothing is saved or created.
- **AC-9** (SET-36, SET-41): Given a folder with `Hook/hook.stl` and the choice "A new or empty folder", then it is refused, and the
  message names the other choice. After "Back" and the other choice, it is accepted. A folder with only `.DS_Store` counts as empty.
- **AC-10** (SET-37, SET-41): Given the choice "The folder with your current collection", then an empty folder, one that does not exist
  and one with only `notes.txt` are refused, each with its reason. A folder with only `a/b/c/part.FCStd` is accepted.
- **AC-11** (SET-39): Given a collection with 3 clear folders and 1 unclear one, when it is saved, then no file is written, and the
  dialog asks about 3 models. After "Adopt", they are shown, every other file is unchanged, and the overview says that 3D Butler is
  not sure about 1 folder.
- **AC-12** (SET-40): Given the same collection, when "Not now" is chosen, then nothing is written, and the overview offers to adopt
  the 3 models. Given a collection in which every model has a record, then it is shown at once, without a question.
- **AC-13** (SET-42): Given a new folder, when a folder with "Hook" is imported in "Add folder", then the library has "Hook" during the
  import and no sample model; afterwards it has both. Given 3D Butler is quit while "Add folder" is open, when it is started again
  and the overview is opened, then the sample model is there.
- **AC-14** (SET-43): Given the imported folder holds a model "3dbenchy" with a changed file, or one with another title and the file of
  the sample model, then the sample model is not added, and the imported model is as it was imported. It is not added later either.
- **AC-15** (SET-38, SET-44): Given the third screen after a new folder, then it has "Not now" in place of "Cancel". When it is chosen,
  then a hint points to "Add". After closing it and loading the page again, there is none. When "Add folder" is opened from the menu,
  then it has its usual title and "Cancel", and no hint follows.

## Decisions

- **The two cases are a choice, not only an explanation** (user, 2026-12-28). A folder chosen by mistake is noticed at once, and the
  next step fits what the user wants to do.
- **Nothing in the collection is written before "Adopt".** So the last sentence of the text is true.
- **Behind the dialog is only a picture,** no temporary library (user, 2026-12-28). Nobody can add models to a
  folder that disappears later, and nothing has to be cleaned up.
- **The dialog cannot be closed without choosing a folder** (user, 2026-12-28), since nothing behind it works without a library.

- **The sample model comes last, and a 3DBenchy of the user takes priority** (user, 2026-12-28), since they may have changed theirs.
- **One question per screen** (user, 2026-12-28). So the text for the folder can fit the choice, and nothing needs to be preselected
  (Q-518).
- **A folder with other files but no models is refused** (user, 2026-12-28). The message suggests a new folder in it.

## Out of scope

- Proposing a folder for the library.
- Choosing the appearance on the first start.

## Open questions

None. Q-514, Q-515, Q-518 and Q-519 were answered by the user (2026-12-28); see `specs/open-questions.md`.
