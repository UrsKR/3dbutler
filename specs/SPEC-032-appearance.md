# SPEC-032: Appearance (light, dark, follow system)

- Status: Implemented (2026-12-14, build step 2f+, approved by the user after review)
- Related: SPEC-011 (settings), SPEC-009 (preview, later)

## Purpose

Let the user choose between a light and a dark appearance, or follow the
operating system's setting.

## User story

As a maker, I want 3D Butler to appear dark when my system is dark (or always,
if I choose so), so that it is comfortable to use in the evening and fits my
other programs.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| APP-01 | The settings page shall offer the appearance choices "Light", "Dark" and "Follow system" (Q-091). | Must |
| APP-02 | "Follow system" shall be the default, also for existing settings files without the setting. | Must |
| APP-03 | With "Follow system", the appearance shall follow the operating system's light or dark mode as the browser reports it, and change without reloading when the system setting changes. | Must |
| APP-04 | The choice shall be stored in the settings file (SET-04), so that it applies in every browser used with this computer (Q-092). | Must |
| APP-05 | Every page, including dialogs (folder browser), messages, chips and forms, shall be readable in both appearances: text contrast at least 4.5:1 (WCAG AA). | Must |
| APP-06 | Saving the settings shall apply the new appearance immediately; no page shows a flash of the wrong appearance while loading. | Should |
| APP-07 | The first-start page shall use "Follow system"; the choice itself is offered on the settings page only (Q-093). | Should |

## Acceptance criteria

- **AC-1** (APP-01, APP-04): Given the settings page, when the user chooses "Dark" and saves, then `settings.json` contains the choice and every page is shown dark.
- **AC-2** (APP-02): Given a settings file without the setting, when 3D Butler starts, then "Follow system" is selected.
- **AC-3** (APP-03): Given "Follow system" and the browser reports dark mode, when a page opens, then it is dark; when the system switches to light, then the page turns light without reloading.
- **AC-4** (APP-05): Given each appearance, when the main pages are checked automatically, then text contrast is at least 4.5:1.

## Out of scope

- Further themes or freely chosen colours.
- The 3D preview's own colours (decided with SPEC-009, step 3).

## Open questions

- Q-091: answered 2026-12-14: "Light", "Dark", "Follow system".
- Q-092: answered 2026-12-14: settings file.
- Q-093: answered 2026-12-14: settings page only; first start follows the system.
