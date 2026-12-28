/*
 * Path picker (SET-09, SET-11, SET-14, ADR-0002).
 *
 * Path fields only ever call window.pickPath({kind, start}), which resolves to
 * the chosen path or null. This file implements option B, the built-in folder
 * browser. To switch to native dialogs (option A), replace pickPath with a call
 * to a backend endpoint that opens the system dialog; nothing else changes.
 */
(function () {
  "use strict";

  const { element, icon } = window.threedbutler;
  const NO_ANSWER = "3D Butler did not answer.";

  async function fetchListing(kind, path, hidden) {
    const params = new URLSearchParams({ kind: kind, path: path || "", hidden: hidden ? "1" : "0" });
    const response = await fetch("/api/picker?" + params.toString());
    return response.json();
  }

  function pickPath({ kind, start }) {
    return new Promise((resolve) => {
      const dialog = element("dialog", { class: "picker", "aria-label": "Choose a folder" });
      const heading = element("h2", {}, "Choose a folder");
      const roots = element("div", { class: "picker-roots" });
      const nav = element("div", { class: "picker-nav" });
      const up = element("button", { type: "button", class: "picker-up", "aria-label": "Up", title: "Up" });
      up.append(icon("folder-up"));
      const current = element("span", { class: "picker-path" });
      nav.append(up, current);
      const hiddenLabel = element("label", { class: "picker-hidden-label" });
      const hiddenBox = element("input", { type: "checkbox", class: "picker-hidden" });
      hiddenLabel.append(hiddenBox, document.createTextNode(" Show hidden folders"));
      const list = element("ul", { class: "picker-list" });
      const error = element("p", { class: "picker-error", role: "alert" });
      const footer = element("div", { class: "picker-buttons" });
      const newFolder = element("button", { type: "button", class: "picker-new-folder" }, "New folder");
      const cancel = element("button", { type: "button", "data-cancel": "" }, "Cancel");
      const choose = element("button", { type: "button", class: "primary" }, "Choose this folder");
      footer.append(newFolder, cancel, choose);
      dialog.append(heading, roots, nav, hiddenLabel, list, error, footer);
      window.threedbutler.showKeys(dialog);  // DLG-08
      document.body.append(dialog);

      let state = { path: null, parent: null };

      function finish(result) {
        dialog.close();
        dialog.remove();
        resolve(result);
      }

      async function show(path) {
        let listing;
        try {
          listing = await fetchListing(kind, path, hiddenBox.checked);
        } catch {
          error.textContent = NO_ANSWER;
          return;
        }
        state = { path: listing.path, parent: listing.parent };
        current.textContent = listing.path;
        up.disabled = !listing.parent;
        error.textContent = listing.error || "";
        roots.replaceChildren(...listing.roots.map((root) => {
          const button = element("button", { type: "button", class: "picker-root" }, root);
          button.addEventListener("click", () => show(root));
          return button;
        }));
        list.replaceChildren(...listing.entries.map((entry) => {
          const item = element("li");
          const button = element("button", { type: "button", class: "picker-entry " + entry.type, "data-path": entry.path });
          button.append(icon("folder"), entry.name);
          button.addEventListener("click", () => show(entry.path));
          item.append(button);
          return item;
        }));
      }

      up.addEventListener("click", () => state.parent && show(state.parent));
      let question = null;  // SET-18, DLG-14: the form for the name of a new folder, in place of the buttons
      function closeQuestion() {
        question.remove();
        question = null;
        footer.hidden = false;
        error.textContent = "";
        newFolder.focus();
      }
      newFolder.addEventListener("click", () => {
        question = element("form", { class: "picker-new" });
        const label = element("label", { for: "picker-new-name" }, "Name of the new folder");
        const name = element("input", { id: "picker-new-name", autocomplete: "off" });
        const buttons = element("div", { class: "picker-buttons" });
        const back = element("button", { type: "button", "data-cancel": "" }, "Cancel");
        buttons.append(back, element("button", { class: "primary" }, "Create"));
        question.append(label, name, buttons);
        window.threedbutler.showKeys(question);
        back.addEventListener("click", closeQuestion);
        question.addEventListener("submit", async (event) => {
          event.preventDefault();
          const asked = question;
          try {
            const body = new URLSearchParams({ path: state.path, name: name.value });
            const response = await fetch("/api/picker/folder", { method: "POST", body: body });
            const result = await response.json();
            if (question !== asked) { if (response.ok) show(state.path); return; }  // canceled meanwhile
            if (response.ok) { closeQuestion(); show(result.path); return; }
            error.textContent = result.error;
          } catch {
            error.textContent = NO_ANSWER;
          }
          name.focus();
        });
        error.textContent = "";
        footer.hidden = true;
        footer.before(question);  // its "Create" is then the first main button
        name.focus();
      });
      hiddenBox.addEventListener("change", () => show(state.path));
      cancel.addEventListener("click", () => finish(null));
      choose.addEventListener("click", () => finish(state.path));
      dialog.addEventListener("cancel", (event) => {
        event.preventDefault();
        if (question) closeQuestion();  // DLG-06: only what is on top
        else finish(null);
      });

      dialog.showModal();
      show(start);
    });
  }

  window.pickPath = pickPath;

  // --- field bindings and immediate validation (SET-07, SET-09) -----------------

  async function validate(input) {
    const output = document.querySelector('.field-error[data-for="' + input.id + '"]');
    const notice = document.querySelector('.field-notice[data-for="' + input.id + '"]');
    if (!output) return;
    const kind = () => input.form?.querySelector("[name=kind]:checked")?.value || "";  // SET-41
    const [path, chosen] = [input.value, kind()];
    const params = new URLSearchParams({ field: input.dataset.validate, path, kind: chosen });
    const result = await (await fetch("/api/validate?" + params.toString())).json();
    if (path !== input.value || chosen !== kind()) return;  // an answer to an older question
    output.textContent = result.error || "";
    if (notice) notice.textContent = result.notice || "";  // SET-15
  }

  // On the document, so that fields in a dialog work too.
  document.addEventListener("change", (event) => {
    if (event.target.matches("input[data-validate]")) validate(event.target);
    if (event.target.matches("input[name=kind]")) {
      const input = event.target.form.querySelector("input[data-validate]");
      if (input.value) validate(input);
    }
  });

  document.addEventListener("click", async (event) => {
    const button = event.target.closest("button[data-pick]");
    if (!button) return;
    const input = document.getElementById(button.dataset.target);
    const chosen = await window.pickPath({ kind: button.dataset.pick, start: input.value });
    if (chosen) {
      input.value = chosen;
      validate(input);
      input.dispatchEvent(new CustomEvent("picked", { bubbles: true }));  // ADD-40
    }
  });
})();
