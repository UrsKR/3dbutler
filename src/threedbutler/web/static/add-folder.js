/*
 * "Add folder / archive" (ADD-40), as a dialog and as a page: what is chosen in the folder browser is looked at at once.
 * While an archive is unpacked, the form says so (ADD-66).
 * It listens on the document, because the form comes and goes with its dialog.
 */
(function () {
  "use strict";

  function unpacking(form, path) {
    const archive = /\.zip["']?\s*$/i.test(path);
    form.querySelector("[data-unpacking]").textContent = archive ? "Unpacking the archive ..." : "";
  }

  document.addEventListener("submit", (event) => {
    const form = event.target;
    if (form.matches("[data-add-folder]") && form.method === "get") unpacking(form, form.elements.path.value);
  });

  document.addEventListener("picked", (event) => {
    const form = event.target.form;
    if (!form || !form.matches("[data-add-folder]")) return;
    const wanted = new URLSearchParams({ path: event.target.value });
    if (form.elements.group) wanted.set("group", form.elements.group.value);
    unpacking(form, event.target.value);
    window.threedbutler.goTo(`/models/import-folder?${wanted}`);  // starts over with the proposals for this folder
  });
})();
