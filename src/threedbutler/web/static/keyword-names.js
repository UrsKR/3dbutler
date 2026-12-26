/*
 * The Keywords page (SPEC-063 INE-25): a click on a keyword opens the panel "Rename" in its row, a form of the page.
 * Enter, Cmd+Enter or Ctrl+Enter saves, Escape closes; a click outside closes it only while nothing was changed.
 * If the name is refused, the panel stays open with the reason (INE-34, Q-442); otherwise the new list is shown.
 */
(function () {
  "use strict";

  let open = null;  // {button, form, input}
  const changed = () => open.input.value !== open.input.defaultValue;
  const say = (text) => {
    const status = open.form.querySelector(".panel-status");
    status.textContent = text;
    status.classList.toggle("path-error", Boolean(text));
  };

  function close(returnFocus) {
    const { button, form } = open;
    say("");
    form.reset();
    form.hidden = true;
    button.setAttribute("aria-expanded", "false");
    open = null;
    if (returnFocus) button.focus();
  }

  function show(button) {
    const form = button.nextElementSibling;
    open = { button, form, input: form.elements.new };
    form.hidden = false;
    button.setAttribute("aria-expanded", "true");
    open.input.focus();
    open.input.select();
    form.scrollIntoView({ block: "nearest" });
  }

  const setUp = () => document.querySelectorAll(".keyword-name form").forEach((form) => window.threedbutler.showKeys(form));

  async function save(state) {
    if (state.saving) return;
    state.saving = true;
    let page;
    let refused;
    try {
      const response = await fetch(state.form.action, { method: "POST", body: new URLSearchParams(new FormData(state.form)) });
      page = new DOMParser().parseFromString(await response.text(), "text/html").querySelector(".keywords-page");
      refused = response.status === 400;
    } catch {
      refused = true;
    }
    state.saving = false;
    if (refused) {
      if (open !== state) return;
      const reason = page && page.querySelector(".error");
      say(reason ? reason.textContent : "The change could not be saved: 3D Butler did not answer.");
      state.input.focus();
      return;
    }
    if (!page) { window.location.assign("/keywords"); return; }  // e.g. the library is gone
    open = null;
    document.querySelector(".keywords-page").replaceWith(page);
    setUp();
    window.scrollTo(0, 0);  // the message is at the top
  }

  setUp();

  document.addEventListener("click", (event) => {
    if (event.target.closest("dialog")) return;
    if (open && open.form.contains(event.target)) {
      if (event.target.closest("[data-cancel]")) close(true);
      return;
    }
    const button = event.target.closest(".keyword-name > button");
    if (open && changed() && !event.target.closest("a[href]:not([data-dialog])")) {
      event.preventDefault();
      event.stopImmediatePropagation();
      say("Save or cancel your changes first.");
      open.input.focus();
      return;
    }
    const same = open && open.button === button;
    if (open) close(same);
    if (button && !same) show(button);
  }, true);

  document.addEventListener("submit", (event) => {
    if (!open || event.target !== open.form) return;
    event.preventDefault();
    if (changed()) save(open);
    else close(true);  // nothing to rename
  });

  document.addEventListener("keydown", (event) => {
    if (!open || event.isComposing || document.querySelector("dialog[open]")) return;
    if (event.key === "Escape") {
      event.preventDefault();
      close(true);
    } else if (event.key === "Enter" && (event.metaKey || event.ctrlKey)) {
      event.preventDefault();
      open.form.requestSubmit();
    }
  });
})();
