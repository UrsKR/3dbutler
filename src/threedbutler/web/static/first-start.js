/*
 * The first start (SET-29, SET-31): the welcome as a modal dialog that stays until a folder is chosen. Without
 * JavaScript it is an open dialog in the page, and what is behind it is inert.
 */
(function () {
  "use strict";

  const dialog = document.querySelector("dialog.first-start");
  // DLG-10: the first field; after a refusal the path
  const field = dialog.querySelector(dialog.querySelector("[role=alert]") ? "[autofocus]" : "input");

  function show() {
    dialog.showModal();
    field.focus();
  }

  window.threedbutler.showKeys(dialog);  // DLG-08
  dialog.close();
  show();
  dialog.addEventListener("keydown", (event) => {
    if (event.key === "Escape") event.preventDefault();
  });
  dialog.addEventListener("close", () => { if (!dialog.open) show(); });  // the browser may close it all the same
})();
