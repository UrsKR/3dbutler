# Settings, start, window

- Status: Implemented (approved by the user 2026-12-26; the corrections of Q-470 to Q-477 are in version 1.4.10,
  the first start as a dialog is in 1.4.19, the refusal of requests from other websites in 1.4.22,
  the hint about models that are not adopted yet in 1.5.5)
- Replaces: SPEC-011, SPEC-015, SPEC-016, SPEC-039, SPEC-069, SPEC-072, SPEC-074
- Based on: `docs/adr/ADR-0002-path-picker.md` (folder browser), `docs/adr/ADR-0004-own-window.md` (window)
- Related: library, records and deleting (LIB-01, LIB-11, LIB-12); sorting out folders (CLN-01, CLN-29, FIX-05); adding and importing
  (ADD-01, ADD-09, ADD-28, ADD-40, ADD-45, ADD-51 to ADD-53); groups (MEM-09, MEM-16); overview (OVR-11, OVR-25); editing in place (INE-15);
  dialogs, appearance, guidance (DLG-01 to DLG-17, APR-01, GDE-01, GDE-07, NEW-02)

## Purpose

3D Butler is started like any other program and shows itself in its own window. The user chooses once where the library is,
and can change this and a few other things in the settings.

## Terms

- **Library folder:** the folder that holds all models (LIB-01).
- **Settings file:** the file `settings.json`, in which 3D Butler keeps the settings on this computer.
- **Launcher:** what 3D Butler is started with without a terminal: an app on macOS, an entry in the Start menu on Windows or
  in the applications menu on Linux.
- **Command:** `3dbutler` in a terminal.
- **Window:** 3D Butler's own window. The same pages can also be shown in the browser.

## Requirements

### Settings

| ID | Requirement | Priority |
|----|-------------|----------|
| SET-01 | The gear in the top bar of every page opens the settings: the library folder, the appearance (APR-01), "Force system cursor" (INE-15), what is ignored (CLN-29) and the launcher (LCH-06). | Must |
| SET-04 | The settings are kept in a readable file in the folder that the system provides for the settings of the user's programs, not in the library. | Must |
| SET-20 | If the settings cannot be saved, nothing is changed, and the reason is shown. | Must |
| SET-21 | If the settings file is damaged, 3D Butler starts all the same, says so and asks for the library folder. When it is saved, the damaged file is kept as `settings-damaged.json`. | Must |

### The first start

The first start has three screens: the welcome with the choice how to begin, the folder, and importing models or adopting those that
are there.

| ID | Requirement | Priority |
|----|-------------|----------|
| SET-05 | As long as no library folder is chosen, every page that needs the library and the settings lead to the first start; afterwards its address leads to the overview. | Must |
| SET-29 | On first start, the welcome is a dialog in front of the overview. Its first screen has the text below and the choice (SET-35), its second one the folder (SET-45). | Must |
| SET-30 | The overview behind it looks as it does after a start with an empty folder: 3DBenchy with its picture, its category and its keywords in the side bar, without the box "How your library is organized". It is only a picture and cannot be used. There is no library behind it: no folder is created and nothing is written before the user saves. | Must |
| SET-31 | The first two screens cannot be closed without choosing a folder; Esc does nothing in them. The first one has "Quit 3D Butler" on the left, which quits after the usual question (LCH-08). | Must |
| SET-35 | The first screen offers "A new or empty folder" and "The folder with your current collection". Choosing one leads straight to the second screen, without another button, as in "Add model to this group" (MEM-09). Neither has the focus at first, so that none looks selected (Q-518). | Must |
| SET-45 | The second screen asks for the folder, with a title and a text that fit the choice (below). On the left, it has "Back", which leads to the first screen; what was entered is lost (as in MEM-16). "Continue" saves the folder. | Must |
| SET-36 | **A new or empty folder** must not exist yet or be empty; hidden files and system files do not count (GDE-07). Any other folder is refused. | Must |
| SET-37 | **The current collection** must be a folder with at least one printable file or CAD file in it or in its sub-folders, at any depth. Any other folder is refused. If it has other files but no models, the message suggests a new folder in it. | Must |
| SET-41 | A refusal says what is wrong and, if the folder fits the other choice, says that "Back" leads to it. This is said below the field as soon as it is left (SET-07). | Must |
| SET-33 | If the folder is refused or the settings cannot be saved, the second screen stays with the reason and what was entered. | Must |
| SET-32 | After the second screen, the folder is saved, and the third one follows from the choice (SET-38, SET-39). It has no "Back", since the library exists by then. The box "How your library is organized" appears once no dialog is open any more (GDE-01). | Must |
| SET-38 | After a new or empty folder, the third screen is "Add folder / archive" (ADD-40) in front of the overview, which is still empty. Only here, its title is "Import your models", and its button "Cancel" is called "Not now" and leads to the overview. | Must |
| SET-44 | After "Not now" in "Add folder / archive", or Esc, a hint at the top right points to "Add": "You can import your models here at any time." It does not block the page. It goes away with its button "Close", with Esc or when "Add" is opened, and does not come back. | Must |
| SET-42 | The sample model is added last: when the overview is opened and no import is running, so after the import or after "Add folder / archive" was left without importing. This also applies if 3D Butler was quit before that. | Must |
| SET-43 | If the library then has a 3DBenchy of the user, the sample model is not added, so that theirs is the only one, also if they changed it. It counts as one if it has the same file, the same source link or the same title as the sample model (ADD-51 to ADD-53), also as a member of a group. The user is not asked. | Must |
| SET-39 | After the current collection, a dialog asks, e.g., "Adopt the 42 models in this folder?" and says that each gets a small file with its details and that nothing is moved or renamed. "Adopt" does what "Rescan library" does (ADD-01), with the same report afterwards, including the unclear folders (CLN-01). "Not now" changes nothing. | Must |
| SET-40 | If there is nothing to adopt, because all models have been managed with 3D Butler before or all folders are unclear, there is no question, and the overview is shown. After "Not now", the overview offers the same again in place of "There are no models yet.", as long as no model is shown and there is something to adopt. | Must |
| SET-34 | The first start also works without JavaScript. | Must |

First screen:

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

Second screen after "A new or empty folder":

> **Choose a new or empty folder**
>
> 3D Butler will keep your models in this folder. If it does not exist yet, it is created.
>
> Library folder: [ ... ] [ Choose ... ]
>
> [ Back ] [ Continue ]

Second screen after "The folder with your current collection":

> **Choose the folder with your current collection**
>
> Choose the folder that has all your models in it or in its sub-folders. Nothing in it is changed yet.
>
> Library folder: [ ... ] [ Choose ... ]
>
> [ Back ] [ Continue ]

The third screen is "Import your models" (SET-38) or, e.g., "Adopt the 42 models in this folder?" (SET-39).

### Models that are not adopted yet

Folders are adopted only when the user says so (ADD-01). Until then, the overview does not show them, but mentions them.

| ID | Requirement | Priority |
|----|-------------|----------|
| SET-47 | If the library shows models already and there are clear folders that a rescan would adopt, the overview says so, e.g. "2 new models are not adopted yet. Adopt them ...", next to the notice about unclear folders (CLN-01). In a library that shows none, SET-40 applies. | Must |
| SET-48 | "Adopt them ..." opens the question of SET-39. If the library shows models already, it asks, e.g., "Adopt 2 new models?" and names their folders, up to 10 and then "and 5 more". "Not now" and "Adopt" keep the search and the filters of the overview (OVR-11). | Must |

### The library folder

| ID | Requirement | Priority |
|----|-------------|----------|
| SET-07 | The path can be typed, pasted or chosen with "Choose ...". Once the field is left, a message below it says at once if the path cannot be used. "~" stands for the home folder. Any other path must be complete. | Must |
| SET-15 | A folder that does not exist is created when saving, with all folders above it. Before that, a message below the field names all folders that will be created. | Must |
| SET-17 | The path is refused with the reason if it is not a folder, cannot be read or cannot be created. The setting then stays as it was, and no folder is left behind. | Must |
| SET-06 | If another library folder is chosen, its models are shown. Nothing in the old one is changed, moved or copied. | Must |
| SET-19 | If the library folder is missing (LIB-11), the page that says so also offers "Create it", with the names of the folders that will be created. It is not offered for `--library`. | Must |

### The folder browser

| ID | Requirement | Priority |
|----|-------------|----------|
| SET-09 | "Choose ..." opens the folder browser, here and in "Add folder / archive". It takes the chosen folder, there also a ZIP archive (ADD-62), over into the field; "Cancel" leaves the field as it was. | Must |
| SET-11 | It starts with the folder in the field, if there is one, otherwise with the home folder. The home folder and "/", on Windows every drive, can be reached with one click. A button with an icon and the name "Up" leads to the folder above. | Should |
| SET-14 | It lists only folders, ignoring case in their order. Hidden ones are listed only with "Show hidden folders". If a folder cannot be read, it says so. | Must |
| SET-18 | "New folder" creates a folder in the one that is shown, and then shows it (AC-DLG-06). | Should |

### Starting with the command

| ID | Requirement | Priority |
|----|-------------|----------|
| RUN-01 | `3dbutler` starts 3D Butler and shows its window. With `--browser` it opens in the default browser instead, with `--no-browser` nothing is opened. It prints its address and how it is stopped. No internet access is needed. | Must |
| RUN-02 | 3D Butler can only be reached from this computer. Its port is 8765, unless `--port` or the settings file names another one. | Must |
| RUN-11 | 3D Butler refuses every request that the browser marks as coming from another website, before it looks at anything the request names. Another program with web pages on the same computer counts as another website. | Must |
| RUN-12 | If the user followed a link on another website, a page says that 3D Butler cannot be opened from other websites, with a link to the overview. It has nothing else to click and does not repeat the address, which the other website chose. | Must |
| RUN-13 | The pages of 3D Butler forbid being shown inside a page of another website. | Must |
| RUN-14 | Everything else works as before: the window, "Open in browser", bookmarks, addresses typed into the browser, links in other programs, and a second start (RUN-05). | Must |
| RUN-05 | There is only one 3D Butler per port. If it is already running, a second start brings its window to the front or, if there is none or with `--browser`, opens it in the browser. | Must |
| RUN-10 | If the port cannot be used, e.g. because another program has it or it is no valid number, 3D Butler does not start, and a message names the port, the reason and `--port`. Neither window nor browser is opened. | Must |
| RUN-07 | `--library <path>` uses another library folder for this run only; the settings page says so. If the folder does not exist, 3D Butler does not start, and nothing is created. If 3D Butler is already running on this port, the start is refused, since the running one shows another library. | Should |
| RUN-08 | `--version` and `--help` print the version and all options. | Should |

### The window

| ID | Requirement | Priority |
|----|-------------|----------|
| WIN-01 | 3D Butler has one window with the title "3D Butler" and its icon. It shows the same pages as the browser, and everything on them works in it, too. What is remembered in the browser, e.g. collapsed sections, is remembered in the window as well. | Must |
| WIN-02 | Starting 3D Butler again, in whatever way, or a click on its Dock icon brings the window to the front, also if it was closed or minimized. There is never a second window. | Must |
| WIN-03 | Links to other websites open in the default browser, links within 3D Butler in the window. | Must |
| WIN-04 | On Windows and Linux, closing the window stops 3D Butler. On macOS, it keeps running with its Dock icon until "Quit". | Must |
| WIN-06 | "Open in browser" opens the present page in the default browser; the window stays. It is an icon in the top bar, shown only in the window, and on macOS also in the menu of the application. | Must |
| WIN-09 | If the window cannot be shown, 3D Butler opens in the browser and says why in the terminal or in the log (LCH-09). | Must |

### Stopping

| ID | Requirement | Priority |
|----|-------------|----------|
| LCH-08 | 3D Butler is stopped with "Quit 3D Butler" in the top bar of every page, after a question; with "Quit" in the Dock or in the menu on macOS; and with Ctrl+C in the terminal. The window closes. | Must |
| RUN-06 | Whichever way it is stopped, what is being written is completed or undone, never left half-done. | Must |
| LCH-14 | If 3D Butler has stopped, every open page is covered within five seconds by the notice "3D Butler has stopped. Start it again to continue.". When it runs again, the notice says so and offers "Reload". Nothing is loaded by itself, so that nothing typed is lost. If it was only out of reach for a moment, the notice disappears. | Must |

### Launchers

| ID | Requirement | Priority |
|----|-------------|----------|
| LCH-06 | A launcher is created and removed in the settings or with `--create-launcher` and `--remove-launcher`. The settings say whether there is one, and where. Creating it again replaces it, also one with the earlier name (`3DButler`). In the downloaded application, the settings do not offer this, since the application is its own launcher. | Must |
| LCH-01 | On macOS, the launcher is `3D Butler.app` in the Applications folder of the home folder; on Windows "3D Butler" in the Start menu; on Linux "3D Butler" in the applications menu. It has the icon of 3D Butler and opens no terminal. | Must |
| LCH-15 | Only what 3D Butler has created is replaced or removed. Anything else with the same name stays, and a message says so. | Must |
| LCH-07 | A launcher starts the 3D Butler that has created it. If this is gone, e.g. uninstalled, the start fails with a message. | Must |
| LCH-09 | Without a terminal, all messages go to the file `3dbutler.log` next to the settings file; it is replaced at every start. If the start fails, a dialog of the system also says why and names the file. On Linux, this needs `kdialog` or `zenity`. | Must |

## Acceptance criteria

| ID | For | Given / When / Then |
|----|-----|---------------------|
| AC-SET-01 | SET-01, SET-04 | Given a chosen library folder and "Dark", when 3D Butler is started again, then both are still in effect, and `settings.json` shows them as text. |
| AC-SET-02 | SET-20 | Given the settings file cannot be written, when a new library folder that does not exist is saved, then the settings stay open with the reason and everything that was entered, and the folder does not exist. The same goes for the first start. |
| AC-SET-03 | SET-21 | Given `settings.json` breaks off in the middle, when 3D Butler is started, then the settings page says that the file is damaged. After choosing the library folder, the models are shown, and `settings-damaged.json` has the old content. |
| AC-SET-04 | SET-05 | Given a first start, then the addresses of the overview, the keywords page and the settings lead to the welcome. After a library folder was chosen, the address of the first start leads to the overview. |
| AC-SET-05 | SET-07, SET-17 | When the path of a file, `Models` or `../Models` is entered, then the message below the field says that it cannot be used and why. When it is saved, it is refused, and nothing is created. `~/Models` can be used. |
| AC-SET-06 | SET-15 | Given `new/` does not exist, when `<path>/new/3D Models` is entered, then the message names both folders. After saving, both exist. |
| AC-SET-07 | SET-17 | Given a folder in which nothing may be created, when a folder in it is saved as library folder, then the reason is shown, the setting is unchanged, and nothing was created. |
| AC-SET-08 | SET-17, LIB-11 | Given a folder that cannot be read, when it is saved as library folder, then it is refused with the reason. If the library folder can no longer be read later, 3D Butler says so and does not show an empty library. |
| AC-SET-09 | SET-06 | Given two libraries, when the second is chosen, then its models are shown, and no file in the first has changed. |
| AC-SET-10 | SET-19 | Given the library folder is missing, then the page offers "Create it" with the names of the folders, and nothing is created before it is chosen. Started with `--library`, it is not offered. |
| AC-SET-11 | SET-09, SET-11 | Given an existing path in the field, when "Choose ..." is chosen, then the folder browser shows this folder. After "Choose this folder", its path is in the field; after "Cancel", the field is unchanged. |
| AC-SET-12 | SET-14 | Given `.hidden/`, `Visible/` and `notes.txt`, then only `Visible/` is listed, with "Show hidden folders" also `.hidden/`. |
| AC-SET-13 | RUN-01, RUN-08, WIN-09 | When `3dbutler` is run, then the window shows the overview, and the terminal the address and how to stop. With `--browser`, the browser opens and no window; with `--no-browser`, neither. If the window cannot be shown, the browser opens, and the reason is printed. `--help` names every option of this spec. |
| AC-SET-14 | RUN-05, WIN-02 | Given 3D Butler is running with its window minimized, when it is started again, then the window is in front, and there is no second one. Given it was started with `--no-browser`, then the browser opens. |
| AC-SET-15 | RUN-10, LCH-09 | Given another program has port 8765, also if it does not answer, when 3D Butler is started, then nothing opens, and the message names the port. From the launcher, it is in a dialog of the system and in the log. |
| AC-SET-16 | RUN-10, RUN-02 | When `--port 99999` is given, or stands in the settings file, then 3D Butler does not start, and the message says that a port is a number from 1 to 65535. |
| AC-SET-17 | RUN-07 | When 3D Butler is started with `--library <copy>`, then the models of the copy are shown, the settings say so, and the settings file is unchanged. With a missing folder, the start ends with code 1, and nothing is created. |
| AC-SET-18 | RUN-07, RUN-05 | Given 3D Butler is running, when it is started with `--library <copy>`, then the start ends with code 1 and the message that 3D Butler is already running, and names `--port`. |
| AC-SET-19 | RUN-02 | Given a website in the browser, when it tries to change something in 3D Butler, then this is refused, also if the browser does not mark the request (RUN-11). The same goes for a website whose own name leads to this computer, and for another computer in the network. |
| AC-SET-20 | WIN-01 | Given a model with an STL file in the window, then the 3D view shows it, files can be added with the file dialog of the system, and a collapsed section is still collapsed after the next start. |
| AC-SET-21 | WIN-03, WIN-06 | When a source link is clicked in the window, then it opens in the default browser. When "Open in browser" is chosen on the page of "Hook", then this page is in the browser, too. In the browser, there is no such icon. |
| AC-SET-22 | WIN-04 | When the window is closed on Windows or Linux, then 3D Butler has stopped. On macOS, the Dock icon stays, and a click on it shows the window again. |
| AC-SET-23 | LCH-08, LCH-14 | Given two open pages, when "Quit 3D Butler" is chosen on one and confirmed, then both show the notice within five seconds. When 3D Butler is started again, both offer "Reload", and text typed there is still there. |
| AC-SET-24 | RUN-06 | Given a file is being copied into the library, when 3D Butler is quit, then the model is there completely or not at all (ADD-45). |
| AC-SET-25 | LCH-06, LCH-01 | Given there is no launcher, when "Create launcher" is chosen, then it is at its place, and the settings name the place. "Remove launcher" deletes it. The options do the same, print it, and start nothing. |
| AC-SET-26 | LCH-06, LCH-15 | Given a launcher `3DButler.app` or `3DButler.lnk` of an earlier version, then "Create launcher" replaces it. Given a `3D Butler.app` from elsewhere, then it is left alone, and the message says so. |
| AC-SET-27 | LCH-07 | Given the 3D Butler that has created the launcher was uninstalled, when the launcher is used, then the system or the launcher says that it cannot be started. |
| AC-SET-28 | LCH-09, RUN-05 | Given 3D Butler is running, when the launcher is used, then the window comes to the front, and the log is unchanged. |
| AC-SET-29 | SET-29, SET-30 | Given a first start, then the overview is visible with the dialog "Welcome to 3D Butler!" in front of it. Behind it are 3DBenchy with its picture and the category "3D Printing / Benchmarks". The search and the icons of the top bar can be reached neither with the mouse nor with the keyboard. |
| AC-SET-30 | SET-30 | Given a first start, when 3D Butler is quit without choosing a folder, then there is neither a settings file nor a new folder. |
| AC-SET-31 | SET-31 | Given either of the first two screens, when Esc is pressed twice, then it is still open. When "Quit 3D Butler" is chosen on the first one and confirmed, then 3D Butler has stopped. |
| AC-SET-32 | SET-32, SET-38, SET-42 | Given "A new or empty folder" was chosen, when a new folder is entered and "Continue" is chosen, then "Import your models" opens, without "Back", and the library is still empty. After "Not now", the overview shows the sample model and the box "How your library is organized". |
| AC-SET-33 | SET-33 | Given the path of a file on the second screen, when "Continue" is chosen, then the screen says why it cannot be used, and the path is still there. |
| AC-SET-34 | SET-45 | Given the second screen, when "Choose ..." is chosen, then the folder browser opens in front of it. Esc there closes only the folder browser. |
| AC-SET-35 | SET-35, SET-45 | Given the first screen, then it has no field for a folder. When one of the two is chosen, then the second screen has the title and the text that fit it. "Back" leads to the first screen, and nothing is saved or created. |
| AC-SET-36 | SET-36, SET-41 | Given a folder with `Hook/hook.stl` and the choice "A new or empty folder", then it is refused, and the message names the other choice. After "Back" and the other choice, it is accepted. A folder with only `.DS_Store` counts as empty. |
| AC-SET-37 | SET-37, SET-41 | Given the choice "The folder with your current collection", then an empty folder, one that does not exist and one with only `notes.txt` are refused, each with its reason. A folder with only `a/b/c/part.FCStd` is accepted. |
| AC-SET-38 | SET-39 | Given a collection with 3 clear folders and 1 unclear one, when it is saved, then no file is written, and the dialog asks about 3 models. After "Adopt", they are shown, every other file is unchanged, and the overview says that 3D Butler is not sure about 1 folder. |
| AC-SET-39 | SET-40 | Given the same collection, when "Not now" is chosen, then nothing is written, and the overview offers to adopt the 3 models. Given a collection in which every model has a record, then it is shown at once, without a question. |
| AC-SET-40 | SET-42 | Given a new folder, when a folder with "Hook" is imported in "Add folder / archive", then the library has "Hook" during the import and no sample model; afterwards it has both. Given 3D Butler is quit while "Add folder / archive" is open, when it is started again and the overview is opened, then the sample model is there. |
| AC-SET-41 | SET-43 | Given the imported folder holds a model "3dbenchy" with a changed file, or one with another title and the file of the sample model, then the sample model is not added, and the imported model is as it was imported. It is not added later either. |
| AC-SET-42 | SET-38, SET-44 | Given the third screen after a new folder, then it has "Not now" in place of "Cancel". When it is chosen, then a hint points to "Add". After closing it and loading the page again, there is none. When "Add folder / archive" is opened from the menu, then it has its usual title and "Cancel", and no hint follows. |
| AC-SET-43 | RUN-11 | Given a request marked as coming from another website, when it names a folder to check, to list or to add, then it is refused, and the folder is not looked for. The same goes for every other address of 3D Butler, and for a request from another port of the same computer. |
| AC-SET-44 | RUN-12 | Given a website with a link to 3D Butler, when the user clicks it, then the page with the explanation is shown. Its link leads to the overview, which works as usual. |
| AC-SET-45 | RUN-13 | Given a website that embeds the overview, then the overview is not shown there. Every page of 3D Butler carries the ban, so that this does not depend on RUN-11. |
| AC-SET-46 | RUN-14 | Given a request without such a mark, or marked as entered by the user or as coming from 3D Butler itself, then it is answered as before. |
| AC-SET-47 | SET-47 | Given a collection with the clear folders `Lamp/` and `Figures/Elf/` and the unclear folder `Box/`, when "Not now" is chosen and `Box/` is answered with "One model", then the overview shows "Box" and says that 2 new models are not adopted yet. |
| AC-SET-48 | SET-48 | Given this overview, when "Adopt them ..." is chosen, then the question names `Lamp` and `Figures/Elf`. After "Not now", nothing has changed, and the hint is still there. After "Adopt", both are models, and the hint is gone. |
| AC-SET-49 | SET-47 | Given every clear folder has a record, then there is no hint. |

## Decisions

- **The first start asks how to begin** (user, 2026-12-28). So a folder chosen by mistake is noticed at once, and the next step fits
  what the user wants to do. It has one question per screen, so that the text for the folder can fit the choice.
- **Behind the first start is only a picture,** no temporary library (user, 2026-12-28). Nobody can add models to a folder that
  disappears later, and nothing has to be cleaned up. Since nothing works without a library, it cannot be closed.
- **Nothing in a collection is written before "Adopt".** So the last sentence of the welcome is true.
- **The sample model comes last, and a 3DBenchy of the user takes priority** (user, 2026-12-28), since they may have changed theirs.
- **The hint about models that are not adopted yet stays for good if a folder is never adopted** (user, 2026-12-30). Such a folder can be
  ignored (CLN-06), but 3D Butler offers this only for unclear folders. If it is needed, "Ignore" could be added to the question.
- **The folder browser is part of 3D Butler,** since a page in a browser never learns the path of a folder that is chosen
  with the dialog of the system (ADR-0002). For files, the dialog of the system is used.
- **A missing library folder is never created by itself,** since it is mostly on a drive that is not connected.
- **The port has no field in the settings,** since hardly anybody needs to change it. In the window and in the browser, what
  is remembered there belongs to the port; with another port, it starts anew.
- **Requests from other websites are refused at all addresses,** not only at those that name a folder. 3D Butler would look for that
  folder, and if it is on a server of an attacker, Windows may sign in there and so give away the user's name and a form of the
  password (to verify). One rule without exceptions is simpler, and no new address can be forgotten.
- **Links on other websites do not open 3D Butler either** (user, 2026-12-29). They are rare, and letting them through would need an
  exception for each page that takes a folder from its address.
- **3D Butler cannot be embedded,** since a website could do so invisibly and lead the user to click, e.g., "Delete".
- **The pages have no password or key:** it would not protect better against websites, and bookmarks would stop working.
- **On macOS, closing the window does not quit,** as with most programs there. On Windows and Linux, a program without a
  window could not be seen any more.
- **There is no icon in the menu bar or tray, and no start at login.**
- **Quitting in the Dock and closing the window do not ask,** also during an import (area "Adding and importing").
- **On Linux, the window uses Qt,** which is installed with 3D Butler; macOS and Windows bring what is needed (ADR-0004).

## Technical notes

- `THREEDBUTLER_CONFIG_DIR` and `THREEDBUTLER_CACHE_DIR` name other folders for the settings and for data that can be made
  again. They are for tests and trial runs.
- 3D Butler reads the folders at the start, with a rescan, and after an answer or a fix. A folder that is put into the library while it
  is running is only mentioned after one of these. If a category is moved or renamed, the folders that are not adopted yet move along.
- 3D Butler answers only requests for `127.0.0.1` and `localhost`, and accepts changes only from its own pages (header `Origin`).
- The mark of RUN-11 is the header `Sec-Fetch-Site`. Refused are the values `cross-site` and `same-site` (another port of the same
  computer); `same-origin`, `none` and a missing header are accepted. Browsers that do not send it are protected by the other checks.
- The ban on embedding is `Content-Security-Policy: frame-ancestors 'none'` and, for older browsers, `X-Frame-Options: DENY`.
- All these checks are in one place, `_local_only` in `web/app.py`.
- A launcher starts Python with `-m threedbutler --launched`; by this, 3D Butler recognizes its own launchers, on macOS by
  the identifier `io.github.urskr.3dbutler`. On Windows it is written with PowerShell and starts `pythonw.exe`, on Linux it
  is `3dbutler.desktop` with icons in the theme `hicolor`.
- Windows can refuse to bring a window to the front and only let its button in the taskbar flash.
- The launcher on Windows has only been tested automatically; a check by hand waits for feedback from users.

## Out of scope

- The downloadable applications and their installation: area "Distribution and test systems".
- Proposing a folder for the library; choosing the appearance on the first start.
- Several windows; remembering the size and place of the window.
- Protection against other programs and other users on the same computer: 3D Butler has no accounts.
- A program for opening files, e.g. a slicer: files open in the program that the system has for them (FIL-10).
- Refining the icon (SPEC-037).

## Open questions

None. Q-470 to Q-477 were answered by the user (2026-12-26), Q-514, Q-515, Q-518 and Q-519 on 2026-12-28,
Q-521 on 2026-12-29, Q-529 on 2026-12-30; see `specs/open-questions.md`.
