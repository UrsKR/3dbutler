/*
 * "New model" (SPEC-061 DLG-21, DLG-25), as a dialog and as a page: the first model file proposes the title until the
 * user types one, and files can be dropped on the form. Everything listens on the document, because the form comes and
 * goes with its dialog.
 */
(function () {
  "use strict";

  const SHOWN = 10;  // names of chosen files
  let proposal = null;  // the title proposed last

  const form = () => document.querySelector("form[data-new-model]");
  const area = () => form() && (form().closest("dialog") || form().closest("section"));

  document.addEventListener("input", (event) => {
    if (event.target.matches("form[data-new-model] #title")) proposal = null;  // typed by the user
  });

  document.addEventListener("change", (event) => {
    const input = event.target;
    if (!input.matches("form[data-new-model] input[type=file]")) return;
    const names = [...input.files].map((file) => file.name);
    const more = names.length - SHOWN;
    input.form.querySelector("[data-chosen-files]").textContent =  // the browser itself names a single file only
      names.length < 2 ? "" : names.slice(0, SHOWN).join(", ") + (more > 0 ? ` and ${more} more` : "");
    input.form.querySelector("[data-drop-problem]").textContent = "";
    const endings = input.form.dataset.newModel.split(" ");
    const model = names.find((name) => endings.some((ending) => name.toLowerCase().endsWith(ending)));
    const title = input.form.elements.title;
    if (model && (!title.value || title.value === proposal)) {
      proposal = model.replace(/\.[^.]+$/, "");
      title.value = proposal;
    }
  });

  const withFiles = (event) => Boolean(form()) && event.dataTransfer && event.dataTransfer.types.includes("Files");

  function over(event) {  // by position: beside a dialog, the browser reports the dialog itself
    const box = area().getBoundingClientRect();
    return event.clientX >= box.left && event.clientX <= box.right && event.clientY >= box.top
      && event.clientY <= box.bottom && area().getAttribute("aria-busy") !== "true";
  }

  function mark(on) {
    if (area()) area().classList.toggle("drop-target", on);
  }

  ["dragenter", "dragover"].forEach((name) => document.addEventListener(name, (event) => {
    if (!withFiles(event)) return;
    event.preventDefault();  // elsewhere too: the browser would open the file and leave the page
    event.dataTransfer.dropEffect = over(event) ? "copy" : "none";
    mark(over(event));
  }));

  document.addEventListener("dragleave", (event) => { if (!event.relatedTarget) mark(false); });  // out of the window

  document.addEventListener("drop", (event) => {
    if (!withFiles(event)) return;
    event.preventDefault();
    mark(false);
    if (!over(event)) return;
    const entries = [...event.dataTransfer.items].map((item) => item.webkitGetAsEntry && item.webkitGetAsEntry());
    if (entries.some((entry) => entry && entry.isDirectory)) {
      form().querySelector("[data-drop-problem]").textContent =
        "A folder cannot be added here. To take over a whole folder, use \u201cImport folder\u201d.";
      return;
    }
    if (!event.dataTransfer.files.length) return;
    const input = form().elements.files;
    input.files = event.dataTransfer.files;
    input.dispatchEvent(new Event("change", { bubbles: true }));
  });
})();
