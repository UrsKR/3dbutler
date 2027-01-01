/*
 * What the scripts share that build panels and dialogs, as part of window.threedbutler. Loaded before them.
 *  - element(tag, attributes, text): a new element; attributes that are undefined are left out;
 *  - panelButton(className, label): a button that opens a panel; label is its name for screen readers;
 *  - editPanel(name, button, caption, attributes, rows): the panel to edit one text, with "Save" and "Cancel"
 *    (DEP-14, INE-05), not yet on the page: {button, panel, input, status, save};
 *  - removePanel(state, returnFocus): takes a panel off the page; the focus may return to its button;
 *  - focusPlace(button, options): the focus returns to the place that was edited (INE-05); if its panel was opened with
 *    the mouse, the place is not marked until a key is pressed there (INE-35);
 *  - panelEvents({triggers, current, open, close, save, warned}): what clicks and keys do with a panel to edit one text
 *    (INE-05, INE-32, INE-33). triggers selects the places; current() is the open panel, as editPanel gives it, with
 *    the stored text, or with changed() if there are several fields; input is then the one that had the focus last; open(button), close(returnFocus) and save(state) do it; warned(state) is told that CHANGED is shown;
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
    if (returnFocus) focusPlace(state.button);
  }

  let withMouse = false;  // how the last panel was opened; a click made by a key has the detail 0
  document.addEventListener("click", (event) => {
    if (event.target.closest("[aria-haspopup=dialog], .edit-parts")) withMouse = event.detail > 0;
  }, true);

  function focusPlace(button, options) {
    button.focus(options);
    if (!withMouse) return;
    button.classList.add("unmarked");
    ["blur", "keydown"].forEach((name) => button.addEventListener(name, () => button.classList.remove("unmarked"), { once: true }));
  }

  function sayProblem(status, text) {
    status.textContent = text;
    status.classList.toggle("path-error", Boolean(text));
  }

  function panelEvents({ triggers, current, open, close, save, warned }) {
    const changed = (state) => (state.changed ? state.changed() : state.input.value !== state.stored);
    const finish = (state) => (changed(state) ? save(state) : close(true));  // nothing to save

    // Before every other handler: with a changed text, a click outside starts nothing else, except a link (INE-33).
    // The browser then asks (DET-13).
    document.addEventListener("click", (event) => {
      const state = current();
      if (!state || !changed(state) || state.panel.contains(event.target)) return;
      if (event.target.closest("dialog, a[href]:not([data-dialog])")) return;
      event.preventDefault();
      event.stopImmediatePropagation();
      sayProblem(state.status, CHANGED);
      state.input.focus();
      if (warned) warned(state);
    }, true);

    document.addEventListener("click", (event) => {
      if (event.target.closest("dialog")) return;  // over the panel
      const state = current();
      if (state && state.panel.contains(event.target)) {
        if (event.target.closest(".cancel")) close(true);
        else if (event.target.closest(".primary")) finish(state);
        return;
      }
      if (state && changed(state)) return;  // a link: the panel stays if the browser asks and the page is kept
      const button = event.target.closest(triggers);
      if (state) close(state.button === button);
      if (button && !(state && state.button === button)) open(button);
    });

    document.addEventListener("keydown", (event) => {
      const state = current();
      if (!state || event.isComposing || document.querySelector("dialog[open]")) return;
      if (event.key === "Escape") { event.preventDefault(); close(true); return; }
      const line = event.target === state.input && state.input.tagName === "INPUT";
      if (event.key === "Enter" && (line || event.metaKey || event.ctrlKey)) {
        event.preventDefault();
        finish(state);
      }
    });
  }

  Object.assign(window.threedbutler, { element, icon, panelButton, editPanel, removePanel, focusPlace, panelEvents, sayProblem, CHANGED, NOT_SAVED });
})();
