/*
 * The same keys everywhere (SPEC-061 DLG-05 to DLG-09): Cmd+Enter on macOS, Ctrl+Enter elsewhere, presses the main
 * button (class "primary") of the topmost dialog, or of a page marked with data-keys; Escape presses what is marked
 * with data-cancel. Dialogs get Escape from the browser, always for the topmost one only.
 * threedbutler.showKeys(container) writes the keys on the buttons; code that builds a dialog calls it.
 */
(function () {
  "use strict";

  const mac = /^(Mac|iPhone|iPad)/.test(navigator.platform);

  function mark(button, text, spoken) {
    if (!button || button.querySelector("kbd")) return;
    const key = document.createElement("kbd");
    key.textContent = text;
    key.setAttribute("aria-hidden", "true");  // not part of the name: aria-keyshortcuts says it
    button.append(key);
    button.setAttribute("aria-keyshortcuts", spoken);
  }

  function showKeys(container) {
    mark(container.querySelector("[data-cancel]"), "Esc", "Escape");  // first: the only button of a notice is both
    mark(container.querySelector("button.primary"), mac ? "⌘↩" : "Ctrl+Enter", mac ? "Meta+Enter" : "Control+Enter");
  }

  window.threedbutler = Object.assign(window.threedbutler || {}, { showKeys });

  const topDialog = () => [...document.querySelectorAll("dialog[open]")].pop();
  const page = () => document.querySelector("main [data-keys]");

  document.addEventListener("keydown", (event) => {
    if (event.key !== "Enter" || !(mac ? event.metaKey : event.ctrlKey) || event.isComposing) return;
    const dialog = topDialog();
    if (!dialog && document.querySelector(".category-panel, .keyword-panel")) return;  // they do it themselves
    const scope = dialog || page();
    if (!scope) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    const button = scope.querySelector("button.primary");
    if (button && !event.repeat && button.getClientRects().length) button.click();  // nothing if it is disabled
  }, true);

  window.addEventListener("keydown", (event) => {  // last: menus and panels come first
    if (event.key !== "Escape" || event.defaultPrevented || event.isComposing || topDialog()) return;
    const cancel = page() && page().querySelector("[data-cancel]");
    if (cancel && document.activeElement.matches("input[list]")) {  // it may have closed the suggestions (DLG-06)
      event.preventDefault();
      document.activeElement.blur();
      return;
    }
    if (cancel) { event.preventDefault(); cancel.click(); }
  });

  document.querySelectorAll("main [data-keys]").forEach(showKeys);
})();
