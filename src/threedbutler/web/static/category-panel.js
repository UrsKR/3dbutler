/*
 * SPEC-048 DEP-14 to DEP-16, DEP-19: change a category path in a panel: a field with the whole path, the
 * existing paths as suggestions (DEP-06), a line that says in a word what saving will do or, in red, why it would
 * be refused, and "Save" and "Cancel". Enter saves; Escape and "Cancel" close without saving and return the focus to
 * the button that opened the panel. A click outside closes it only while nothing was changed (INE-33, Q-441). The
 * server checks again when saving.
 *
 * Three places open it:
 *  - the pen icon in the result heading renames or moves the selected level (DEP-14); the overview then shows
 *    the level at its new place;
 *  - the category on a model's or a group's details page moves it (DEP-16, SPEC-062 TRL-05); the page is then
 *    shown again;
 *  - the category on a card or list row of the overview moves the model or group (DEP-19); the card then shows
 *    its new path and stays until the overview is reloaded or filtered again (Q-306, as SPEC-051 KWO-05).
 * Without this script the categories stay plain text (as KWO-06).
 */
(function () {
  "use strict";

  const TRIGGERS = ".rename-category, .category-path-button, .category-button";
  const FIRST = "Save or cancel your changes first.";
  let open = null;  // {button, panel, input, status, save, timer, asked, problem, saving, stored, waiting}

  function addHint() {
    const hint = document.createElement("span");
    hint.className = "add-hint";
    hint.textContent = "Add category";  // Q-308: shown on hover or focus
    return hint;
  }

  function showOnButton(button, path) {
    button.dataset.path = path;
    button.replaceChildren(path || addHint());
  }

  function buttonFor(place, className) {
    place.dataset.ready = "true";
    const button = document.createElement("button");
    button.type = "button";
    button.className = className;
    button.dataset.editCategory = place.dataset.editCategory;
    button.dataset.describe = place.dataset.describe;
    button.setAttribute("aria-label", `Change category of ${place.dataset.title}`);
    button.setAttribute("aria-haspopup", "dialog");
    button.setAttribute("aria-expanded", "false");
    return button;
  }

  function setUp(root) {
    root.querySelectorAll(".card-category[data-edit-category]:not([data-ready])").forEach((cell) => {  // DEP-19
      const button = buttonFor(cell, "category-button");
      const path = cell.textContent.trim();
      cell.replaceChildren(button);
      showOnButton(button, path);
    });
    root.querySelectorAll(".category-path[data-edit-category]:not([data-ready])").forEach((place) => {  // TRL-05
      const button = buttonFor(place, "category-path-button");
      button.title = "Change category";
      showOnButton(button, place.dataset.path);
      place.replaceChildren(button);
    });
  }

  function show(state, text, problem, warning) {
    state.problem = Boolean(problem);
    state.status.textContent = problem || text || "";
    state.status.classList.toggle("path-error", state.problem || Boolean(warning));  // TRL-11: red, but can be saved
    state.save.disabled = state.problem;
  }

  function describeQuery(state) {
    const { button } = state;
    const which = button.dataset.level ? `level=${encodeURIComponent(button.dataset.level)}` : button.dataset.describe;
    return `path=${encodeURIComponent(state.input.value)}&${which}`;
  }

  async function ask(state) {
    const number = ++state.asked;
    try {
      const response = await fetch(`/categories/describe?${describeQuery(state)}`);
      const data = await response.json();
      if (number !== state.asked || open !== state) return;  // an answer to an older text
      show(state, state.waiting ? FIRST : data.text, data.error, state.waiting || data.warning);
    } catch {
      if (open === state) show(state, "", null);  // no answer: the server checks when saving
    }
  }

  async function save(state) {
    if (state.problem || state.saving) return;
    state.saving = true;
    state.save.disabled = true;
    const { button } = state;
    const level = button.dataset.level;
    const body = new URLSearchParams({ new_path: state.input.value });
    if (level) body.set("cat", level);
    try {
      const response = await fetch(level ? "/categories/rename" : button.dataset.editCategory, { method: "POST", body });
      const data = await response.json().catch(() => ({}));
      if (response.ok) {
        if (button.classList.contains("category-button")) {  // DEP-19: the card stays and shows its new path
          showOnButton(button, data.path);
          close(true);
        } else {
          window.location.assign(data.url);
        }
        return;
      }
      if (open === state) show(state, "", data.error || "The change could not be saved.");
    } catch {
      if (open === state) show(state, "", "The change could not be saved: 3D Butler did not answer.");
    }
    state.saving = false;
    if (open === state) state.save.disabled = state.problem;
  }

  function close(returnFocus) {
    if (!open) return;
    const state = open;
    open = null;
    clearTimeout(state.timer);
    state.panel.remove();
    state.button.setAttribute("aria-expanded", "false");
    if (returnFocus) state.button.focus();
  }

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text) node.textContent = text;
    return node;
  }

  function place(button, panel) {  // an overlay below what opened it, as the keyword panel (user, 2026-12-23)
    if (button.dataset.level) {
      button.closest(".result-count").append(panel);  // DEP-14: below the result heading
    } else if (button.classList.contains("category-button")) {
      button.parentElement.append(panel);  // DEP-19: at the card
    } else {
      button.closest(".category-path").append(panel);  // DEP-16, TRL-05: below the category
    }
  }

  function openPanel(button) {
    close(false);
    const panel = element("div", "category-panel");
    panel.setAttribute("role", "dialog");
    panel.setAttribute("aria-label", button.getAttribute("aria-label"));
    const label = element("label", "", "Path");
    label.htmlFor = "category-panel-path";
    const input = element("input");
    input.id = "category-panel-path";
    input.type = "text";
    input.value = button.dataset.path || "";
    input.autocomplete = "off";
    input.placeholder = "Empty for Uncategorized";
    input.setAttribute("list", "category-paths");
    input.setAttribute("aria-describedby", "category-panel-status");
    const status = element("p", "panel-status");
    status.id = "category-panel-status";
    status.setAttribute("role", "status");
    const buttons = element("div", "buttons");
    const saveButton = element("button", "primary", "Save");
    saveButton.type = "button";
    const cancel = element("button", "cancel", "Cancel");
    cancel.type = "button";
    cancel.dataset.cancel = "";
    buttons.append(cancel, saveButton);
    window.threedbutler.showKeys(buttons);
    panel.append(label, input, status, buttons);
    place(button, panel);
    button.setAttribute("aria-expanded", "true");
    const state = { button, panel, input, status, save: saveButton, timer: null, asked: 0, problem: false,
                    saving: false, stored: input.value, waiting: false };
    open = state;
    input.focus();
    input.select();
    ask(state);
  }

  // Before every other handler: with a changed path, a click outside starts nothing else, except a link (INE-33).
  document.addEventListener("click", (event) => {
    if (!open || open.input.value === open.stored || open.panel.contains(event.target)) return;
    if (event.target.closest("dialog, a[href]:not([data-dialog])")) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    open.waiting = true;
    open.status.textContent = FIRST;
    open.status.classList.add("path-error");
    open.input.focus();
  }, true);

  document.addEventListener("click", (event) => {
    const button = event.target.closest(TRIGGERS);
    if (button) {
      if (open && open.button === button) close(true);
      else openPanel(button);
      return;
    }
    if (!open) return;
    if (event.target.closest(".category-panel .cancel")) { close(true); return; }
    if (event.target.closest(".category-panel .primary")) { save(open); return; }
    if (!open.panel.contains(event.target)) close(false);
  });

  document.addEventListener("keydown", (event) => {
    if (!open) return;
    if (event.key === "Escape") { event.preventDefault(); close(true); return; }
    if (event.key === "Enter" && (event.target === open.input || event.metaKey || event.ctrlKey)) {  // SPEC-061 DLG-09
      event.preventDefault();
      save(open);
    }
  });

  document.addEventListener("input", (event) => {
    if (!open || event.target !== open.input) return;
    const state = open;
    clearTimeout(state.timer);
    state.waiting = false;
    state.save.disabled = true;  // until the line says what saving will do
    state.timer = setTimeout(() => ask(state), 200);
  });

  setUp(document);
  document.body.addEventListener("htmx:afterSwap", () => {  // filters replace the results and the panel
    if (open && !document.contains(open.panel)) open = null;
    setUp(document);
  });
})();
