/*
 * Editing files in the file table of a model, or of the own files of a group (specs/areas/details.md): part names, adding, deleting.
 * "Edit part names" shows a copy of the table with a field per file in its place (FED-02, FED-03); "Cancel" brings the
 * table back as it was. Keys, saving and refusing are those of the panels (panelEvents in panel.js, FED-04).
 * After every change, the page is fetched and what shows files is replaced, so that the 3D view stays as it is as long
 * as its file is there (FED-06, FED-09).
 * PRT-08, PRT-09: while part names are typed, the note on how the files will be named and the marks follow the input;
 * the server repeats every check, and the wording matches threedbutler.parts.
 * Without JavaScript the buttons are not shown (app.css).
 */
(function () {
  "use strict";

  const { element, focusPlace, panelEvents, sayProblem, showKeys, NOT_SAVED } = window.threedbutler;
  const details = document.querySelector(".details[data-url]");
  if (!details) return;
  let editing = null;  // {button, panel, input, status, save, changed, table, inputs, data, saving}
  let busy = false;

  const list = () => details.querySelector(".file-list");

  /** The answer of the server; with "error", nothing was changed. */
  async function request(path, body, noAnswer = NOT_SAVED) {
    try {
      const response = await fetch(`${details.dataset.url}/${path}`, body && { method: "POST", body });
      const data = await response.json().catch(() => ({}));
      return response.ok ? data : { ...data, error: data.error || "The change could not be saved." };
    } catch {
      return { error: noAnswer };
    }
  }

  // --- showing the new state ---------------------------------------------------------------------------------

  const fileInView = (viewer) => viewer.dataset.src || viewer.querySelector("img").getAttribute("src");

  function showView(now, next) {
    if (fileInView(now) !== fileInView(next)) {  // FED-09
      now.replaceWith(next);
      document.dispatchEvent(new Event("threedbutler:view"));
      return;
    }
    const [bar, newBar] = [now, next].map((viewer) => viewer.querySelector(".viewer-bar"));
    if (!bar) return;
    bar.querySelector(".viewer-name").replaceWith(newBar.querySelector(".viewer-name"));  // PNF-05
    bar.querySelector("form")?.remove();
    const offer = newBar.querySelector("form");  // "Use as thumbnail"
    if (offer) bar.insertBefore(offer, bar.querySelector(".reset-view"));
  }

  async function refresh() {
    try {
      const page = new DOMParser().parseFromString(await (await fetch(location.href)).text(), "text/html");
      const fresh = page.querySelector(".details[data-url]");
      const expanded = details.querySelector(".more-info").open;
      const title = details.querySelector(".title-row");  // "Split into models" depends on the files (SPL-01)
      title.replaceChildren(title.querySelector("h1"), ...[...fresh.querySelector(".title-row").children].slice(1));
      showView(details.querySelector(".viewer"), fresh.querySelector(".viewer"));
      const head = details.querySelector(".details-head");
      while (head.nextElementSibling) head.nextElementSibling.remove();
      head.after(...[...fresh.children].slice(1));
      details.querySelector(".more-info").open = expanded;
      window.threedbutler.setUpSections(details);
    } catch {
      location.reload();
    }
  }

  // --- part names (FED-01 to FED-06) -------------------------------------------------------------------------

  /** A copy of the table with a field in the row of every file that can be edited. */
  function tableWithFields(shown, names) {
    const files = new Map([...shown.querySelectorAll(".delete-file")].map((trash) => [trash.closest("tr").rowIndex, trash.value]));
    const rows = new Map([...files].map(([index, file]) => [file, shown.rows[index]]));
    const table = shown.cloneNode(true);
    const inputs = [];
    const copies = new Map([...rows].map(([file, row]) => [file, table.rows[row.rowIndex]]));
    const withPart = table.querySelector(":scope > colgroup > .col-part");
    if (!withPart) {
      table.querySelector(":scope > colgroup > .col-name").after(element("col", { class: "col-part" }));
      table.tHead.rows[0].cells[0].after(element("th", {}, "Part"));
    }
    copies.forEach((row, file) => {
      if (!withPart) row.cells[0].after(element("td"));
      const error = `part-error-${inputs.length}`;
      const input = element("input", { type: "text", value: names[file] || "", autocomplete: "off",
                                       "aria-label": `Part name for ${file}`, "aria-describedby": error });
      input.dataset.file = file;
      inputs.push(input);
      row.cells[0].replaceChildren(file);
      row.cells[1].replaceChildren(input, element("p", { class: "part-error", id: error }));
      row.cells[row.cells.length - 1].replaceChildren();
    });
    table.querySelectorAll("tr.archive-files").forEach((row) => row.remove());
    table.querySelectorAll(".group-row > th").forEach((cell) => { cell.colSpan = 6; });
    table.querySelectorAll(".section-toggle").forEach((button) => button.replaceWith(button.textContent));
    table.querySelectorAll("tbody.collapsed").forEach((section) => section.classList.remove("collapsed"));
    return { table, inputs };
  }

  async function startEditing(button) {
    if (busy) return;
    busy = true;
    const data = await request("part-names", undefined, "3D Butler did not answer.");
    busy = false;
    if (data.error) { window.threedbutler.tell(data.error); return; }
    const shown = list().querySelector(":scope > table.files");
    const { table, inputs } = tableWithFields(shown, data.names);
    const panel = element("div", { class: "part-names", role: "group", "aria-label": "Edit part names" });
    const notes = element("div", { class: "aside" });
    const status = element("p", { class: "panel-status", role: "status" });
    if (data.note) notes.append(element("p", { class: "naming-note hint", role: "status" }, data.note));
    if (data.hint) notes.append(element("p", { class: "hint" }, data.hint));
    notes.append(status);
    const save = element("button", { type: "button", class: "primary" }, "Save");
    const buttons = element("div", { class: "buttons decide" });
    buttons.append(notes, element("button", { type: "button", class: "cancel", "data-cancel": "" }, "Cancel"), save);
    showKeys(buttons);
    panel.append(table, buttons);
    editing = { button, panel, input: inputs[0], status, save, table: shown, inputs, data, saving: false,
                changed: () => inputs.some((input) => input.value !== input.defaultValue) };
    panel.addEventListener("focusin", (event) => { if (inputs.includes(event.target)) editing.input = event.target; });
    panel.addEventListener("input", () => { sayProblem(status, ""); checkPartNames(editing); });
    shown.replaceWith(panel);
    list().classList.add("editing");
    inputs[0].focus();
  }

  function stopEditing(returnFocus) {
    const { button, panel, table } = editing;
    editing = null;
    panel.replaceWith(table);
    list().classList.remove("editing");
    if (returnFocus) focusPlace(button);
  }

  async function saveNames(state) {
    if (state.saving) return;
    state.saving = true;
    state.save.disabled = true;
    sayProblem(state.status, "");
    const body = new URLSearchParams({ fingerprint: state.data.fingerprint });
    state.inputs.forEach((input) => { body.append("part_file", input.dataset.file); body.append("part_name", input.value); });
    const answer = await request("part-names", body);
    state.saving = false;
    state.save.disabled = false;
    if (editing !== state) {  // left with Escape while the answer was on its way
      if (!answer.error) await refresh();
      return;
    }
    if (answer.error) {
      if (answer.problems) showProblems(state, new Map(Object.entries(answer.problems)));
      sayProblem(state.status, answer.error);
      return;
    }
    editing = null;
    await refresh();
    const pen = list().querySelector(".edit-parts");
    if (pen) focusPlace(pen, { preventScroll: true });
  }

  function showProblems(state, problems) {
    state.inputs.forEach((input) => {
      const problem = problems.get(input.dataset.file);
      if (problem) input.setAttribute("aria-invalid", "true"); else input.removeAttribute("aria-invalid");
      input.nextElementSibling.textContent = problem || "";
    });
  }

  function checkPartNames(state) {
    const { title } = details.dataset;
    const noun = details.dataset.url.startsWith("/groups/") ? "group" : "model";  // GRP-16
    const normalize = (text) => text.replace(/\s+/g, " ").trim();
    // LIB-05 naming rule, as in threedbutler.naming.sanitize_name.
    const fileNamePart = (text) => text.replace(/[\/\\:*?"<>|\x00-\x1f\x7f]/g, "-").replace(/^[ .]+|[ .]+$/g, "");
    const extension = (name) => { const dot = name.lastIndexOf("."); return dot > 0 ? name.slice(dot).toLowerCase() : ""; };

    const problems = new Map();
    const seen = new Map();
    let missing = 0;
    state.inputs.forEach((input) => {
      const { file } = input.dataset;
      const part = normalize(input.value);
      if (file.includes("/")) return;  // PRT-09, LIB-14: never renamed, may share a part name
      if (!part) {
        if (state.data.counted.includes(file)) missing += 1;
        return;
      }
      const base = fileNamePart(part);
      if (!base) { problems.set(file, `“${part}” for ${file} does not give a usable file name.`); return; }
      const key = `${base.toLowerCase()}\u0000${extension(file)}`;
      seen.set(key, [...(seen.get(key) || []), file]);
    });
    seen.forEach((files) => {
      if (files.length < 2) return;
      files.forEach((file) => {
        const others = files.filter((f) => f !== file).join(", ");
        problems.set(file, `The part name of ${file} is already used by ${others} (same part name and file type).`);
      });
    });
    showProblems(state, problems);
    if (!state.data.counted.length) return;  // the note does not depend on the part names
    const files = missing === 1 ? "1 CAD or printable file has" : `${missing} CAD or printable files have`;
    state.panel.querySelector(".naming-note").textContent = missing
      ? `${files} no part name yet. Renaming the ${noun} names files by part name only when all have one.`
      : `Every CAD and printable file has a part name, so renaming the ${noun} will use the pattern “${title} - part name”.`;
  }

  panelEvents({ triggers: ".edit-parts", current: () => editing, open: startEditing, close: stopEditing, save: saveNames });

  window.addEventListener("beforeunload", (event) => {  // DET-13
    if (!editing || !editing.changed()) return;
    event.preventDefault();
    event.returnValue = "";
  });

  // --- deleting (FED-07 to FED-09) ---------------------------------------------------------------------------

  async function deleteFile(button) {
    if (!await window.threedbutler.ask(button.dataset.question, "Delete") || busy) return;  // the focus is on the button again
    busy = true;
    const answer = await request("delete-file", new URLSearchParams({ name: button.value }));
    if (answer.next) { location.assign(answer.next); return; }  // GRP-26: the group is gone
    await refresh();
    busy = false;
    const files = list();  // Tab goes on from here
    files.tabIndex = -1;
    files.focus({ preventScroll: true });
    if (answer.error) window.threedbutler.tell(answer.error);
  }

  // --- adding (FED-11) ---------------------------------------------------------------------------------------

  async function addFiles(input) {
    if (busy) return;
    busy = true;
    const body = new FormData();
    [...input.files].forEach((file) => body.append("files", file));
    input.value = "";
    list().setAttribute("aria-busy", "true");
    const answer = await request("files", body, "The files could not be added: 3D Butler did not answer.");
    if (answer.error) {
      list().removeAttribute("aria-busy");
      window.threedbutler.tell(answer.error);
    } else {
      await refresh();
      const messages = answer.left_out.map((text) => element("p", { class: "warning", role: "status" }, text));
      list().querySelector(".files-header").after(...messages);
      list().querySelector(".add-files").focus({ preventScroll: true });
    }
    busy = false;
  }

  details.addEventListener("change", (event) => {
    if (event.target.matches(".files-tools input[type=file]") && event.target.files.length) addFiles(event.target);
  });

  details.addEventListener("click", (event) => {
    const button = event.target.closest(".delete-file, .add-files");
    if (!button || busy) return;
    if (button.matches(".delete-file")) deleteFile(button);
    else button.parentElement.querySelector("input[type=file]").click();
  });
})();
