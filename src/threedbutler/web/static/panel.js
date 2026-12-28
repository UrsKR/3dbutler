/*
 * What the scripts share that build panels and dialogs, as part of window.threedbutler. Loaded before them.
 *  - element(tag, attributes, text): a new element; attributes that are undefined are left out;
 *  - panelButton(className, label): a button that opens a panel; label is its name for screen readers;
 *  - editPanel(name, button, caption, attributes, rows): the panel to edit one text, with "Save" and "Cancel"
 *    (DEP-14, INE-05), not yet on the page: {button, panel, input, status, save};
 *  - removePanel(state, returnFocus): takes a panel off the page; the focus may return to its button;
 *  - sayProblem(status, text): a problem in red in the line of a panel, or nothing;
 *  - CHANGED, NOT_SAVED: what every panel says.
 */
(function () {
  "use strict";

  const CHANGED = "Save or cancel your changes first.";
  const NOT_SAVED = "The change could not be saved: 3D Butler did not answer.";

  function element(tag, attributes, text) {
    const node = document.createElement(tag);
    Object.entries(attributes || {}).forEach(([name, value]) => {
      if (value !== undefined) node.setAttribute(name, value);
    });
    if (text !== undefined) node.textContent = text;
    return node;
  }

  /** ICO-01: an icon that base.html offers. */
  function icon(name) {
    return document.getElementById("icons").content.querySelector(`[data-icon="${name}"]`).cloneNode(true);
  }

  function panelButton(className, label) {
    return element("button", { type: "button", class: className, "aria-label": label, "aria-haspopup": "dialog",
                               "aria-expanded": "false" });
  }

  function editPanel(name, button, caption, attributes, rows) {
    const panel = element("div", { class: name, role: "dialog", "aria-label": button.getAttribute("aria-label") });
    const id = `${name}-value`;
    const kind = rows ? { rows } : { type: "text" };
    const input = element(rows ? "textarea" : "input",
                          { id, autocomplete: "off", "aria-describedby": `${name}-status`, ...kind, ...attributes });
    const status = element("p", { class: "panel-status", id: `${name}-status`, role: "status" });
    const buttons = element("div", { class: "buttons" });
    const save = element("button", { type: "button", class: "primary" }, "Save");
    buttons.append(element("button", { type: "button", class: "cancel", "data-cancel": "" }, "Cancel"), save);
    window.threedbutler.showKeys(buttons);
    panel.append(element("label", { for: id }, caption), input, status, buttons);
    return { button, panel, input, status, save };
  }

  function removePanel(state, returnFocus) {
    state.panel.remove();
    state.button.setAttribute("aria-expanded", "false");
    if (returnFocus) state.button.focus();
  }

  function sayProblem(status, text) {
    status.textContent = text;
    status.classList.toggle("path-error", Boolean(text));
  }

  Object.assign(window.threedbutler, { element, icon, panelButton, editPanel, removePanel, sayProblem, CHANGED, NOT_SAVED });
})();
