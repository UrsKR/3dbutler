/*
 * SPEC-048 DEP-14, DEP-15: rename or move the selected category level in a panel below the result heading.
 * The pen icon opens a field with the level's whole path, the existing paths as suggestions (DEP-06), a line
 * that says in a word what saving will do or, in red, why it would be refused, and "Save" and "Cancel".
 * Enter saves; Escape, "Cancel" and a click outside close without saving and return the focus to the pen icon.
 * The server checks again when saving; the overview then shows the level at its new place.
 */
(function () {
  "use strict";

  let open = null;  // {button, panel, input, status, save, level, timer, asked, problem}

  function show(state, text, problem) {
    state.problem = Boolean(problem);
    state.status.textContent = problem || text || "";
    state.status.classList.toggle("path-error", state.problem);
    state.save.disabled = state.problem;
  }

  async function ask(state) {
    const number = ++state.asked;
    const query = `path=${encodeURIComponent(state.input.value)}&level=${encodeURIComponent(state.level)}`;
    try {
      const response = await fetch(`/categories/describe?${query}`);
      const data = await response.json();
      if (number !== state.asked || open !== state) return;  // an answer to an older text
      show(state, data.text, data.error);
    } catch {
      if (open === state) show(state, "", null);  // no answer: the server checks when saving
    }
  }

  async function save(state) {
    if (state.problem || state.saving) return;
    state.saving = true;
    state.save.disabled = true;
    const body = new URLSearchParams({ cat: state.level, new_path: state.input.value });
    try {
      const response = await fetch("/categories/rename", { method: "POST", body });
      const data = await response.json().catch(() => ({}));
      if (response.ok && data.url) { window.location.assign(data.url); return; }
      if (open === state) show(state, "", data.error || "The level could not be changed.");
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
    input.value = button.dataset.path;
    input.autocomplete = "off";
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
    buttons.append(saveButton, cancel);
    panel.append(label, input, status, buttons);
    button.closest(".result-bar").after(panel);
    button.setAttribute("aria-expanded", "true");
    const state = { button, panel, input, status, save: saveButton, level: button.dataset.level,
                    timer: null, asked: 0, problem: false, saving: false };
    open = state;
    input.focus();
    input.select();
    ask(state);
  }

  document.addEventListener("click", (event) => {
    const button = event.target.closest(".rename-category");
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
    if (event.target === open.input && event.key === "Enter") {
      event.preventDefault();
      save(open);
    }
  });

  document.addEventListener("input", (event) => {
    if (!open || event.target !== open.input) return;
    const state = open;
    clearTimeout(state.timer);
    state.save.disabled = true;  // until the line says what saving will do
    state.timer = setTimeout(() => ask(state), 200);
  });

  document.body.addEventListener("htmx:afterSwap", () => {  // filters replace the results and the panel
    if (open && !document.contains(open.panel)) open = null;
  });
})();
