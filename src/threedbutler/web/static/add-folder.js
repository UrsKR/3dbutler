/*
 * "Add folder" (SPEC-061 DLG-30), as a dialog and as a page: a folder chosen in the folder browser is looked at at once.
 * It listens on the document, because the form comes and goes with its dialog.
 */
(function () {
  "use strict";

  document.addEventListener("picked", (event) => {
    const form = event.target.form;
    if (!form || !form.matches("[data-add-folder]")) return;
    const wanted = new URLSearchParams({ path: event.target.value });
    if (form.elements.group) wanted.set("group", form.elements.group.value);
    window.threedbutler.goTo(`/models/import-folder?${wanted}`);  // starts over with the proposals for this folder
  });
})();
