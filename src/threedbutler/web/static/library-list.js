/*
 * "Add model from the library" (MEM-11, MEM-12), as a dialog and as a page: the list follows the search while typing, and
 * the main button needs a selected model. Everything listens on the document, because the form comes and goes with its
 * dialog.
 */
(function () {
  "use strict";

  let timer = null;
  let asked = 0;

  const part = (search, name) => search.parentElement.querySelector(name);

  function setButton(form) {
    form.querySelector("button.primary").disabled = !form.querySelector("input[type=radio]:checked");
  }

  async function update(search) {
    clearTimeout(timer);
    const number = ++asked;
    const text = search.elements.q.value;
    let list = null;
    try {
      const response = await fetch(`${search.getAttribute("action")}?${new URLSearchParams({ q: text })}`);
      const page = new DOMParser().parseFromString(await response.text(), "text/html");
      list = page.querySelector("[data-library-list]");
    } catch { /* no answer */ }
    if (number !== asked || !search.isConnected) return;  // for an older text
    if (!list) {
      list = document.createElement("div");
      list.dataset.libraryList = "";
      list.textContent = "The list could not be shown: 3D Butler did not answer.";
    }
    const form = part(search, "[data-library-choice]");
    const selected = form.querySelector("input[type=radio]:checked");
    form.elements.q.value = text;
    form.querySelector("[data-library-list]").replaceWith(document.adoptNode(list));
    const same = selected && [...form.querySelectorAll("input[type=radio]")].find((radio) => radio.value === selected.value);
    if (same) same.checked = true;
    setButton(form);
  }

  document.addEventListener("input", (event) => {
    const search = event.target.closest("[data-library-search]");
    if (!search) return;
    clearTimeout(timer);
    timer = setTimeout(() => update(search), 200);
  });

  document.addEventListener("submit", (event) => {  // Enter: before page-dialog.js, which would load the page anew
    if (!event.target.matches("[data-library-search]")) return;
    event.preventDefault();
    update(event.target);
  }, true);

  document.addEventListener("change", (event) => {
    const form = event.target.closest("[data-library-choice]");
    if (form) setButton(form);
  });
})();
