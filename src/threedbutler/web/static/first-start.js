/*
 * The first start (SET-29, SET-31): the first two screens as a modal dialog that stays until a folder is chosen. Without
 * JavaScript it is an open dialog in the page, and what is behind it is inert.
 */
(function () {
  "use strict";

  const dialog = document.querySelector("dialog.first-start");

  function show() {
    dialog.showModal();
    (dialog.querySelector("[autofocus]") || dialog).focus();  // DLG-10; on the first screen, no choice looks selected
  }

  window.threedbutler.showKeys(dialog);  // DLG-08
  dialog.close();
  show();
  dialog.addEventListener("keydown", (event) => {
    if (event.key === "Escape") event.preventDefault();
  });
  dialog.addEventListener("close", () => { if (!dialog.open) show(); });  // the browser may close it all the same
})();
