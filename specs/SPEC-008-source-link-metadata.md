# SPEC-008: Source link and metadata fetch

- Status: Withdrawn (2026-12-17, user: "Drop the entire feature. Manual is good enough."). Creator, licence and source links stay manual fields (SPEC-002, SPEC-006). SRC-12 (offline licence summary) is not network-dependent; whether it is kept is open (Q-136).
- Related: SPEC-002, SPEC-004, SPEC-006, NFR-01

## Purpose

Models downloaded from a foundry carry obligations (license, attribution).
3DButler keeps the link to the origin and fetches license and creator
from it, so that this information is not lost.

This is the only feature of 3DButler that uses the internet. It is
optional and only runs when the user triggers it.

## User story

As a maker, I want to paste the link of a model's foundry page and have
3DButler fill in license and creator, so that I can respect
the license and find the original again.

## Supported foundries (first version)

- printables.com (Must)
- makerworld.com (Must)
- thingiverse.com (Should; 7 links in the collection, Q-018)

How the data is obtained (public page markup, embedded structured data, or an
API) is **not yet known** and must be determined in a technical spike before
this spec can be approved (Q-019). These sites may restrict automated access;
their terms of use must be checked.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| SRC-01 | The system shall allow storing any number of source links (URLs) per model, in an order chosen by the user; the first is the main link (Q-035). | Must |
| SRC-02 | The system shall validate that the source link is an `http`/`https` URL and recognise which supported foundry it belongs to. Links to other sites are accepted and stored but not fetched. | Must |
| SRC-03 | When the main link points to a supported foundry and the user triggers "fetch metadata", the system shall fetch license and creator name (original title dropped 2026-12-15, Q-104). | Must |
| SRC-04 | The system shall never fetch automatically in the background; every fetch is triggered by the user (single model or explicit bulk action). | Must |
| SRC-05 | The system shall show the fetched values to the user before saving them, side by side with the current values, and let the user accept or reject each one (also protects manual edits, Q-009). | Must |
| SRC-06 | The system shall handle failures (offline, timeout, page changed, access blocked, model removed) with a clear message and without changing stored data. | Must |
| SRC-07 | The system shall implement each foundry as a separate, replaceable adapter, so that changes on one site affect only one adapter and further foundries can be added. | Must |
| SRC-08 | The system shall store the time of the last successful fetch (`metadata_fetched_at`). | Should |
| SRC-09 | The system shall use a timeout (proposal: 15 s) and send no personal data or cookies with the request. | Must |
| SRC-10 | The system shall offer a bulk action "fetch metadata for all models with a source link but no license". | Could |
| SRC-12 | The system shall show the license as a short summary of its terms (e.g. "attribution required, no commercial use") and a link to the license text, for a built-in list of common licenses (Creative Commons variants, GPL, MIT, and the standard licenses offered by the supported foundries; list to be compiled from the actual values found). Unknown licenses are shown as text only. The summaries are bundled with the application (NFR-01). (Confirmed, Q-048.) | Must |
| SRC-11 | The system shall fetch a preview image from the foundry page and store it in the model directory, if the user wants it. | Could |

## Acceptance criteria

- **AC-1** (SRC-03): Given a valid printables.com model link and internet access, when the user fetches metadata, then license and creator are filled in (verified against a recorded sample page in automated tests).
- **AC-2** (SRC-06): Given no internet access, when the user fetches metadata, then a message "no connection" is shown and the model is unchanged.
- **AC-3** (SRC-02): Given a link to an unsupported site, when it is saved, then it is stored and the fetch action is disabled with an explanation.
- **AC-4** (NFR-01): Given no internet access, when the user uses any other function, then it works without errors or delays.

## Out of scope

- Downloading model files from the foundry (Q-012)
- Login to foundry accounts

## Spike result (Q-019, 2026-12-17)

- printables.com, makerworld.com and thingiverse.com answer requests from a non-browser client with a bot-protection challenge page (HTTP 403, "Just a moment..."). Anonymous automated fetching is therefore not possible without disguising the client as a browser, which 3DButler will not do.
- robots.txt: Printables and MakerWorld allow access to model pages; the robots.txt of Thingiverse is itself behind the challenge.
- Offline alternative examined: 53 of the 62 link files in the collection carry the creator in their file name (Printables 42, Thingiverse 7, MakerWorld 4). Not pursued: the user dropped the feature.
- Consequence: the spec is withdrawn; no ADR is needed.

## Open questions

- Q-018: answered: Thingiverse as Should.
- Q-019: Technical spike, approved by the user, to be done after the first build step: for printables.com, makerworld.com and thingiverse.com find out (1) whether license, creator and title can be read anonymously, (2) if not, whether it is possible logged in, and (3) whether the terms of use permit it. Only public pages and links from the user's collection are used; no personal data is sent. Result goes into an ADR.
- Q-009: answered: covered by SRC-05.
