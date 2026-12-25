/*
 * DET-13: warn before leaving a form with unsaved changes. Submitting the form
 * (saving) never warns. Browsers show their own wording for this question.
 * KEY-04: keyword chips; Enter or a comma turns the typed text into chips.
 * SPEC-027 PRT-08, PRT-09 (D-3, D-4): while part names are typed, the rule-0 note
 * and duplicate marks follow the input. The server repeats every check on saving;
 * the wording matches threedbutler.parts.
 */
(function () {
  "use strict";

  document.querySelectorAll("form[data-unsaved-warning]").forEach((form) => {
    let dirty = form.dataset.dirty === "true";  // SPEC-001 D-1: input shown again with a rename preview
    const markDirty = () => { dirty = true; };
    form.addEventListener("input", markDirty);
    form.addEventListener("submit", () => { dirty = false; });
    // SPEC-029 D-1, SPEC-034 D-2: deleting and tidying leave the page; unsaved input is saved first.
    const saveFirst = (event) => {
      if (!dirty || !event.target.closest("[data-needs-saved]")) return;
      event.preventDefault();
      event.stopImmediatePropagation();
      window.threedbutler.tell("Save or cancel your changes first.");
    };
    document.addEventListener("submit", saveFirst, true);  // before the confirmation (confirm.js)
    document.addEventListener("click", (event) => { if (event.target.closest("a[data-needs-saved]")) saveFirst(event); }, true);
    window.addEventListener("beforeunload", (event) => {
      if (!dirty) return;
      event.preventDefault();
      event.returnValue = "";
    });

    const parts = form.querySelector("fieldset.part-names");
    if (parts) setUpPartNames(parts);

    const editor = form.querySelector(".keyword-editor");
    if (!editor) return;
    const list = editor.querySelector("ul.chips");
    const input = editor.querySelector('input[name="new_keywords"]');

    function existing() {
      return Array.from(list.querySelectorAll('input[name="keywords"]')).map((i) => i.value.toLowerCase());
    }

    function addChip(text) {
      const name = text.replace(/\s+/g, " ").trim();
      if (!name || existing().includes(name.toLowerCase())) return;
      const item = document.createElement("li");
      item.className = "chip keyword";
      const hidden = document.createElement("input");
      hidden.type = "hidden"; hidden.name = "keywords"; hidden.value = name;
      const remove = document.createElement("button");
      remove.type = "button"; remove.className = "chip-remove";
      remove.setAttribute("aria-label", "Remove " + name); remove.textContent = "×";
      item.append(hidden, document.createTextNode(name + " "), remove);
      list.append(item);
      markDirty();
    }

    function takeInput() {
      input.value.split(",").forEach(addChip);
      input.value = "";
    }

    input.addEventListener("keydown", (event) => {
      if (event.key === "Enter") { event.preventDefault(); takeInput(); }
    });
    input.addEventListener("input", () => {
      if (input.value.includes(",")) takeInput();
    });
    list.addEventListener("click", (event) => {
      const button = event.target.closest(".chip-remove");
      if (!button) return;
      button.closest("li").remove();
      markDirty();
    });
  });

  function setUpPartNames(fieldset) {
    const rows = Array.from(fieldset.querySelectorAll("tr[data-file]"));
    const note = fieldset.querySelector(".rule-zero");
    const title = fieldset.dataset.title;
    const noun = fieldset.dataset.noun || "model"; // SPEC-014 GRP-16: "group" on a group's edit page
    const normalize = (text) => text.replace(/\s+/g, " ").trim();
    // LIB-05 naming rule, as in threedbutler.naming.sanitize_name.
    const fileNamePart = (text) => text.replace(/[\/\\:*?"<>|\x00-\x1f\x7f]/g, "-").replace(/^[ .]+|[ .]+$/g, "");
    const extension = (name) => { const dot = name.lastIndexOf("."); return dot > 0 ? name.slice(dot).toLowerCase() : ""; };

    function update() {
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

    fieldset.addEventListener("input", update);
  }
})();
