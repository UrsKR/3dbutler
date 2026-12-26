/*
 * SPEC-055: "What's new" as a modal dialog. Without JavaScript it stays an open dialog in the page.
 * Escape closes it the same way as the button, so it counts as seen (NEW-02).
 */
const dialog = document.querySelector("dialog.whats-new");
if (dialog && typeof dialog.showModal === "function") {
  const form = dialog.querySelector("form");
  dialog.close();
  window.threedbutler.showKeys(dialog);  // SPEC-061 DLG-08
  dialog.showModal();
  dialog.scrollTop = 0;  // the focus is on the button at the end (DLG-10)
  dialog.addEventListener("cancel", (event) => {
    event.preventDefault();
    form.requestSubmit();
  });
}
