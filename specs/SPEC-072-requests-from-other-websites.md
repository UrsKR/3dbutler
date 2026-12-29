# SPEC-072: No requests from other websites

- Status: Draft
- Owner: (user)
- Related: area "Settings, start, window" (RUN-02, AC-SET-19, SET-07); "Adding and importing" (ADD-40)

## Purpose

While 3D Butler runs, a website that is open in the browser can send requests to it. Changes are refused already, and the browser does
not let the website read any answer. Two gaps remain:

- **Folders in the address:** some addresses of 3D Butler name a folder, e.g. those that check the library folder, list folders or show
  "Add folder". A website can request them, and 3D Butler then looks for that folder. If it is on a server of an attacker, Windows may
  sign in there and so give away the user's name and a form of the password (to verify; it does not change what is built).
- **Embedding:** 3D Butler does not forbid other websites to show its pages inside their own. A website could do so invisibly and lead the
  user to click something in 3D Butler, e.g. "Delete".

AC-SET-19 says already that a website can neither read nor change anything. This spec makes 3D Butler refuse the request itself.

## User story

As a user who has 3D Butler running while browsing, I want other websites to get no answer from it, so that they can neither use it
against me nor learn anything about my computer.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| RUN-11 | 3D Butler refuses every request that the browser marks as coming from another website, before it looks at anything the request names. Another program with web pages on the same computer counts as another website. | Must |
| RUN-12 | If the user followed a link on another website, a page says that 3D Butler cannot be opened from other websites, with a link to the overview. | Must |
| RUN-13 | The pages of 3D Butler forbid being shown inside a page of another website. | Must |
| RUN-14 | Everything else works as before: the window, "Open in browser", bookmarks, addresses typed into the browser, links in other programs, and a second start (RUN-05). | Must |

## Acceptance criteria

- **AC-1** (RUN-11): Given a request marked as coming from another website, when it names a folder to check, to list or to add, then it is
  refused, and the folder is not looked for. The same goes for every other address of 3D Butler, and for a request from another port of
  the same computer.
- **AC-2** (RUN-12): Given a website with a link to 3D Butler, when the user clicks it, then the page with the explanation is shown. Its
  link leads to the overview, which works as usual.
- **AC-3** (RUN-13): Given a website that embeds the overview, then the overview is not shown there. Every page of 3D Butler carries the
  ban, so that this does not depend on RUN-11.
- **AC-4** (RUN-14): Given a request without such a mark, or marked as entered by the user or as coming from 3D Butler itself, then it is
  answered as before.

## Technical notes

- The mark is the header `Sec-Fetch-Site`. Refused are the values `cross-site` and `same-site` (another port of the same computer);
  `same-origin`, `none` and a missing header are accepted. For changes, the check of `Origin` stays.
- The ban on embedding is `Content-Security-Policy: frame-ancestors 'none'` and, for older browsers, `X-Frame-Options: DENY`. 3D Butler
  embeds none of its own pages.
- Both belong in the one place that already checks each request (`_local_only`).

## Decisions

- **All addresses, not only those that name a folder:** one rule without exceptions is simpler, and no new address can be forgotten.
- **Links on other websites do not open 3D Butler either** (user, 2026-12-29). Such links are rare, and the page of RUN-12 explains what
  happened. Letting them through would need an exception for each page that takes a folder from its address.
- **No password or key for the pages:** it would not protect better against websites, and bookmarks would stop working.

## Out of scope

- Other programs and other users on the same computer: 3D Butler has no accounts (area "Vision and constraints").
- Browsers that do not send the mark. For them, the protection stays as it is today, plus the ban on embedding.
- Signed downloads (Q-169) and an update check, since 3D Butler does not use the internet (NFR-01).

## Open questions

None. Q-521 was answered by the user (2026-12-29); see `specs/open-questions.md`.
