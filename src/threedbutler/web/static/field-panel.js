/*
 * SPEC-063 INE-01 to INE-08, INE-12: creator, license, source links and description are edited in place on the
 * details pages. The label of a field becomes a button that opens it; the value never does (INE-03).
 * A panel at the field holds the stored value, "Save" and "Cancel"; Enter saves in a field of one line, Cmd+Enter or
 * Ctrl+Enter in every field, Escape closes. A click outside closes the panel only while nothing was changed. After
 * saving, the parts of the page that show the fields are replaced, so that the 3D view stays as it is.
 * A new title that renames the folder or files is shown as a preview first, in a dialog (page-dialog.js) over the panel.
 * Without this script the values are plain text and links (INE-13).
 */
(function () {
  "use strict";

  const details = document.querySelector(".details[data-url]");
  if (!details) return;
  const FIELDS = {
    title: { label: "Title" },  // INE-08
    creator_name: { label: "Creator", list: "creator-list" },
    license: { label: "License", list: "license-list", placeholder: "e.g. CC BY 4.0" },
    source_urls: { label: "Source links", rows: 4, placeholder: "One link per line, starting with https://" },
    description: { label: "Description", rows: 8 },
  };
  const PARTS = [".record-info", ".description-block"];  // what shows the fields
  const PEN = '<svg viewBox="0 0 16 16" width="13" height="13" aria-hidden="true" focusable="false"><path d="M11.3 1.7a1.5 1.5 0 0 1 2.1 0l.9.9a1.5 1.5 0 0 1 0 2.1L5.6 13.4 2 14l.6-3.6z" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/><path d="M10 3l3 3" stroke="currentColor" stroke-width="1.4"/></svg>';
  let open = null;  // {field, button, panel, input, status, save, stored, fingerprint, saving}

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text) node.textContent = text;
    return node;
  }

  function labelButton(field, content) {
    const button = element("button", "field-label");
    button.type = "button";
    button.dataset.edits = field;
    const action = field === "title" ? "Rename" : `Edit ${FIELDS[field].label.toLowerCase()} of`;
    button.setAttribute("aria-label", `${action} ${details.dataset.title}`);
    button.setAttribute("aria-haspopup", "dialog");
    button.setAttribute("aria-expanded", "false");
    button.append(content);
    if (field !== "title" && typeof content === "string") button.insertAdjacentHTML("beforeend", PEN);  // INE-04: shown on hover
    return button;
  }

  function setUp() {
    details.querySelectorAll("dd[data-field]").forEach((place) => {
      const { field } = place.dataset;
      place.previousElementSibling.replaceChildren(labelButton(field, FIELDS[field].label));  // its dt
    });
    const block = details.querySelector(".description-block");
    const heading = block.querySelector("h2");
    if (heading) {
      heading.replaceChildren(labelButton("description", FIELDS.description.label));
    } else {
      block.replaceChildren(labelButton("description", element("span", "add-hint", "Add description")));  // INE-12
    }
  }

  function setUpTitle() {  // INE-08; once, since the page is loaded again after renaming
    const heading = details.querySelector(".title-row h1");
    const title = heading.textContent;
    heading.setAttribute("aria-label", title);  // the heading keeps its name
    heading.replaceChildren(labelButton("title", title));
  }

  const changed = () => open && open.input.value !== open.stored;

  function say(text) {
    open.status.textContent = text;
    open.status.classList.toggle("path-error", Boolean(text));
  }

  function close(returnFocus) {
    if (!open) return;
    const state = open;
    open = null;
    state.panel.remove();
    state.button.setAttribute("aria-expanded", "false");
    if (returnFocus) state.button.focus();
  }

  async function openPanel(field) {
    close(false);
    const button = details.querySelector(`.field-label[data-edits="${field}"]`);
    const { label, list, rows, placeholder } = FIELDS[field];
    const panel = element("div", "field-panel");
    panel.setAttribute("role", "dialog");
    panel.setAttribute("aria-label", button.getAttribute("aria-label"));
    const caption = element("label", "", label);
    caption.htmlFor = "field-panel-value";
    const input = element(rows ? "textarea" : "input");
    input.id = "field-panel-value";
    input.autocomplete = "off";
    if (rows) input.rows = rows;
    else input.type = "text";
    if (list) input.setAttribute("list", list);
    if (placeholder) input.placeholder = placeholder;
    input.readOnly = true;  // until the stored value is there
    input.setAttribute("aria-describedby", "field-panel-status");
    const status = element("p", "panel-status");
    status.id = "field-panel-status";
    status.setAttribute("role", "status");
    const buttons = element("div", "buttons");
    const save = element("button", "primary", "Save");
    save.type = "button";
    save.disabled = true;
    const cancel = element("button", "cancel", "Cancel");
    cancel.type = "button";
    cancel.dataset.cancel = "";
    buttons.append(cancel, save);
    window.threedbutler.showKeys(buttons);
    panel.append(caption, input, status, buttons);
    button.closest("dt, .description-block, .title-row").append(panel);
    button.setAttribute("aria-expanded", "true");
    const state = { field, button, panel, input, status, save, stored: "", fingerprint: "", saving: false };
    open = state;
    input.focus();
    panel.scrollIntoView({ block: "nearest" });  // "Save" can be seen
    try {
      const response = await fetch(`${details.dataset.url}/fields/${field}`);
      const data = await response.json();
      if (open !== state) return;
      if (!response.ok) { say(data.error); return; }
      state.fingerprint = data.fingerprint;
      input.value = data.value;
      state.stored = input.value;
      input.readOnly = false;
      save.disabled = false;
      if (!rows) input.select();
    } catch {
      if (open === state) say("3D Butler did not answer.");
    }
  }

  async function showSaved(field) {  // INE-07: only what shows the fields is replaced
    const page = new DOMParser().parseFromString(await (await fetch(details.dataset.url)).text(), "text/html");
    const more = details.querySelector(".more-info");
    const expanded = more && more.open;
    PARTS.forEach((part) => details.querySelector(part).replaceWith(page.querySelector(part)));
    if (expanded) details.querySelector(".more-info").open = true;
    setUp();
    details.querySelector(`.field-label[data-edits="${field}"]`).focus({ preventScroll: true });
  }

  async function saveField(state) {
    if (state.saving || state.save.disabled) return;
    if (!changed()) { close(true); return; }
    state.saving = true;
    state.save.disabled = true;
    say("");
    let saved = false;
    try {
      const body = new URLSearchParams({ value: state.input.value, fingerprint: state.fingerprint });
      const response = await fetch(`${details.dataset.url}/fields/${state.field}`, { method: "POST", body });
      const data = await response.json().catch(() => ({}));
      saved = response.ok && !data.preview;
      if (data.preview && open === state) {  // INE-08: the panel stays below, for "Cancel"
        window.threedbutler.openDialog(data.preview, state.input);
      } else if (!saved && open === state) {
        say(data.error || "The change could not be saved.");
      }
    } catch {
      if (open === state) say("The change could not be saved: 3D Butler did not answer.");
    }
    state.saving = false;
    state.save.disabled = false;
    if (!saved) return;
    if (open === state) close(false);
    if (state.field === "title") { window.location.reload(); return; }
    try {
      await showSaved(state.field);
    } catch {
      window.location.assign(details.dataset.url);
    }
  }

  document.addEventListener("threedbutler:saved", () => close(false));  // renamed in the dialog

  // Before every other handler: with changed text, a click outside must not open or start anything else (INE-05).
  // Links may leave the page; the browser then asks (DET-13).
  document.addEventListener("click", (event) => {
    if (!open || open.panel.contains(event.target) || event.target.closest("dialog")) return;
    if (!changed()) {
      const again = event.target.closest(`[data-edits="${open.field}"]`);
      close(Boolean(again));
      if (again) event.stopImmediatePropagation();
      return;
    }
    if (event.target.closest("a[href]:not([data-dialog])")) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    say("Save or cancel your changes first.");
    open.input.focus();
  }, true);

  document.addEventListener("click", (event) => {
    if (open && open.panel.contains(event.target)) {
      if (event.target.closest(".cancel")) close(true);
      else if (event.target.closest(".primary")) saveField(open);
      return;
    }
    const trigger = event.target.closest("[data-edits]");
    if (trigger) openPanel(trigger.dataset.edits);
  });

  document.addEventListener("keydown", (event) => {
    if (!open || event.isComposing || document.querySelector("dialog[open]")) return;
    if (event.key === "Escape") { event.preventDefault(); close(true); return; }
    const line = event.target === open.input && open.input.tagName === "INPUT";
    if (event.key === "Enter" && (line || event.metaKey || event.ctrlKey)) {
      event.preventDefault();
      saveField(open);
    }
  });

  window.addEventListener("beforeunload", (event) => {
    if (!changed()) return;
    event.preventDefault();
    event.returnValue = "";
  });

  setUpTitle();
  setUp();
})();
