# SPEC-016: Launchers (Dock, Start menu, applications menu)

- Status: Implemented (step 8; the check by hand of 8b on Windows is open). Approved (user, 2026-12-18; LCH-08, LCH-10, LCH-14 revised and approved 2026-12-18, Q-172 to
  Q-174; tray icon withdrawn, Q-179); sub-step 8a done, reviewed and approved by the user (2026-12-18,
  including the withdrawal of the menu bar icon); 8b built, Windows tests green on GitHub Actions
  (run 50310720774, commit 69476ed; real shortcut read back, pythonw.exe present); awaiting the check
  by hand, now expected from users' feedback (Q-160, 2026-12-19); 8c done (GitHub Actions green; checked by the user on KDE, 2026-12-18).
  Scheduled as build step 8 by the user 2026-12-17: all three systems, sub-steps per system; refined
  2026-12-17/18, Q-154 to Q-167. Earlier: Deferred (decision 2026-12-13)
- Owner: (user)
- Related: SPEC-015 (starting from the terminal, RUN-01 to RUN-09), SPEC-011 (settings page), SPEC-028
  (tests on Windows and Linux), ADR-0001 (stack; new dependencies, Q-163), NFR-04 (platform layer)

## Purpose

Start 3D Butler without a terminal, like a normal application, on macOS, Windows and Linux; see
that it is running and stop it again.

## User story

As a maker, I want to start 3D Butler from the Dock, the Start menu or the applications menu and
stop it from the Dock or the web interface, so that I do not need a terminal for daily use.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| LCH-01 | macOS: the launcher is an application bundle `3D Butler.app` in the user's Applications folder (`~/Applications`), with the application icon; it can be placed in the Dock by the user. Its fixed parts (Info.plist, icon, start script) are prepared in the package; creating the launcher copies them and writes the path of LCH-07 (Q-166). (Sub-step 8a) | Must |
| LCH-02 | Windows: the launcher is a Start menu entry "3D Butler" in the user's Start menu, with the application icon. It starts 3D Butler without a console window. (Sub-step 8b) | Must |
| LCH-03 | Linux: the launcher is a desktop entry (`3dbutler.desktop`) in the user's applications directory (`$XDG_DATA_HOME/applications`, default `~/.local/share/applications`), with the application icon installed in the user's `hicolor` icon theme. (Sub-step 8c) | Must |
| LCH-04 | macOS: while 3D Butler started from the launcher runs, the Dock shows it; "Quit" in the Dock menu stops it as "Quit 3D Butler" in the web interface does (LCH-08), and a click on its Dock icon opens the start page (LCH-10); with the own window, the click shows the window (SPEC-039 WIN-02, WIN-04; changed 2026-12-20). There is no menu bar or tray icon on any system (withdrawn 2026-12-18, Q-179); on Windows and Linux 3D Butler runs without a visible sign of its own and is stopped from the web interface. An own window that shows in the taskbar is SPEC-039. | Must |
| LCH-05 | ~~Optional start at login.~~ | Withdrawn (user, 2026-12-26); earlier deferred (Q-158) |
| LCH-06 | A launcher is created and removed (a) on the settings page, in a section "Launcher" that says whether a launcher exists and where, with the buttons "Create launcher" / "Remove launcher", and (b) with the command options `--create-launcher` and `--remove-launcher`, which print what was done and exit. Creating again replaces an existing launcher (e.g. after 3D Butler was reinstalled). Removing deletes only what 3D Butler created. (Q-155) A launcher created under the earlier name (`3DButler.app` on macOS, `3DButler.lnk` on Windows; Q-184) counts as an existing launcher; creating or removing a launcher also removes it, if 3D Butler created it. | Must |
| LCH-07 | A launcher starts 3D Butler with the Python environment in which 3D Butler runs when the launcher is created (on Windows its `pythonw.exe`, so that no console window opens). Installing 3D Butler once as a command (`uv tool install <project folder>`, to verify in 8a) is the documented way (README); a launcher created from a development checkout points to that checkout. If the environment no longer exists, starting the launcher fails with the message of LCH-09. (Q-154) | Must |
| LCH-08 | 3D Butler can be stopped from the web interface: an icon with "Quit 3D Butler" as accessible name and tooltip in the top bar of every page, next to the settings icon (Q-165). After a confirmation, 3D Butler stops as with Ctrl+C (RUN-06) and the page stays, covered by the same notice and with the same behaviour as any page that finds 3D Butler stopped (LCH-14). (Without JavaScript, a plain page with the notice text is shown instead.) The tray menu's "Quit 3D Butler" (LCH-04) does the same without confirmation. (Q-156, Q-174) | Must |
| LCH-09 | Without a terminal, the messages that RUN-04 and RUN-05 print go to a log file `3dbutler.log` in the configuration directory, replaced at each start. A start that fails (e.g. the port is used by another program, RUN-05) is also shown in a system dialog where the system offers one: macOS and Windows; Linux if a dialog program is available (to verify in 8c). (Q-157) | Must |
| LCH-10 | Starting a launcher while 3D Butler runs, or clicking its Dock icon (macOS), brings its window to the front (SPEC-039 WIN-02; changed 2026-12-20); without a window (WIN-09) it opens a browser tab on the running instance (RUN-05); no second server starts. A page cannot bring an existing tab to the front; an own window that would do so is SPEC-039. (Q-161, Q-172) | Must |
| LCH-11 | The launchers use the application icon of 3D Butler in the formats listed below (section "Application icon"): the icon supplied by the user on 2026-12-18, built into ICO, ICNS and `hicolor` PNG files in `src/threedbutler/icons/` (see its README). Refinements are deferred in SPEC-037. (Q-159) | Must |
| LCH-13 | The README contains brief install instructions for each system: installing uv (which provides the right Python), installing 3D Butler once as a command (LCH-07), starting it, and creating the launcher. Commands are taken from the official uv documentation and checked when written. (User 2026-12-18) | Must |
| LCH-14 | Every page checks every 5 seconds, and whenever its window gets focus, whether 3D Butler still runs. If not, a notice covers the page: "3D Butler has stopped. Start it again to continue." Once 3D Butler runs again, the notice says "3D Butler is running again." and offers a button "Reload"; nothing reloads by itself, so unsaved input stays. (Q-173, Q-174) | Must |
| LCH-12 | Creating and removing launchers, the macOS event loop for the Dock (LCH-04) and the system dialog are encapsulated in the platform layer (NFR-04); tests write only into temporary directories (CLAUDE.md). | Must |

## Acceptance criteria

- **AC-1** (LCH-06, LCH-01 to LCH-03): Given no launcher, when the user selects "Create launcher" on the settings page, then the launcher of the current system exists at the place named in LCH-01 to LCH-03 and the settings page says so; "Remove launcher" deletes it again.
- **AC-2** (LCH-06): Given `3dbutler --create-launcher`, then the launcher is created, its location is printed and no server starts; `3dbutler --remove-launcher` removes it.
- **AC-3** (LCH-07): The created launcher names the Python environment that created it (on Windows `pythonw.exe`) and starts 3D Butler as a module (`-m threedbutler`).
- **AC-4** (LCH-01): Given macOS, then `~/Applications/3D Butler.app` contains `Contents/Info.plist` (name, identifier, icon file), `Contents/MacOS/` with the start file, and `Contents/Resources/` with the ICNS icon.
- **AC-5** (LCH-02): Given Windows, then the Start menu folder contains `3D Butler.lnk` with the target `pythonw.exe`, the arguments `-m threedbutler` and the ICO icon. (To be checked by hand, Q-160; awaiting feedback from users.)
- **AC-6** (LCH-03): Given Linux, then `3dbutler.desktop` is a valid desktop entry (Type, Name, Exec, Icon) and the icon is installed in the `hicolor` theme. (Checked by hand by the user on a Linux desktop, Q-160.)
- **AC-7** (LCH-04, LCH-08): Given 3D Butler started from the launcher on macOS, when "Quit" is chosen in its Dock menu, then the server stops, writes in progress complete (RUN-06) and the process ends.
- **AC-8** (LCH-08): Given the top bar, when the user selects the quit icon and confirms, then 3D Butler stops and the page shows the notice of LCH-14, "3D Butler has stopped. Start it again to continue."; once 3D Butler is started again, it offers "Reload" (AC-11).
- **AC-9** (LCH-09): Given the port is used by another program, when 3D Butler is started from a launcher, then the log file and a system dialog name the port.
- **AC-10** (LCH-10): Given 3D Butler is running, when the launcher is started again or its Dock icon is clicked, then the browser opens on the running instance and no second server starts.
- **AC-11** (LCH-14): Given two open pages, when 3D Butler is stopped from one of them, then the other shows "3D Butler has stopped. Start it again to continue." within 5 seconds; when 3D Butler is started again, it shows "3D Butler is running again." with "Reload", and "Reload" loads the page.
- **AC-12** (LCH-06, Q-184): Given a launcher created under the earlier name `3DButler.app` or `3DButler.lnk`, then the settings page shows it as existing; "Create launcher" replaces it by `3D Butler.app` or `3D Butler.lnk`, "Remove launcher" deletes it; a file of that name not created by 3D Butler is left alone.

## Application icon (Q-159)

What a final icon has to provide. The icon supplied by the user on 2026-12-18 meets the size
requirements for all three systems; a monochrome variant for menu bar and tray is not included (Q-167).
Sources are listed below; values marked "to verify" are not confirmed by an official source.

**Artwork**
- One square master, as SVG and as PNG 1024 x 1024 px with transparent background.
- Readable at 16 x 16 px: simple shape, no fine text.
- A second, monochrome variant for the menu bar and the tray (LCH-04): a silhouette on a
  transparent background. On macOS, menu bar images are usually "template images" (black with
  alpha, the system colours them); size and form to verify.

**macOS (application bundle, LCH-01)**
- One `.icns` file containing ten images: 16, 32, 128, 256 and 512 pt, each at @1x and @2x,
  i.e. 16, 32, 64, 128, 256, 512 and 1024 px. File names in the `.iconset` folder:
  `icon_16x16.png`, `icon_16x16@2x.png`, ..., `icon_512x512.png`, `icon_512x512@2x.png`.
  Built with `iconutil -c icns <name>.iconset` (part of macOS).
- Shape and margins (rounded square, grid) follow Apple's Human Interface Guidelines "App icons"
  (page not readable automatically; to verify).

**Windows (Start menu, LCH-02; tray, LCH-04)**
- One `.ico` file with at least 16, 24, 32, 48 and 256 px; the 256 px image PNG-compressed.
- Windows also requests 20, 30, 36, 40, 60, 64, 72 and 96 px at higher display scales; it
  takes the next larger image and scales it down if one is missing. Including them is optional.
- Tray at 100 % to 400 % display scale: 16, 20, 24, 32, 40, 48, 64 px.

**Linux (desktop entry, LCH-03; tray, LCH-04)**
- PNG, at least 48 x 48 px, installed as `hicolor/48x48/apps/3dbutler.png`; an SVG in
  `hicolor/scalable/apps/3dbutler.svg` covers all sizes. Further PNG sizes (16, 32, 64, 128,
  256) are common practice, not required.
- Tray icon size depends on the desktop (often 22 or 24 px; to verify).

Sources (2026-12-17): Apple, "Optimizing for High Resolution" and Asset Catalog Format Reference
(iconset names, `iconutil`); Microsoft Learn, "Construct your Windows app's icon" (minimum ICO sizes,
sizes per display scale) and "Icons (Design basics)"; freedesktop.org Icon Theme Specification
(formats PNG, SVG, XPM; "Minimally you should install a 48x48 icon in the hicolor theme").

## Technical notes (to verify in the sub-steps)

- Withdrawn with the tray icon (Q-179): the library pystray and Pillow. The Dock integration on macOS
  (LCH-04) runs the macOS event loop with PyObjC (MIT) on the main thread, the server in a second thread.
- Windows: whether `uv tool install` creates commands that start without a console window could not
  be confirmed; therefore LCH-07 starts `pythonw.exe` directly.
- macOS: whether the Dock shows the bundle's icon or a Python icon while 3D Butler runs, and whether a
  bundle created locally starts without a Gatekeeper warning, is checked first in 8a.

Spike results (2026-12-18, macOS, uv 0.14.0):
- A bundle created locally, whose start script runs `exec <python> ...`, starts with `open` without a
  Gatekeeper prompt: a locally written file carries no quarantine attribute. macOS registers the
  running Python process as the bundle (name, identifier, type "Foreground"), so the Dock shows the
  bundle while 3D Butler runs. The icon shown is to be confirmed by the user.
- `uv tool install <project folder>` installs the command `3dbutler` with its own environment;
  `uv tool install --reinstall <folder>` replaces it, `uv tool uninstall threedbutler` removes it.
  uv downloads a suitable Python automatically if none is found (uv documentation, "Python
  versions"). Install commands for uv: uv documentation, "Installation" (checked 2026-12-18).
- A request to end the application (`NSApplication.terminate:`, e.g. "Quit" in the Dock menu or
  logging out) would end the process at once and skip the orderly stop of RUN-06. 3D Butler therefore
  sets an application delegate that defers the termination until the server has stopped.

Decisions for 8a (implementation details, recorded for the review):
- The launcher starts `<python> -m threedbutler --launched`. The hidden option `--launched` switches
  on the log file and the system dialog of LCH-09; a start from the terminal is unchanged.
- The log file is replaced only when a server starts or a start fails; starting while 3D Butler
  already runs (LCH-10) leaves the running instance's log alone.
- macOS: clicking the Dock icon of the running 3D Butler opens the start page in the browser (as
  LCH-10). The event loop for the Dock runs only for a start from the launcher (`--launched`); a start
  from the terminal is stopped with Ctrl+C as before.
- If the Python environment no longer exists, the start script itself shows the system dialog
  (Python cannot write the log then).
- Bundle identifier `io.github.urskr.3dbutler` (after the repository's location).
- Creating replaces and removing deletes a `3D Butler.app` only if its Info.plist carries this
  identifier; any other `3D Butler.app` is left alone with a message.
- (Withdrawn 2026-12-18, Q-179: the tray icon for macOS in 8a and for Windows and Linux in 8b, 8c.)

Decisions for 8b (Windows; implementation details, recorded for the review):
- The Start menu entry is the shortcut `3D Butler.lnk` in the user's Start menu programs folder,
  `%APPDATA%\Microsoft\Windows\Start Menu\Programs` (Microsoft Learn, KNOWNFOLDERID,
  FOLDERID_Programs). Target `pythonw.exe` of the creating environment, arguments
  `-m threedbutler --launched`, icon `icons/3dbutler.ico` inside the installed package, working
  directory the user's home directory, description "3D Butler".
- The shortcut is written by Windows PowerShell (part of Windows) with the system's scripting
  component (WScript.Shell); the paths are passed as environment variables, not in the command text.
  A single command passed with `-Command` is allowed by every default execution policy ("Restricted
  permits individual commands", Microsoft Learn, about_Execution_Policies). Without PowerShell,
  creating the launcher fails with a message. No console window opens (CREATE_NO_WINDOW).
- A shortcut counts as created by 3D Butler if its arguments contain `-m threedbutler --launched`;
  another `3D Butler.lnk` is left alone with a message, as on macOS.
- If the Python environment no longer exists, Windows itself reports the missing target of the
  shortcut when it is started (3D Butler cannot run then).
- Checked automatically on GitHub Actions (Windows): a shortcut is written to a temporary folder and
  read back (target, arguments, icon); `pythonw.exe` exists next to `python.exe` in a uv environment.

Decisions for 8c (Linux; implementation details, recorded for the review):
- The desktop entry `3dbutler.desktop` is written to `$XDG_DATA_HOME/applications` (default
  `~/.local/share/applications`) with `Type=Application`, `Name=3D Butler`, a `Comment`,
  `Exec="<python>" -m threedbutler --launched`, `Icon=3dbutler`, `Terminal=false` and
  `Categories=Graphics;Viewer;Engineering;` (Q-189; before: `Graphics;3DGraphics;`). The path in `Exec` is quoted and escaped as the Desktop Entry
  Specification requires (to verify with `desktop-file-validate` where available).
- The icon is installed as `$XDG_DATA_HOME/icons/hicolor/<size>/apps/3dbutler.png` for every size in
  `src/threedbutler/icons/hicolor`. Removing deletes the desktop entry and those icon files whose
  content is 3D Butler's.
- A desktop entry counts as created by 3D Butler if its `Exec` line contains `-m threedbutler --launched`.
- The system dialog (LCH-09) uses `kdialog` (KDE) and else `zenity`, whichever is installed; without
  either, the log file alone has the message.
- No `TryExec`: it would hide the entry silently once the Python environment is gone; instead the
  desktop reports the missing program when the entry is started (to verify by the user).

## Sub-steps (Q-160)

- 8a: common part (LCH-04, LCH-06 to LCH-13) and the macOS launcher (LCH-01); checked by the user.
- 8b: Windows launcher (LCH-02); automated tests on GitHub Actions for the created files; to be checked by
  hand (awaiting feedback from users, 2026-12-19).
- 8c: Linux launcher (LCH-03); automated tests for the created files; checked by hand by the user.

## Out of scope

- Start at login (LCH-05, withdrawn).
- Standalone application bundles with their own Python, installers, code signing: SPEC-038, built in
  step 8 after this spec (Q-154).
- Publishing to app stores or package managers.

## Open questions

- Q-172: answered: found in the user's check of 8a, each Dock click opens a new tab. A page cannot
  learn its tab or bring it to the front (only browser extensions can); switching tabs by AppleScript
  works only in some browsers on macOS, not in the user's default browser Zen (checked 2026-12-18).
  Decision: a click keeps opening a tab; LCH-14 makes tabs left open harmless; an own window is
  specified in SPEC-039 (user, 2026-12-18). Withdrawn proposal: open a tab only if none is open.
- Q-179: answered: no menu bar or tray icon on any system; on Windows and Linux a program without a
  window has no taskbar button, so 3D Butler runs there without a visible sign and is stopped from the
  web interface. macOS keeps the Dock integration with its own event loop instead of pystray; pystray
  and Pillow are removed. Proper handling comes with the own window (SPEC-039) (user, 2026-12-18).
  Makes Q-162, Q-163, Q-164 (tray part) and Q-167 moot.
- Q-174: answered: the quit icon leaves its page under the same notice, with the same behaviour, as a
  page that finds 3D Butler stopped by other means (LCH-08, LCH-14) (user, 2026-12-18).
- Q-173: answered: pages left open after 3D Butler stopped show a notice and offer "Reload" once it
  runs again; no automatic reload (user, 2026-12-18).

- Which of these are wanted, and in which order? Answered: LCH-01 to LCH-04 in step 8, LCH-05
  deferred (user, 2026-12-17).
- Q-154: answered: the launcher starts the installed 3D Butler (user, 2026-12-17); see LCH-07.
  Revisited 2026-12-18: both; this spec first, then downloadable applications (SPEC-038) once it
  works (user, 2026-12-18).
- Q-155: answered: both, settings page and command options (user, 2026-12-17).
- Q-156: answered: "Quit" in the web interface (user, 2026-12-17); also in the tray menu (LCH-04).
- Q-157: answered: log file, system dialog for a failed start (user, 2026-12-17).
- Q-158: answered: LCH-04 in step 8, LCH-05 deferred (user, 2026-12-17), withdrawn (user, 2026-12-26).
- Q-159: answered: own simple icon; the requirements for a final icon are listed above (user,
  2026-12-17).
- Q-160: answered: sub-steps 8a to 8c; manual checks: Linux by the user, Windows by hand (user, 2026-12-17); the Windows check awaits
  feedback from users (user, 2026-12-19).
- Q-161: answered: yes (user, 2026-12-17).
- Q-162: answered: the tray icon is shown however 3D Butler was started; no option (user, 2026-12-17).
- Q-163: answered: pystray and Pillow accepted (user, 2026-12-17); ADR-0001 is amended in 8a. Where the
  tray fails on a system, "Quit" in the web interface remains and the gap is reported.
- Q-164: answered: KDE Plasma (user, 2026-12-17). KDE shows tray icons through its status notifier
  support; which pystray backend works there is checked in 8c (to verify).
- Q-165: answered: as written in LCH-08 (user, 2026-12-17).
- Q-167: answered: the tray and menu bar use the coloured icon; refinements (small sizes, macOS
  margins, monochrome tray icon) are deferred in SPEC-037 (user, 2026-12-18).
- Q-166: answered: the fixed parts of the macOS bundle (Info.plist, icon, start script) are prepared
  in the package; creating the launcher copies them and writes only the path to Python (LCH-07).
  Downloadable bundles follow in SPEC-038 (user, 2026-12-18).