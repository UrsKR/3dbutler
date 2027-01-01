# What a folder is

- Status: Implemented (approved by the user 2026-12-26; the corrections of Q-440 and Q-502 are in versions 1.4.5 and 1.4.13)
- Replaces: TDL-01 of SPEC-077, and the parts of SPEC-004, SPEC-050 and SPEC-060 that hold for the library as well as for importing
- Used by: adding and importing; sorting out folders; categories (DEP-04); library, records and deleting (LIB-04, LIB-13)

## Purpose

3D Butler has to decide what a folder is in two situations: when the user has put it into the library, and when the user
imports it with "Add folder / archive". This spec holds what is the same in both: which folders are clear, what the answers for the
others mean, and what happens to the details. The two areas only say how the user is asked and what is moved or copied.

## Terms

- **Clear folder:** 3D Butler can tell what it is (ADD-02).
- **Unclear folder:** it could be one model, several models or a group, so the user is asked (CLN-25).
- **Details:** what a record or group record says about a model or group.
- **Kind of file:** the formats of model files, such as STL or 3MF, and the words "supported", "unsupported" and
  "presupported". A folder is named after a kind of file if its name contains one of them as a whole word, also in the plural,
  ignoring case: "STLs" and "Dragon supported" are, "Doorstep" is not.
- **Note:** the file `3dbutler-ignore.json` in a folder. It says which files in it are ignored, that the whole folder is
  ignored, or that its models are kept separate.

## Requirements

### Clear and unclear folders

| ID | Requirement | Priority |
|----|-------------|----------|
| ADD-02 | A folder with a record is a model, and one with a group record is a group. A folder without a record is a model if there are model files directly in it, but no model files, models or groups in its sub-folders, at any depth, and if it does not lie in a model or in another folder with model files directly in it. All these are clear, unless CLN-25 applies. A download from Thingiverse is clear as well (TDL-01). | Must |
| TDL-01 | A folder is a download from Thingiverse if it has a README or license file of Thingiverse (RDM-01) and a sub-folder `files` (ignoring case) with model files, and no model files directly in it. A folder with a record in it, at any depth, or that the user keeps separate (CLN-12) is not one. It is one model, not a category, and can be a member of a group. | Must |
| CLN-25 | A folder is unclear if one of these is true. **Own files and sub-folders:** it has no record, and there are model files both directly in it and in sub-folders, at any depth. **Kinds of files:** it has no model files directly in it and no record below it, but at least two direct sub-folders with model files directly in them, all named after kinds of files. **Models named after kinds of files:** the same, but some or all of these sub-folders are models already; here files directly in the folder do not matter. **Model in a model:** it is a model, and a folder below it has a record of a model. If unclear folders lie in each other, only the highest counts. In the library, a folder that only has ZIP archives is unclear as well (ZIP-10). | Must |
| CLN-32 | One case differs: a folder with model files directly in it that already has models or groups with a record below it. In the library, it is a level of a category, its models and groups are shown as usual, and its loose files are a problem (ADD-50). When it is imported, it is unclear, since the loose files would be left out otherwise. | Must |
| CLN-34 | A model whose own record cannot be read, with a model inside it, is a problem in the library, so that the user can repair the record. When it is imported, it is unclear like any model in a model, and the user is told that its details are not taken over (CLN-24). | Must |
| CLN-06 | What is ignored, a folder with everything in it or a single file, is treated as if it were not there: an ignored model file makes its folder neither a model nor unclear. This is kept in the note in the folder, so that it also counts after the folder is moved or on another computer. | Must |

### The answers

| ID | Requirement | Priority |
|----|-------------|----------|
| CLN-10 | **One model:** everything in the folder becomes one model, with the sub-folders as parts. **Several unrelated models:** the folder becomes a level of a category. The files directly in it are divided among models by their names (SPL-02), and clear sub-folders become models as they are. Unclear sub-folders are asked about afterwards. **A group of related models:** the folder becomes a group. The direct sub-folders with model files directly in them, with a record, or that are a download from Thingiverse (TDL-01) become its members, and the files directly in the folder its own files. | Must |
| CLN-26 | Only possible answers are offered. "A group" needs such a sub-folder and no group in the folder. A folder that is or becomes a member of a group can only be one model. | Must |
| CLN-04 | "One model" is preselected, since it can be split later. Only for a folder with own files and sub-folders nothing is preselected, since it could be a category with a loose file. Nothing happens without an answer. | Must |

### What happens to the details

| ID | Requirement | Priority |
|----|-------------|----------|
| CLN-07 | **One model** keeps the details of the folder itself. Those of models inside are lost, except for the part names given there. **A group** takes over title, description, thumbnail, unknown fields (MOD-07) and the part names of its own files if the folder was a model; keywords, creator, license and source links are lost, since a group has none. Its members keep their details. | Must |
| CLN-31 | If models named after kinds of files become one model, their details are combined. The title is the name of the folder. Keywords and source links are joined. Description, creator and license are taken over if the models do not differ in them. Part names stay; files without one get that of their folder. The first chosen thumbnail is taken over. | Must |
| SPL-07 | If a folder with a record becomes several models, each new one takes over the description, keywords, creator, license, source links and unknown fields, also one made of a clear sub-folder without a record. Part names and the chosen thumbnail go with their files; a part name that is only the name of the sub-folder is dropped when this becomes a model. | Must |
| CLN-30 | In the library, the "Added" date stays; combined models get the earliest one. An imported model or group counts as added on the day of the import. | Must |
| ADD-08 | A model that is made from a folder without a record gets the keyword "auto-adopted", so that models without details can be found and completed. It does not get it if it takes over details (SPL-07), or if the user has just entered its title and category: with "Add model", or with "Add folder / archive" for a folder that is added as a single model. | Must |

## Acceptance criteria

| ID | For | Given / When / Then |
|----|-----|---------------------|
| AC-FLD-01 | ADD-02, CLN-25 | Given `Lamp/` with `lamp.stl` and `images/`, `Bundle/` with files of several models, `Box/` with `box.3mf` and `Lid/lid.stl`, and `Dragon/` with `STL/` and `Supported/`, all without records, then "Lamp" and "Bundle" are clear, and "Box" and "Dragon" are unclear. |
| AC-FLD-02 | CLN-25 | Given `Tools/` with "Doorstep" and "Step stool", both with model files, then both are clear. |
| AC-FLD-03 | CLN-32 | Given `Figures/` with the model "Knight" and the loose `dragon.stl`, then the library reports the loose file as a problem, and nothing is asked. When `Figures/` is imported, it is asked about. |
| AC-FLD-04 | CLN-10, CLN-26, CLN-04 | Given `Box/`, then nothing is preselected. "One model" gives the model "Box", with the part name "Lid" for `lid.stl`; "A group" the group "Box" with the member "Lid" and the own file `box.3mf`. If `Box/` lies in a group, "A group" and "Several unrelated models" are not offered. |
| AC-FLD-05 | CLN-07 | Given the models `Box/` with a creator and `Box/Lid/` with a keyword and a part name, then "One model" keeps the creator and the part name, but not the keyword. "A group" keeps all details of "Lid", but not the creator. |
| AC-FLD-06 | CLN-31, CLN-30 | Given `Dragon/` with the models "STL" (creator A, keyword "red", added in 2023) and "Supported" (creator B, keyword "big", added in 2024), when they become one model, then "Dragon" has both keywords and the parts "STL" and "Supported", and neither creator is taken over without asking. In the library, it was added in 2023. |
| AC-FLD-07 | SPL-07, CLN-30 | Given "Bundle", added in 2024, with a creator, `cat.stl`, `dog.stl` and `Sub/s.stl` (part name "tail", chosen thumbnail), when it becomes several models, then "cat", "dog" and "Sub" have this creator, and `s.stl` has its part name and is the thumbnail of "Sub". In the library, all were added in 2024, after an import today. |
| AC-FLD-08 | ADD-08 | Given `Box/` without a record, when it is a group, then "Lid" has the keyword "auto-adopted". The models of AC-FLD-07 do not get it. |
| AC-FLD-09 | CLN-06 | Given `Box/` with `box.3mf` ignored, then it is not unclear any more, and `Lid/` is a model. |
| AC-FLD-10 | CLN-30 | Given the model `Box/` from 2024 with an inner model becomes a group in the library, then the group was added in 2024. |
| AC-FLD-11 | CLN-34 | Given the model `Box/` with a record that cannot be read, and the model "Lid" in it, then the library reports a problem and asks nothing. When it is imported, "What is this folder?" is asked, "One model" is preselected, and the user is told that the details of "Box" cannot be read. |
| AC-FLD-12 | CLN-32 | Given the category Home with the group "Shelf", its member "Cloud" and the model "Hook", when `loose.stl` is put into `Home/`, then "Shelf" is still a group with its member, "Hook" still a model, and only `Home` is a problem. |
| AC-FLD-13 | TDL-01 | Given `Pen Tray/` with `files/tray.stl` and `README.txt` and `LICENSE.txt` of Thingiverse, then it is a clear folder and one model. Given these texts are others, `files` has a record, or there is `extra.stl` directly in `Pen Tray/`, then it is none, and the other rules apply. |

## Decisions

- **Ask instead of guess:** no rule on names is right in all cases, and a wrong guess is hard to notice.
- **A bundle is not recognised.** A folder with files of unrelated models looks like a model with many parts; in real
  collections, neither the number of files nor their names tell them apart. The user splits it.
- **A category in the library is never asked about because of a loose file** once there are records below it, so that no
  answer can turn a sorted category into one model.
- **The name of a combined model is that of its folder,** since those of the models only name kinds of files.
- **The label is an ordinary keyword:** it can be filtered, removed for one model or for all (KEY-10), and works without
  3D Butler.

## Out of scope

- How the user is asked, and what is moved: areas "Sorting out folders" and "Adding and importing".

## Open questions

None. Q-440 was answered by the user (2026-12-26); see `specs/open-questions.md`.
