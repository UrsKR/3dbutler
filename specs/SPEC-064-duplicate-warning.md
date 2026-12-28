# SPEC-064: Warning about models that are already in the library

- Status: Approved (user, 2026-12-28); roadmap step 26, built in 1.4.16, waits for the user's check
- Owner: (user)
- Related: areas "Adding and importing" (ADD-06, ADD-21, ADD-46, CLN-14, CLN-15, DLG-23, DLG-24, DLG-33), "Dialogs, appearance,
  guidance" (DLG-05, DLG-10, DLG-14), "Library, records and deleting" (LIB-05)

## Purpose

When adding or importing, the user learns that a model seems to be in the library already, and so avoids having it twice.

## User story

As a collector who downloads models from several sites, I want to be told when I am about to add a model that I already
have, so that I can look at it first and decide.

## Requirements

### When a model seems to be there already

| ID | Requirement | Priority |
|----|-------------|----------|
| ADD-26 | A new model seems to be in the library already if at least one of ADD-51 to ADD-53 applies to a model there. Members of groups count, too. | Must |
| ADD-51 | **Same file:** at least one CAD or printable file has the same name, ignoring case, and the same size in both. Sub-folders do not matter. Other files, e.g. pictures or a license, do not count. It does not matter how many files either of them has: one file in common is enough. | Must |
| ADD-52 | **Same source link:** at least one source link leads to the same address. Differences in `http` or `https`, "www.", capital letters in the host, a slash at the end and everything from "#" on are ignored; what follows "?" counts. The addresses in the link files that are added count as source links (ADD-06), so the same `.webloc` file is found by its address. | Must |
| ADD-53 | **Same title,** ignoring case, in any category. | Must |
| ADD-54 | If the new folder becomes a group, its title is compared with those of the groups in the library, and each of its members and its own files as described above. If it becomes several models, each of them is compared. | Must |

### What the user sees

| ID | Requirement | Priority |
|----|-------------|----------|
| ADD-55 | "Add model" and "Add folder" ask before anything is copied. The question names the model that is there, its category and what is the same, e.g. "This model seems to be in the library already: “Lid rack” in Home / Kitchen (same file: lid.stl)." If there are several, the first five are named, those with the same file first, and then how many more there are. If a folder becomes several models or a group, the question says that at least one of them is there. | Must |
| ADD-56 | The buttons are "Cancel" and "Add anyway". "Cancel" leads back to the dialog with everything that was entered, the chosen files included. "Add anyway" adds the model as usual. | Must |
| ADD-57 | The name of each model in the question is a link to its page. The link opens in a new tab, or from the window in the default browser, so that nothing entered is lost. A short note or an icon next to it says so, also for screen readers. | Must |
| ADD-58 | The list of several folders says the same in the row of the folder, with the link. Such a row is not ticked at first. The user ticks it to import it anyway; no further question follows. If the folder can become different things, each of them is compared. | Must |

## Acceptance criteria

In all of them, the library has the model "Lid rack" in Home / Kitchen with `lid.stl`, `lid.FCStd`, `photo.jpg` and the source
link `https://www.printables.com/model/1`.

- **AC-1** (ADD-51, ADD-55): Given a folder "Pot holder" with `extra.stl` and the same `lid.stl`, when it is to be added, then the
  question names "Lid rack", Home / Kitchen and `lid.stl`, and nothing has been copied. With a `lid.stl` of another size,
  or with only `photo.jpg` the same, there is no question. Given a model there with the single file `hook.stl`, when a folder
  with five files, one of them the same `hook.stl`, is to be added, then the question names that model.
- **AC-2** (ADD-52): Given `new.stl` and a `.webloc` file with the address of "Lid rack", when they are chosen in "Add model", then
  the question names the same source link. The same goes for the address typed under "More details", and for
  `http://printables.com/model/1/#files`, but not for `https://www.printables.com/model/1?x=2`.
- **AC-3** (ADD-53): Given `new.stl` with the title "lid RACK", when it is to be added in Workshop, then the question names the same
  title. The same goes for Home / Kitchen.
- **AC-4** (ADD-56): Given the question in "Add model", when "Cancel" is chosen, then the files, the title and the category are still
  there and the library is unchanged. When "Add anyway" is chosen, then the model is added.
- **AC-5** (ADD-57): When the link in the question is followed, then the page of "Lid rack" opens in a new tab, as the note or
  icon next to the link says, and the dialog still has everything
  that was entered.
- **AC-6** (ADD-58): Given a list with the folders "Lid rack" and "Hook", then the row of "Lid rack" says that it seems to be in the
  library and is not ticked, and "Hook" is ticked. When "Import selected folders" is chosen, then only "Hook" is imported. When
  "Lid rack" is ticked, it is imported without a question.
- **AC-7** (ADD-26, ADD-54): Given "Lid rack" is a member of the group "Shelf", then it is found all the same. Given a folder that
  becomes a group with a member "Lid rack", then the question names "Lid rack".
- **AC-8** (ADD-55): Given seven models with the same source link, then the question names five and says "and 2 more".
- **AC-9** (ADD-26): Given a new model that shares nothing with those in the library, then it is added without a question.

## Decisions

- **One file in common is enough,** and so is a link or a title (user, 2026-12-28). A question too many costs a click; a missed
  duplicate costs tidying up later.
- **The contents of files are not compared.** That would take long with large files. A model with other file names, another
  title and no link is therefore not found.
- **The hint "The folder will be called “Lid rack (2)”" (DLG-33) stays.** It appears while typing and explains the name of the
  folder; the question comes afterwards.

## Out of scope

- Folders that a rescan adopts: they are in the library already (user, 2026-12-28).
- Finding duplicates among the models that are in the library, or among the folders of one list.
- Adding files to a model that is there.

## Open questions

None. Q-487 to Q-489 and Q-504 to Q-506 were answered by the user (2026-12-28); see `specs/open-questions.md`.
