/*
 * "Add folder" (SPEC-061 DLG-30, DLG-33), as a dialog and as a page: a folder chosen in the folder browser is looked at
 * at once, and "Will be created" follows title, category and answer. Everything listens on the document, because the
 * form comes and goes with its dialog.
 */
(function () {
  "use strict";

  let timer = null;
  let asked = 0;

  document.addEventListener("picked", (event) => {
    const form = event.target.form;
    if (!form || !form.matches("[data-add-folder]")) return;
    const wanted = new URLSearchParams({ path: event.target.value });
    if (form.elements.group) wanted.set("group", form.elements.group.value);
    window.threedbutler.goTo(`/models/import-folder?${wanted}`);  // starts over with the proposals for this folder
  });

  async function update(form) {
    const shown = form.querySelector("[data-target-shown]");
    const data = new FormData(form);
    const question = form.querySelector("input[name=answer]");
    const number = ++asked;
    if (question && !data.get("answer")) { shown.hidden = true; return; }
    const wanted = new URLSearchParams();
    ["title", "category", "answer", "group"].forEach((name) => { if (data.has(name)) wanted.set(name, data.get(name)); });
    try {
      const answer = await (await fetch(`/models/import-folder/target?${wanted}`)).json();
      if (number !== asked) return;  // an answer to an older text
      shown.hidden = Boolean(answer.error);  // the reason stands at the field, or is given when adding
      shown.querySelector("[data-import-target]").textContent = answer.target;
    } catch { /* no answer: the server decides when adding */ }
  }

  document.addEventListener("input", (event) => {
    const form = event.target.form;
    if (!form || !form.matches("[data-add-folder]") || !form.querySelector("[data-target-shown]")) return;
    clearTimeout(timer);
    timer = setTimeout(() => update(form), 200);
  });
})();
