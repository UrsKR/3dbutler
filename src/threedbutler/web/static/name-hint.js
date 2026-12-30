/*
 * "Add model" and "Add folder / archive" (DLG-33): below the title, a hint if the new folder gets another name, e.g.
 * because the name is taken. It follows title, category and answer, and listens on the document, because the forms come
 * and go with their dialogs. threedbutler.nameHint(form) is for code that sets the title itself.
 */
(function () {
  "use strict";

  let timer = null;
  let asked = 0;

  async function update(form) {
    const number = ++asked;
    const data = new FormData(form);
    const wanted = new URLSearchParams();
    ["title", "category", "answer", "group"].forEach((name) => { if (data.has(name)) wanted.set(name, data.get(name)); });
    let text = "";
    if (!form.querySelector("input[name=answer]") || data.get("answer")) {  // else it depends on the answer
      try {
        text = (await (await fetch(`/models/folder-name?${wanted}`)).json()).hint;
      } catch { /* no answer: no hint */ }
    }
    if (number === asked) form.querySelector("[data-name-hint]").textContent = text;  // else for an older text
  }

  function nameHint(form) {
    if (!form || !form.querySelector("[data-name-hint]")) return;
    clearTimeout(timer);
    timer = setTimeout(() => update(form), 200);
  }

  window.threedbutler = Object.assign(window.threedbutler || {}, { nameHint });
  document.addEventListener("input", (event) => nameHint(event.target.form));
})();
