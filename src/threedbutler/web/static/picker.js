/*
 * Path picker (SPEC-011 SET-09 to SET-14, ADR-0002).
 *
 * Path fields only ever call window.pickPath({kind, start}), which resolves to
 * the chosen path or null. This file implements option B, the built-in folder
 * browser. To switch to native dialogs (option A), replace pickPath with a call
 * to a backend endpoint that opens the system dialog; nothing else changes.
 */
(function () {
  "use strict";

  async function fetchListing(kind, path, hidden) {
    const params = new URLSearchParams({ kind: kind, path: path || "", hidden: hidden ? "1" : "0" });
    const response = await fetch("/api/picker?" + params.toString());
    return response.json();
  }

  function element(tag, attributes, text) {
    const node = document.createElement(tag);
    Object.entries(attributes || {}).forEach(([name, value]) => node.setAttribute(name, value));
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function pickPath({ kind, start }) {
    return new Promise((resolve) => {
      const dialog = element("dialog", { class: "picker", "aria-label": "Choose a folder" });
      const heading = element("h2", {}, "Choose a folder");
      const roots = element("div", { class: "picker-roots" });
      const nav = element("div", { class: "picker-nav" });
      const up = element("button", { type: "button", class: "picker-up" }, "Up");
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
      window.threedbutler.showKeys(dialog);  // SPEC-061 DLG-08
      document.body.append(dialog);

      let state = { path: null, parent: null };

      function finish(result) {
        dialog.close();
        dialog.remove();
        resolve(result);
      }

      async function show(path) {
        const listing = await fetchListing(kind, path, hiddenBox.checked);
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
          const button = element("button", { type: "button", class: "picker-entry " + entry.type, "data-path": entry.path }, entry.name);
          button.addEventListener("click", () => show(entry.path));
          item.append(button);
          return item;
        }));
      }

      up.addEventListener("click", () => state.parent && show(state.parent));
      newFolder.addEventListener("click", async () => {  // SET-18
        const name = window.prompt("Name of the new folder in " + state.path + ":");
        if (!name) return;
        const body = new URLSearchParams({ path: state.path, name: name });
        const response = await fetch("/api/picker/folder", { method: "POST", body: body });
        const result = await response.json();
        if (response.ok) show(result.path);
        else error.textContent = result.error;
      });
      hiddenBox.addEventListener("change", () => show(state.path));
      cancel.addEventListener("click", () => finish(null));
      choose.addEventListener("click", () => finish(state.path));
      dialog.addEventListener("cancel", (event) => { event.preventDefault(); finish(null); });

      dialog.showModal();
      show(start);
    });
  }

  window.pickPath = pickPath;

  // --- field bindings and immediate validation (SET-07, SET-09, SET-12) -----------------

  async function validate(input) {
    const output = document.querySelector('.field-error[data-for="' + input.id + '"]');
    const notice = document.querySelector('.field-notice[data-for="' + input.id + '"]');
    if (!output) return;
    const params = new URLSearchParams({ field: input.dataset.validate, path: input.value });
    const result = await (await fetch("/api/validate?" + params.toString())).json();
    output.textContent = result.error || "";
    if (notice) notice.textContent = result.notice || "";  // SET-16
  }

  // On the document, so that fields in a dialog work too (SPEC-061).
  document.addEventListener("change", (event) => {
    if (event.target.matches("input[data-validate]")) validate(event.target);
  });

  document.addEventListener("click", async (event) => {
    const button = event.target.closest("button[data-pick]");
    if (!button) return;
    const input = document.getElementById(button.dataset.target);
    const chosen = await window.pickPath({ kind: button.dataset.pick, start: input.value });
    if (chosen) {
      input.value = chosen;
      validate(input);
      input.dispatchEvent(new CustomEvent("picked", { bubbles: true }));  // SPEC-061 DLG-30
    }
  });
})();
