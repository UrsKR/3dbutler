# SPEC-036: License links and suggestions

- Status: Approved, built 2026-12-17 in step 6b, awaiting review by the user; license buttons (LCS-10 to LCS-14) added and built 2026-12-17 on the user's instruction (2026-12-17 as "License summary"; revised the same day: summaries dropped, list limited to common licenses; revision approved by the user 2026-12-17, Q-147; build step 6b)
- Owner: (user)
- Related: SPEC-002 (license field), SPEC-006 DET-05, DET-15, SPEC-008 (withdrawn; origin of SRC-12), SPEC-019

## Purpose

A model's license tells what one may do with it. The details page links a
recognised license to its full text, and the edit page suggests the common
licenses while typing, so that values are spelled consistently. Taken over from
SPEC-008 SRC-12 (confirmed Q-048) when the metadata fetch was withdrawn; kept
by the user 2026-12-17 (Q-136). Summaries of the terms were dropped by the user
on 2026-12-17. Works entirely offline (NFR-01).

## User story

As a maker, I want to open the text of a model's license with one click and enter
licenses in a consistent spelling, so that I can check what I may do with a model.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| LCS-01 | The system shall show the license of a model as entered and, for a license of the built-in list that has a license text, a link to that text. (Former SRC-12, Q-048; without summaries, user 2026-12-17.) | Must |
| LCS-02 | The built-in list is bundled with the application; recognising a license needs no internet access (NFR-01). The link opens only when the user clicks it. | Must |
| LCS-03 | A license value that matches no entry of the list is shown as text only, as today. | Must |
| LCS-04 | The license stays a free text field on the edit page (DET-05); the link is derived from it and never stored. | Must |
| LCS-05 | A license value matches a list entry when it equals one of the entry's accepted spellings, ignoring case, spaces and hyphens. A version number in the value (2.0, 2.5, 3.0, 4.0) is recognised; the link goes to that version (Q-139). | Must |
| LCS-06 | The license field on the edit page shall suggest the licenses of the list while typing, as the category field does; any other text can still be entered (Q-140). | Should |
| LCS-07 | For a Creative Commons value without a version, the link goes to the version-less address, which leads to the current version, with the note "Version not stated; the link shows the current version." (Q-143) | Must |
| LCS-08 | For the Standard Digital File License, whose terms differ by foundry, no link is shown, but the note "Terms set by the foundry; see the model's source page." (Q-144) | Must |
| LCS-09 | Public Domain has no license text: it is recognised (suggested while typing) but shown without link and without note (Q-145). | Must |
| LCS-10 | For the six Creative Commons licenses and CC0, the details page shows the official Creative Commons 88x31 button (SVG), linked to the license text like the name; also for a value without version (LCS-07). (User 2026-12-17, Q-148; place: LCS-14.) | Should |
| LCS-11 | For Public Domain, the details page shows the Creative Commons "Public Domain" 88x31 button (SVG), without link (LCS-09); place: LCS-14. (User 2026-12-17, Q-148.) | Should |
| LCS-12 | For the Standard Digital File License, the details page shows a 3DButler button in the style of the CC0 button: the initial of the foundry in the circle instead of the 0, "STANDARD LICENSE" instead of "PUBLIC DOMAIN". The foundry is the host of the model's first source link (SPEC-002 `source_urls`) without a leading "www."; its first letter or digit, upper case. Without a source link, the button is shown with an empty circle (user 2026-12-17). The button is an SVG file of the application (`static/standard-license.svg`, empty circle); the application serves it with the initial filled in at `/license-buttons/standard-license/<initial>.svg` (initial: one character A-Z or 0-9). It is drawn by 3DButler and contains no Creative Commons mark. (User 2026-12-17, Q-148.) | Should |
| LCS-13 | The Creative Commons buttons are downloaded once from the Creative Commons website and bundled with the application (`static/vendor/cc/`, NFR-01, NFR-02); no image is loaded from the internet. They are used only to describe the license of a model, as the Creative Commons Trademark Policy requires. The buttons are decorative (empty alternative text): the license name stands next to them. | Must |
| LCS-14 | The button stands to the right of the fields Creator and License, spanning both rows, so that the rows keep their height. It follows directly after the longer of the two values (user 2026-12-17); a note of the license (LCS-07, LCS-08) runs below the button, over the full width, and does not push it to the right (user 2026-12-17); with too little room the values wrap and keep the remaining width; the other fields use the full width. Without a button, the fields keep the full width. The button repeats the license link (for screen readers and keyboard, the license name is the link; the button is hidden from them). (User 2026-12-17, option A of Q-149; to be reviewed in the app.) | Should |

## Acceptance criteria

- **AC-1** (LCS-01): Given a model with the license "CC BY-NC 4.0", when its details page opens, then the page shows "CC BY-NC 4.0" with a link to https://creativecommons.org/licenses/by-nc/4.0/.
- **AC-2** (LCS-03): Given a model with the license "My own terms", when its details page opens, then the license is shown as text, without link.
- **AC-3** (LCS-02): The list is part of the application files; no request leaves the machine when the page opens.
- **AC-4** (LCS-04): Given the link is shown, when the sidecar is read, then it contains only the license value as entered.
- **AC-5** (LCS-05): Given the license "cc by-nc 3.0" or "CC-BY-NC 3.0", then the link goes to https://creativecommons.org/licenses/by-nc/3.0/.
- **AC-6** (LCS-06): Given the edit page, when the user types "CC BY" in the license field, then the matching licenses of the list are suggested.
- **AC-7** (LCS-07): Given the license "Creative Commons - Attribution - Non-Commercial - No Derivatives", then the link goes to https://creativecommons.org/licenses/by-nc-nd/ and the note "Version not stated; the link shows the current version." is shown.
- **AC-8** (LCS-08): Given the license "Standard Digital File License", then no link is shown, and the note "Terms set by the foundry; see the model's source page." is shown.
- **AC-9** (LCS-09): Given the license "Public Domain", then it is shown as text, without link and note.
- **AC-10** (LCS-10): Given the license "CC BY-SA 4.0" (or "Creative Commons - Attribution - Share Alike"), when the details page opens, then the button `by-sa.svg` is shown, linked to the license text. "CC0 1.0" shows `cc-zero.svg`.
- **AC-11** (LCS-11): Given the license "Public Domain", then the button `publicdomain.svg` is shown, without link.
- **AC-12** (LCS-12): Given the license "Standard Digital File License" and the first source link https://makerworld.com/en/models/123, then the button `/license-buttons/standard-license/M.svg` is shown, an SVG with the letter "M" and the text "STANDARD LICENSE"; with https://www.printables.com/model/1 the letter is "P"; without a source link the button `standard-license.svg` with an empty circle is shown.
- **AC-13** (LCS-13): The buttons are files of the application; no request leaves the machine when the page opens (as AC-3). A license value outside the list shows no button.
- **AC-14** (LCS-14): Given a license with a button, when the details page opens, then the button is directly to the right of the longer of the Creator and License values, and the License row is no taller than the Creator row. Given the license "Standard Digital File License", the note stands below the button, and the button follows directly after the license name.

## License list

Compiled 2026-12-17 from the values in the user's library and collection (read only) and the
sources below; summaries dropped and less common licenses left out by the user (2026-12-17).
Confirmed by the user 2026-12-17 (Q-147).

| Entry | Accepted spellings (examples; case, spaces and hyphens ignored, LCS-05) | Link |
|-------|---------------------------------|------|
| CC BY | CC BY 4.0; CC-BY 4.0; Creative Commons - Attribution | https://creativecommons.org/licenses/by/<version>/ |
| CC BY-SA | CC BY-SA 4.0; Creative Commons - Attribution - Share Alike | .../by-sa/<version>/ |
| CC BY-NC | CC BY-NC 4.0; CC-BY-NC 4.0; Creative Commons - Attribution - Non-Commercial | .../by-nc/<version>/ |
| CC BY-NC-SA | CC BY-NC-SA 4.0; Creative Commons - Attribution - Non-Commercial - Share Alike | .../by-nc-sa/<version>/ |
| CC BY-ND | CC BY-ND 4.0; Creative Commons - Attribution - No Derivatives | .../by-nd/<version>/ |
| CC BY-NC-ND | CC BY-NC-ND 4.0; Creative Commons - Attribution - Non-Commercial - No Derivatives | .../by-nc-nd/<version>/ |
| CC0 | CC0 1.0; CC0 | https://creativecommons.org/publicdomain/zero/1.0/ |
| Public Domain | Public Domain | none (LCS-09) |
| Standard Digital File License | Standard Digital File License; SDFL | none (LCS-08) |

Left out as less common (shown as text, LCS-03): GNU GPL, GNU LGPL, BSD, Commercial Use,
Commercial Use - No Derivatives, Apache License 2.0, CERN Open Hardware Licence, Open Community
License, "All Rights Reserved", club and membership licenses, and custom terms.

Links checked 2026-12-17: the version-less Creative Commons addresses redirect to version 4.0;
versioned addresses such as `/licenses/by-nc/3.0/` exist; the CC0 address exists.

License buttons (LCS-10, LCS-11, LCS-13): 88x31 SVG files downloaded 2026-12-17 from
https://mirrors.creativecommons.org/presskit/buttons/88x31/svg/ (by, by-sa, by-nc, by-nc-sa, by-nd,
by-nc-nd, cc-zero, publicdomain), as linked from https://creativecommons.org/mission/downloads/.
Terms of use: Creative Commons Trademark Policy, https://creativecommons.org/policies/ (button
marks may be used solely to describe the Creative Commons legal tool that applies to a work, with a
link to the deed; images downloaded from the Creative Commons website). Note: the "Public Domain"
button is the Public Domain Mark's button; 3DButler shows it for every value "Public Domain",
without link, as decided by the user (2026-12-17, Q-148).

Sources:
- Values found: library `~/Documents/3DLib` ("CC BY-NC-SA 4.0", "CC BY-SA 4.0", "Public Domain");
  collection: two Thingiverse `LICENSE.txt` ("Creative Commons - Attribution",
  "Creative Commons - Attribution - Non-Commercial - No Derivatives").
- Printables Terms of Service, section 2.3 (license families offered):
  https://www.prusa3d.com/page/terms-of-service-of-printables-com_231249/
- Prusa blog, Printables Store launch: https://blog.prusa3d.com/printables-store_87810/
- MakerWorld common licenses (third-party guide):
  https://modelrover.com/g/makerworld-standard-digital-file-license
- Thingiverse license names (third-party tool documentation): https://github.com/nomike/thingiverse-publisher
- STL license overview: https://orefly.com/stl-files/stl-file-licenses/
- Not readable automatically (HTTP 403, not circumvented): all3dp.com legal guide, makerworld.com.

## Out of scope

- Summaries of license terms (dropped by the user, 2026-12-17).
- Recognising a license in `LICENSE*` files (SPEC-019 RDM-03, deferred).

## Open questions

- Q-139: answered: accepted spellings, compared ignoring case, spaces and hyphens (LCS-05).
- Q-140: answered: yes (LCS-06).
- Q-143: answered: version-less address with the note (LCS-07).
- Q-144: answered: no link, with the note (LCS-08).
- Q-145: answered: no summary (summaries dropped altogether); Public Domain without link (LCS-09).
- Q-146: answered: the list is okay; then reduced to the common licenses (user, 2026-12-17).
- Q-147: answered: the list as above (user, 2026-12-17).
- Q-148: answered: CC buttons as SVG; the CC "Public Domain" button for Public Domain; for the
  Standard Digital File License an own button in the style of the CC0 button with the foundry's
  initial and "STANDARD LICENSE" (user, 2026-12-17). Without a source link the button with an empty circle;
  the button is an SVG file like the CC buttons (user, 2026-12-17).
- Q-149: answered for now: place of the button: option A (to the right of Creator and License, spanning
  both rows) is built first for review; the small 80x15 buttons (B) and a place next to the title (C)
  stay options; below the fields (D) is out (user, 2026-12-17).
