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
      const isApp = kind === "application";
      const dialog = element("dialog", { class: "picker", "aria-label": isApp ? "Choose an application" : "Choose a folder" });
      const heading = element("h2", {}, isApp ? "Choose an application" : "Choose a folder");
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
      const cancel = element("button", { type: "button" }, "Cancel");
      const choose = element("button", { type: "button", class: "primary" }, isApp ? "Choose" : "Choose this folder");
      if (!isApp) footer.append(newFolder);
      footer.append(cancel, choose);
      dialog.append(heading, roots, nav, hiddenLabel, list, error, footer);
      document.body.append(dialog);

      let state = { path: null, parent: null, selected: null };

      function finish(result) {
        dialog.close();
        dialog.remove();
        resolve(result);
      }

      async function show(path) {
        const listing = await fetchListing(kind, path, hiddenBox.checked);
        state = { path: listing.path, parent: listing.parent, selected: null };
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
          if (entry.selectable) {
            button.addEventListener("click", () => {
              list.querySelectorAll(".picker-entry").forEach((b) => b.setAttribute("aria-pressed", "false"));
              button.setAttribute("aria-pressed", "true");
              state.selected = entry.path;
              choose.disabled = false;
            });
            button.addEventListener("dblclick", () => finish(entry.path));
          } else {
            button.addEventListener("click", () => show(entry.path));
          }
          item.append(button);
          return item;
        }));
        choose.disabled = isApp;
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
      choose.addEventListener("click", () => finish(isApp ? state.selected : state.path));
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

  document.querySelectorAll("input[data-validate]").forEach((input) => {
    input.addEventListener("change", () => validate(input));
  });

  document.querySelectorAll("button[data-pick]").forEach((button) => {
    button.addEventListener("click", async () => {
      const input = document.getElementById(button.dataset.target);
      const chosen = await window.pickPath({ kind: button.dataset.pick, start: input.value });
      if (chosen) {
        input.value = chosen;
        validate(input);
      }
    });
  });
})();
