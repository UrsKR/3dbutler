/*
 * The Keywords page (INE-25): a click on a keyword opens the panel for renaming in its row. If the name is refused, the
 * panel stays open with the reason (INE-34, Q-442); otherwise the new list is shown with what was done (KEY-11).
 */
(function () {
  "use strict";

  const { element, editPanel, removePanel, panelEvents, sayProblem, NOT_SAVED } = window.threedbutler;
  let open = null;  // {button, panel, input, status, save, stored, saving}

  function close(returnFocus) {
    const state = open;
    open = null;
    removePanel(state, returnFocus);
  }

  function openPanel(button) {
    const { name } = button.dataset;
    open = { ...editPanel("field-panel", button, "New name"), stored: name, saving: false };
    open.status.before(element("p", { class: "hint" }, "The name of another keyword merges the two."));  // KEY-07
    open.input.value = name;
    button.parentElement.append(open.panel);
    button.setAttribute("aria-expanded", "true");
    open.input.focus();
    open.input.select();
    open.panel.scrollIntoView({ block: "nearest" });
  }

  async function save(state) {
    if (state.saving) return;
    state.saving = true;
    let page;
    let refused;
    try {
      const body = new URLSearchParams({ old: state.stored, new: state.input.value });
      const response = await fetch("/keywords/rename", { method: "POST", body });
      page = new DOMParser().parseFromString(await response.text(), "text/html").querySelector(".manage-page");
      refused = response.status === 400;
    } catch {
      refused = true;
    }
    state.saving = false;
    if (refused) {
      if (open !== state) return;
      const reason = page && page.querySelector(".error");
      sayProblem(state.status, reason ? reason.textContent : NOT_SAVED);
      state.input.focus();
      return;
    }
    if (!page) { window.location.assign("/keywords"); return; }  // e.g. the library is gone
    open = null;
    document.querySelector(".manage-page").replaceWith(page);
    window.scrollTo(0, 0);  // the message is at the top
  }

  panelEvents({ triggers: ".rename-keyword", current: () => open, open: openPanel, close, save });
})();
