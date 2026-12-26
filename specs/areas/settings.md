# Settings, start, window

- Status: Draft (2026-12-26); for review by the user
- Replaces: SPEC-011, SPEC-015, SPEC-016, SPEC-039 (see `id-map.md`)
- Based on: `docs/adr/ADR-0002-path-picker.md` (folder browser), `docs/adr/ADR-0004-own-window.md` (window)
- Related: library, records and deleting (LIB-01, LIB-11, LIB-12); sorting out folders (CLN-29); adding and importing
  (ADD-28, ADD-45); editing in place (INE-15); dialogs, appearance, guidance (DLG-01 to DLG-17, APR-01, GDE-01, GDE-07,
  NEW-02)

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

### The library folder

| ID | Requirement | Priority |
|----|-------------|----------|
| SET-05 | On first start, a welcome page asks for the library folder. As long as none is chosen, every other page and the settings lead there; afterwards the welcome page leads to the overview. | Must |
| SET-07 | The path can be typed, pasted or chosen with "Choose ...". Once the field is left, a message below it says at once if the path cannot be used. "~" stands for the home folder. Any other path must be complete. | Must |
| SET-15 | A folder that does not exist is created when saving, with all folders above it. Before that, a message below the field names all folders that will be created. | Must |
| SET-17 | The path is refused with the reason if it is not a folder, cannot be read or cannot be created. The setting then stays as it was, and no folder is left behind. | Must |
| SET-06 | If another library folder is chosen, its models are shown. Nothing in the old one is changed, moved or copied. | Must |
| SET-19 | If the library folder is missing (LIB-11), the page that says so also offers "Create it", with the names of the folders that will be created. It is not offered for `--library`. | Must |

### The folder browser

| ID | Requirement | Priority |
|----|-------------|----------|
| SET-09 | "Choose ..." opens the folder browser, here and in "Add folder". It takes the chosen folder over into the field; "Cancel" leaves the field as it was. | Must |
| SET-11 | It starts with the folder in the field, if there is one, otherwise with the home folder. The home folder and "/", on Windows every drive, can be reached with one click. | Should |
| SET-14 | It lists only folders, ignoring case in their order. Hidden ones are listed only with "Show hidden folders". If a folder cannot be read, it says so. | Must |
| SET-18 | "New folder" creates a folder in the one that is shown, and then shows it (AC-DLG-06). | Should |

### Starting with the command

| ID | Requirement | Priority |
|----|-------------|----------|
| RUN-01 | `3dbutler` starts 3D Butler and shows its window. With `--browser` it opens in the default browser instead, with `--no-browser` nothing is opened. It prints its address and how it is stopped. No internet access is needed. | Must |
| RUN-02 | 3D Butler can only be reached from this computer. Its port is 8765, unless `--port` or the settings file names another one. | Must |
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
| AC-SET-04 | SET-05 | Given a first start, then the overview, the keywords page and the settings lead to the welcome page. When a library folder is chosen there, the overview is shown; the welcome page now leads to it, too. |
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
| AC-SET-19 | RUN-02 | Given a website in the browser, when it tries to read or change something in 3D Butler, then this is refused. The same goes for another computer in the network. |
| AC-SET-20 | WIN-01 | Given a model with an STL file in the window, then the 3D view shows it, files can be added with the file dialog of the system, and a collapsed section is still collapsed after the next start. |
| AC-SET-21 | WIN-03, WIN-06 | When a source link is clicked in the window, then it opens in the default browser. When "Open in browser" is chosen on the page of "Hook", then this page is in the browser, too. In the browser, there is no such icon. |
| AC-SET-22 | WIN-04 | When the window is closed on Windows or Linux, then 3D Butler has stopped. On macOS, the Dock icon stays, and a click on it shows the window again. |
| AC-SET-23 | LCH-08, LCH-14 | Given two open pages, when "Quit 3D Butler" is chosen on one and confirmed, then both show the notice within five seconds. When 3D Butler is started again, both offer "Reload", and text typed there is still there. |
| AC-SET-24 | RUN-06 | Given a file is being copied into the library, when 3D Butler is quit, then the model is there completely or not at all (ADD-45). |
| AC-SET-25 | LCH-06, LCH-01 | Given there is no launcher, when "Create launcher" is chosen, then it is at its place, and the settings name the place. "Remove launcher" deletes it. The options do the same, print it, and start nothing. |
| AC-SET-26 | LCH-06, LCH-15 | Given a launcher `3DButler.app` or `3DButler.lnk` of an earlier version, then "Create launcher" replaces it. Given a `3D Butler.app` from elsewhere, then it is left alone, and the message says so. |
| AC-SET-27 | LCH-07 | Given the 3D Butler that has created the launcher was uninstalled, when the launcher is used, then the system or the launcher says that it cannot be started. |
| AC-SET-28 | LCH-09, RUN-05 | Given 3D Butler is running, when the launcher is used, then the window comes to the front, and the log is unchanged. |

## Decisions

- **The folder browser is part of 3D Butler,** since a page in a browser never learns the path of a folder that is chosen
  with the dialog of the system (ADR-0002). For files, the dialog of the system is used.
- **A missing library folder is never created by itself,** since it is mostly on a drive that is not connected.
- **The port has no field in the settings,** since hardly anybody needs to change it. In the window and in the browser, what
  is remembered there belongs to the port; with another port, it starts anew.
- **On macOS, closing the window does not quit,** as with most programs there. On Windows and Linux, a program without a
  window could not be seen any more.
- **There is no icon in the menu bar or tray, and no start at login.**
- **Quitting in the Dock and closing the window do not ask,** also during an import (area "Adding and importing").
- **On Linux, the window uses Qt,** which is installed with 3D Butler; macOS and Windows bring what is needed (ADR-0004).

## Technical notes

- `THREEDBUTLER_CONFIG_DIR` and `THREEDBUTLER_CACHE_DIR` name other folders for the settings and for data that can be made
  again. They are for tests and trial runs.
- 3D Butler answers only requests for `127.0.0.1` and `localhost`, and accepts changes only from its own pages.
- A launcher starts Python with `-m threedbutler --launched`; by this, 3D Butler recognizes its own launchers, on macOS by
  the identifier `io.github.urskr.3dbutler`. On Windows it is written with PowerShell and starts `pythonw.exe`, on Linux it
  is `3dbutler.desktop` with icons in the theme `hicolor`.
- Windows can refuse to bring a window to the front and only let its button in the taskbar flash.
- The launcher on Windows has only been tested automatically; a check by hand waits for feedback from users.

## Out of scope

- The downloadable applications and their installation: area "Distribution and test systems".
- Several windows; remembering the size and place of the window.
- A program for opening files, e.g. a slicer: files open in the program that the system has for them (FIL-10).
- Refining the icon (SPEC-037).

## Open questions

The requirements above are already worded as proposed here.

| ID | Found | Proposal |
|----|-------|----------|
| Q-470 | A path that is not complete, e.g. `Models`, is accepted as library folder. It then depends on where 3D Butler was started which folder this is; with the next start, the library can be missing or another one. | It is refused: "Please enter the complete path." (SET-07). |
| Q-471 | If the settings file is damaged, the message is technical ("Unterminated string starting at: line 8 ..."). Saving the settings replaces the file, and what else was in it is lost, e.g. the port. | A plain message, and the damaged file is kept as `settings-damaged.json` (SET-21). |
| Q-472 | If the settings file cannot be written, the settings and the welcome page answer with "Internal Server Error". A new library folder has been created by then. | The page stays with the reason, and the new folder is removed again (SET-20). |
| Q-473 | A library folder that exists but cannot be read, e.g. without permission, is accepted and shown as an empty library. | It is refused when chosen, and later treated like one that cannot be reached (SET-17, LIB-11). LIB-11 then says "cannot be reached or read". |
| Q-474 | If a port cannot be used, 3D Butler sometimes says that it is running and then ends with a technical error, e.g. for `--port 99999`, or if a program has the port but does not answer. The window opens all the same and stays empty. | 3D Butler makes sure of the port first. If it cannot be used, there is a plain message and nothing opens (RUN-10). |
| Q-475 | `3dbutler --library <copy>` while 3D Butler is running only brings the running window to the front. The user sees the usual library and may take it for the copy. | The start is refused with a message that names `--port` (RUN-07). |
| Q-476 | The welcome page can still be opened after the first start, e.g. from a bookmark, and says "Welcome to 3D Butler". Before the first start, the settings can be opened, where "Cancel" leads back to the welcome page. | Each leads to where the user belongs (SET-05). |
| Q-477 | The settings, the welcome page and the page for a missing library say "directory", everything else says "folder", e.g. the folder browser that is opened there. | "folder" everywhere in the user interface, e.g. "Library folder", also in "More information" on the details pages. |
