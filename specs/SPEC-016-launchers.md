# SPEC-016: Launchers (Dock, Start menu, applications menu, menu bar / tray)

- Status: Draft (scheduled as build step 8 by the user 2026-12-17: all three systems, sub-steps per system;
  refined 2026-12-17, Q-154 to Q-161). Earlier: Deferred (decision 2026-12-13)
- Owner: (user)
- Related: SPEC-015 (starting from the terminal, RUN-01 to RUN-09), SPEC-011 (settings page), SPEC-028
  (tests on Windows and Linux), ADR-0001 (stack; new dependencies, Q-163), NFR-04 (platform layer)

## Purpose

Start 3DButler without a terminal, like a normal application, on macOS, Windows and Linux; see
that it is running and stop it again.

## User story

As a maker, I want to start 3DButler from the Dock, the Start menu or the applications menu and
stop it from its menu bar or tray icon, so that I do not need a terminal for daily use.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| LCH-01 | macOS: the launcher is an application bundle `3DButler.app` in the user's Applications folder (`~/Applications`), with the application icon; it can be placed in the Dock by the user. Its fixed parts (Info.plist, icon, start script) are prepared in the package; creating the launcher copies them and writes the path of LCH-07 (Q-166). (Sub-step 8a) | Must |
| LCH-02 | Windows: the launcher is a Start menu entry "3DButler" in the user's Start menu, with the application icon. It starts 3DButler without a console window. (Sub-step 8b) | Must |
| LCH-03 | Linux: the launcher is a desktop entry (`3dbutler.desktop`) in the user's applications directory (`$XDG_DATA_HOME/applications`, default `~/.local/share/applications`), with the application icon installed in the user's `hicolor` icon theme. (Sub-step 8c) | Must |
| LCH-04 | While 3DButler runs, a menu bar icon (macOS) or tray icon (Windows, Linux) shows it, with the menu entries "Open 3DButler" (opens the start page in the browser) and "Quit 3DButler" (LCH-08). Shown however 3DButler was started (Q-162). (User 2026-12-17, Q-158) | Must |
| LCH-05 | Optional start at login. (Deferred by the user 2026-12-17, Q-158) | Deferred |
| LCH-06 | A launcher is created and removed (a) on the settings page, in a section "Launcher" that says whether a launcher exists and where, with the buttons "Create launcher" / "Remove launcher", and (b) with the command options `--create-launcher` and `--remove-launcher`, which print what was done and exit. Creating again replaces an existing launcher (e.g. after 3DButler was reinstalled). Removing deletes only what 3DButler created. (Q-155) | Must |
| LCH-07 | A launcher starts 3DButler with the Python environment in which 3DButler runs when the launcher is created (on Windows its `pythonw.exe`, so that no console window opens). Installing 3DButler once as a command (`uv tool install <project folder>`, to verify in 8a) is the documented way (README); a launcher created from a development checkout points to that checkout. If the environment no longer exists, starting the launcher fails with the message of LCH-09. (Q-154) | Must |
| LCH-08 | 3DButler can be stopped from the web interface: an icon with "Quit 3DButler" as accessible name and tooltip in the top bar of every page, next to the settings icon (Q-165). After a confirmation, 3DButler stops as with Ctrl+C (RUN-06) and the page says "3DButler has stopped. You can close this tab." The tray menu's "Quit 3DButler" (LCH-04) does the same without confirmation. (Q-156) | Must |
| LCH-09 | Without a terminal, the messages that RUN-04 and RUN-05 print go to a log file `3dbutler.log` in the configuration directory, replaced at each start. A start that fails (e.g. the port is used by another program, RUN-05) is also shown in a system dialog where the system offers one: macOS and Windows; Linux if a dialog program is available (to verify in 8c). (Q-157) | Must |
| LCH-10 | Starting a launcher while 3DButler runs opens the browser on the running instance (RUN-05); no second server and no second tray icon start. (Q-161) | Must |
| LCH-11 | The launchers use the application icon of 3DButler in the formats listed below (section "Application icon"): the icon supplied by the user on 2026-12-18, built into ICO, ICNS and `hicolor` PNG files in `src/threedbutler/icons/` (see its README). There is no monochrome variant yet: the tray and menu bar (LCH-04) use the coloured icon (Q-167); refinements deferred in SPEC-037. (Q-159) | Must |
| LCH-13 | The README contains brief install instructions for each system: installing uv (which provides the right Python), installing 3DButler once as a command (LCH-07), starting it, and creating the launcher. Commands are taken from the official uv documentation and checked when written. (User 2026-12-18) | Must |
| LCH-12 | Creating and removing launchers, the tray icon and the system dialog are encapsulated in the platform layer (NFR-04); tests write only into temporary directories (CLAUDE.md). | Must |

## Acceptance criteria

- **AC-1** (LCH-06, LCH-01 to LCH-03): Given no launcher, when the user selects "Create launcher" on the settings page, then the launcher of the current system exists at the place named in LCH-01 to LCH-03 and the settings page says so; "Remove launcher" deletes it again.
- **AC-2** (LCH-06): Given `3dbutler --create-launcher`, then the launcher is created, its location is printed and no server starts; `3dbutler --remove-launcher` removes it.
- **AC-3** (LCH-07): The created launcher names the Python environment that created it (on Windows `pythonw.exe`) and starts 3DButler as a module (`-m threedbutler`).
- **AC-4** (LCH-01): Given macOS, then `~/Applications/3DButler.app` contains `Contents/Info.plist` (name, identifier, icon file), `Contents/MacOS/` with the start file, and `Contents/Resources/` with the ICNS icon.
- **AC-5** (LCH-02): Given Windows, then the Start menu folder contains `3DButler.lnk` with the target `pythonw.exe`, the arguments `-m threedbutler` and the ICO icon. (Checked by hand by a friend of the user, Q-160.)
- **AC-6** (LCH-03): Given Linux, then `3dbutler.desktop` is a valid desktop entry (Type, Name, Exec, Icon) and the icon is installed in the `hicolor` theme. (Checked by hand by the user on a Linux desktop, Q-160.)
- **AC-7** (LCH-04, LCH-08): Given 3DButler is running, when "Quit 3DButler" is chosen in the tray menu, then the server stops, writes in progress complete (RUN-06) and the tray icon disappears.
- **AC-8** (LCH-08): Given the top bar, when the user selects the quit icon and confirms, then 3DButler stops and the page says "3DButler has stopped. You can close this tab."
- **AC-9** (LCH-09): Given the port is used by another program, when 3DButler is started from a launcher, then the log file and a system dialog name the port.
- **AC-10** (LCH-10): Given 3DButler is running, when the launcher is started again, then the browser opens on the running instance and only one tray icon is shown.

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

- Menu bar / tray: the library pystray (LGPLv3, version 0.19.5 of 2023-09-17) supports macOS,
  Windows and Linux; it needs Pillow for the image. Its `run()` must be called from the main thread
  on macOS, so the server runs in a second thread. Linux: the appindicator backend has menus but no
  default action; GNOME shows tray icons only with an extension (pystray documentation). The last
  release is over three years old: a risk, recorded for Q-163.
- Windows: whether `uv tool install` creates commands that start without a console window could not
  be confirmed; therefore LCH-07 starts `pythonw.exe` directly.
- macOS: whether the Dock shows the bundle's icon or a Python icon while 3DButler runs, and whether a
  bundle created locally starts without a Gatekeeper warning, is checked first in 8a.

## Sub-steps (Q-160)

- 8a: common part (LCH-04, LCH-06 to LCH-13) and the macOS launcher (LCH-01); checked by the user.
- 8b: Windows launcher (LCH-02); automated tests on GitHub Actions for the created files; checked by
  hand by a friend of the user.
- 8c: Linux launcher (LCH-03); automated tests for the created files; checked by hand by the user.

## Out of scope

- Start at login (LCH-05, deferred).
- Standalone application bundles with their own Python, installers, code signing: SPEC-038, built in
  step 8 after this spec (Q-154).
- Publishing to app stores or package managers.

## Open questions

- Which of these are wanted, and in which order? Answered: LCH-01 to LCH-04 in step 8, LCH-05
  deferred (user, 2026-12-17).
- Q-154: answered: the launcher starts the installed 3DButler (user, 2026-12-17); see LCH-07.
  Revisited 2026-12-18: both; this spec first, then downloadable applications (SPEC-038) once it
  works (user, 2026-12-18).
- Q-155: answered: both, settings page and command options (user, 2026-12-17).
- Q-156: answered: "Quit" in the web interface (user, 2026-12-17); also in the tray menu (LCH-04).
- Q-157: answered: log file, system dialog for a failed start (user, 2026-12-17).
- Q-158: answered: LCH-04 in step 8, LCH-05 deferred (user, 2026-12-17).
- Q-159: answered: own simple icon; the requirements for a final icon are listed above (user,
  2026-12-17).
- Q-160: answered: sub-steps 8a to 8c; manual checks: Linux by the user, Windows by a friend of the
  user (user, 2026-12-17).
- Q-161: answered: yes (user, 2026-12-17).
- Q-162: answered: the tray icon is shown however 3DButler was started; no option (user, 2026-12-17).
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