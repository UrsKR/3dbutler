/*
 * The first start (SET-29, SET-31): the welcome as a modal dialog that stays until a folder is chosen. Without
 * JavaScript it is an open dialog in the page, and what is behind it is inert.
 */
(function () {
  "use strict";

  const dialog = document.querySelector("dialog.first-start");
  const field = dialog.querySelector("[autofocus]");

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
