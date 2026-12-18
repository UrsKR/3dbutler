# ADR-0003: Packaging tool for the downloadable applications

- Status: Accepted (user, 2026-12-18; spike of sub-step 8d, Q-168). Amended 2026-12-18 (Q-180): Linux format
  Flatpak instead of AppImage
- Related: SPEC-038 (APP-01 to APP-07, Q-168, Q-170), SPEC-016 (LCH-04, LCH-09, LCH-10), SPEC-039
  (own window, Q-178), ADR-0001

## Context

SPEC-038 asks for one ready-to-run application per system, with Python included, built by GitHub
Actions for each release, one download file per system (Q-170). The spike on 2026-12-18 built 3D Butler
0.7.0 on macOS (Apple silicon) with two tools. Both started from a small entry module that calls
`threedbutler.cli.main(["--launched"])`. Each application was started with `open`, with isolated
settings, and checked: health check, start page, three.js, log file, browser opened, registration
with macOS (bundle identifier, type "Foreground"), Dock click (opens a tab), "Quit" sent to the
application, "Quit" in the web interface.

| | PyInstaller 6.22.3 | Briefcase 0.4.8 |
|---|---|---|
| License | GPLv2 or later with an exception allowing distribution of built programs | BSD-3-Clause |
| Functional checks above | all passed | all passed |
| First answer after start | about 2 s | about 3 s |
| Size of the application | 42 MB | 125 MB |
| Download as compressed DMG | 28 MB (made with `hdiutil`, part of macOS) | 45 MB (made by Briefcase) |
| Build time | 10.5 min, of which 10 min waiting with almost no CPU after one hook (cause unknown) | 28 s (plus 8 s for the DMG) |
| Package formats of the tool itself | none: an `.app` or a folder; DMG, Windows installer and AppImage need further tools (e.g. `hdiutil`, an installer builder, `appimagetool`) | macOS: DMG, PKG, zip; Windows: MSI, zip; Linux: AppImage, Flatpak, system packages (deb, rpm, pkg), as listed by `briefcase package --help` |
| Configuration | command options or a spec file | a `[tool.briefcase]` section in `pyproject.toml` |
| Signing | ad-hoc signature on macOS | ad-hoc signature on macOS |

Not checked in the spike (to verify in 8e and 8f): Windows and Linux builds of either tool. The Windows
build with Briefcase works on GitHub's runner (8e, 2026-12-18).

## Decision

Briefcase (accepted by the user 2026-12-18).

## Rationale

- It produces the one file per system that Q-170 asks for (DMG, MSI, Flatpak) from one
  configuration, without a further tool per system; with PyInstaller, 8e and 8f would each need an
  additional packaging tool and its configuration.
- Short builds; no unexplained waiting.
- BSD license.
- Briefcase is part of the BeeWare project, which also makes a GUI toolkit; whether that helps with
  an own window (SPEC-039) is to verify with Q-175.

## Consequences

- The download is larger: 45 MB instead of 28 MB on macOS.
- `pyproject.toml` gets a `[tool.briefcase]` section and the repository a small entry module for the
  application; the release workflow runs `briefcase build` and `briefcase package` per system.
- Briefcase writes the application name into the bundle identifier as it is; Apple allows only
  letters, digits, hyphens and periods there. The application is therefore named `threedbutler-app`
  (Python module `threedbutler_app`), giving `io.github.urskr.threedbutler-app`; the launcher of
  SPEC-016 uses `io.github.urskr.3dbutler`. Both are 3D Butler; for macOS they are separate
  applications.
- A downloaded application has to tell 3D Butler that it is one, so that the settings page hides
  "Create launcher" (APP-03).
- The applications stay unsigned (Q-169); the ad-hoc signature does not avoid Gatekeeper's warning for
  downloaded files.

## Alternatives considered

- **PyInstaller:** smaller download, widely used; but no package formats of its own, and its build
  waited for ten minutes without a known cause.

## Amendment 2026-12-18: Flatpak instead of AppImage on Linux (Q-180)

At the start of 8f: Briefcase 0.4.8 warns "Use of AppImage is not recommended!", calling AppImage
"highly unreliable as a distribution platform" and suggesting system packages or Flatpak. An AppImage
also has no installation step, so it creates no applications menu entry (APP-03). The user chose
Flatpak (Q-180): a single `.flatpak` bundle, installed by the user, with the menu entry. Consequences:
3D Butler runs in Flatpak's sandbox with only the permissions it is given (SPEC-038 decisions for 8f,
Q-181); installing needs the Flatpak runtime from Flathub once; Flatpaks cannot be built inside Docker
(Briefcase documentation), so the release job builds directly on the runner.
