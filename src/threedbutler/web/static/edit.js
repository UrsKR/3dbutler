/*
 * "Edit files", as a dialog (page-dialog.js) or as a page: part names and files (SPEC-063 INE-09, INE-17 to INE-19).
 * All handlers are on the document, since the dialog comes and goes after this script has run.
 * DET-13: the page warns before it is left with changed part names; browsers show their own wording. In the dialog, the
 * first Escape says that something was changed, the second one discards it; messages appear next to the buttons.
 * "Add files" opens the file dialog of the system; confirming it adds the files (INE-26).
 * Deleting a file asks in its row. Without JavaScript it is deleted without a question; the server repeats every check.
 * SPEC-027 PRT-08, PRT-09 (D-3, D-4): while part names are typed, the rule-0 note
 * and duplicate marks follow the input. The server repeats every check on saving;
 * the wording matches threedbutler.parts.
 */
(function () {
  "use strict";

  const FORM = "form[data-unsaved-warning]";
  let asking = null;  // {row, question, button, save}
  let saving = false;  // the page is left by saving

  function currentForm() {
    const dialog = [...document.querySelectorAll("dialog[open]")].pop();
    return (dialog || document).querySelector(dialog ? FORM : `main ${FORM}`);
  }

  function changed(form) {
    if ("dirty" in form.dataset) return true;  // shown again after a refusal
    return [...form.elements].some((e) => (e.matches("select")
      ? [...e.options].some((o) => o.selected !== o.defaultSelected)
      : e.matches("input:not([type=hidden])") && e.value !== e.defaultValue));
  }

  function say(form, text) {
    form.querySelector(".form-status").textContent = text;
  }

  // Tidying, moving and deleting leave the form; what was typed is saved first (SPEC-029 D-1, SPEC-034 D-2).
  function refused(event) {
    const form = currentForm();
    if (!form || !changed(form)) return false;
    event.preventDefault();
    event.stopImmediatePropagation();
    say(form, "Save or cancel your changes first.");
    return true;
  }

  function stopAsking() {
    const { row, question, button, save } = asking;
    asking = null;
    question.remove();
    row.hidden = false;
    if (save) save.disabled = false;
    button.focus();
  }

  function ask(button) {  // INE-18
    if (asking && asking.question.isConnected) stopAsking();
    const row = button.closest("tr");
    const question = document.createElement("tr");
    question.className = "question";
    question.setAttribute("aria-label", button.getAttribute("aria-label"));
    const cell = document.createElement("td");
    cell.colSpan = row.cells.length;
    const text = document.createElement("span");
    text.textContent = button.dataset.question;
    const cancel = document.createElement("button");
    cancel.type = "button";
    cancel.textContent = "Cancel";
    cancel.addEventListener("click", stopAsking);
    const confirm = document.createElement("button");
    confirm.type = "button";
    confirm.className = "primary danger";
    confirm.textContent = "Delete";
    confirm.addEventListener("click", () => {
      confirm.disabled = true;
      button.form.requestSubmit(button);
    });
    const answers = document.createElement("div");  // INE-27: together on one line
    answers.append(cancel, confirm);
    cell.append(text, answers);
    question.append(cell);
    row.after(question);
    row.hidden = true;
    const save = currentForm().querySelector(".decide button.primary");
    if (save) save.disabled = true;
    asking = { row, question, button, save };
    cancel.focus();
  }

  document.addEventListener("click", (event) => {
    const button = event.target.closest("button[data-question]");
    const add = event.target.closest("button[data-add-files]");
    if (!button && !add && !event.target.closest("a[data-needs-saved]")) return;
    if (refused(event)) return;
    if (add) add.form.elements.files.click();
    if (!button) return;
    event.preventDefault();
    ask(button);
  }, true);

  document.addEventListener("change", (event) => {  // INE-26
    const input = event.target;
    if (!input.matches(".file-tools input[type=file]") || !input.files.length) return;
    input.form.requestSubmit();
    if (input.closest("dialog")) input.value = "";  // sent already; the same file can be chosen again
  });

  document.addEventListener("input", (event) => {
    const form = event.target.closest(FORM);
    if (!form) return;
    say(form, "");
    delete form.dataset.warned;
    const parts = event.target.closest("fieldset.part-names");
    if (parts) checkPartNames(parts);
  });

  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape" || event.isComposing) return;
    const form = currentForm();
    if (!form) return;
    if (asking && form.contains(asking.question)) {
      stopAsking();
    } else if (form.closest("dialog") && changed(form) && !("warned" in form.dataset)) {  // INE-19
      form.dataset.warned = "";
      say(form, "Part names were changed. Press Esc again to discard them.");
    } else {
      return;
    }
    event.preventDefault();
    event.stopImmediatePropagation();
  }, true);

  document.addEventListener("submit", (event) => {
    if (event.target.matches(`main ${FORM}`)) saving = true;
  });

  window.addEventListener("beforeunload", (event) => {
    const form = document.querySelector(FORM);
    if (saving || !form || !changed(form)) return;
    event.preventDefault();
    event.returnValue = "";
  });

  function checkPartNames(fieldset) {
    const rows = Array.from(fieldset.querySelectorAll("tr[data-file]"));
    const note = fieldset.querySelector(".rule-zero");
    const title = fieldset.dataset.title;
    const noun = fieldset.dataset.noun || "model"; // SPEC-014 GRP-16: "group" on a group's page "Edit files"
    const normalize = (text) => text.replace(/\s+/g, " ").trim();
    // LIB-05 naming rule, as in threedbutler.naming.sanitize_name.
    const fileNamePart = (text) => text.replace(/[\/\\:*?"<>|\x00-\x1f\x7f]/g, "-").replace(/^[ .]+|[ .]+$/g, "");
    const extension = (name) => { const dot = name.lastIndexOf("."); return dot > 0 ? name.slice(dot).toLowerCase() : ""; };

    const problems = new Map();
    const seen = new Map();
    let missing = 0, total = 0;
    rows.forEach((row) => {
      const file = row.dataset.file;
      const part = normalize(row.querySelector('input[name="part_name"]').value);
      if (file.includes("/")) return; // SPEC-059 SUB-04, SUB-06: never renamed, may share a part name
      if (row.dataset.category === "cad" || row.dataset.category === "printable") {
        total += 1;
        if (!part) missing += 1;
      }
      if (!part) return;
      const base = fileNamePart(part);
      if (!base) { problems.set(file, "“" + part + "” for " + file + " does not give a usable file name."); return; }
      const key = base.toLowerCase() + "\u0000" + extension(file);
      if (!seen.has(key)) seen.set(key, []);
      seen.get(key).push(file);
    });
    seen.forEach((files) => {
      if (files.length < 2) return;
      files.forEach((file) => {
        const others = files.filter((f) => f !== file).join(", ");
        problems.set(file, "The part name of " + file + " is already used by " + others + " (same part name and file type).");
      });
    });
    rows.forEach((row) => {
      const input = row.querySelector('input[name="part_name"]');
      const message = row.querySelector(".part-error");
      const problem = problems.get(row.dataset.file);
      if (problem) input.setAttribute("aria-invalid", "true"); else input.removeAttribute("aria-invalid");
      message.textContent = problem || "";
    });
    if (note) {
      if (missing === 0) {
        note.textContent = "Every CAD and printable file has a part name, so renaming the " + noun + " " +
          "will use the pattern “" + title + " - part name”.";
      } else {
        const files = missing === 1 ? "1 CAD or printable file has" : missing + " CAD or printable files have";
        note.textContent = files + " no part name yet. Renaming the " + noun + " names files by part name only when all have one.";
      }
    }
  }
})();
