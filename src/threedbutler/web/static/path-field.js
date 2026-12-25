// SPEC-048 DEP-13: below a category path field, say while typing what saving will use and create; a path that
// would be refused shows the reason and disables the form's main button. The server checks again when saving.
// It listens on the document, because a field can come with a dialog (SPEC-061 DLG-20).
(function () {
  "use strict";
  const timers = new WeakMap();

  function update(field) {
    const button = field.form && field.form.querySelector("button[type=submit].primary");
    const status = document.getElementById(field.getAttribute("aria-describedby"));
    if (button && status) button.disabled = status.classList.contains("path-error") && !field.disabled;
  }

  async function ask(field) {
    const text = field.value;
    const status = document.getElementById(field.getAttribute("aria-describedby"));
    if (!status) return;
    try {
      const response = await fetch(`/categories/describe?path=${encodeURIComponent(text)}`);
      const data = await response.json();
      if (text !== field.value) return;  // an answer to an older text
      status.textContent = data.error || data.text;
      status.classList.toggle("path-error", Boolean(data.error));
    } catch {
      status.classList.remove("path-error");  // no answer: the server checks when saving
    }
    update(field);
  }

  document.addEventListener("input", (event) => {
    const field = event.target;
    if (!field.matches("input[data-path-field]")) return;
    clearTimeout(timers.get(field));
    timers.set(field, setTimeout(() => ask(field), 200));
  });

  document.addEventListener("change", (event) => {
    if (!event.target.matches("select[data-group-choice]")) return;
    setTimeout(() => event.target.form.querySelectorAll("input[data-path-field]").forEach(update));  // after group-choice.js
  });

  const pathFields = (container) => container.querySelectorAll("input[data-path-field]").forEach(update);
  window.threedbutler = Object.assign(window.threedbutler || {}, { pathFields });  // for code that builds a dialog
  pathFields(document);
})();
