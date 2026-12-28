/*
 * Changing keywords in place (specs/areas/keywords.md).
 * KWO-01: a model's keywords on a card or list row become one button; it opens a small panel with the
 * keywords as chips and an input with the library's keywords as suggestions (KEY-04).
 * KWO-02: every change is saved at once; the server refuses a change based on an outdated version (MOD-09)
 * and answers with the current keywords. INE-05: Escape closes the panel and returns the focus.
 * INE-13: without this script the keywords stay plain text. INE-12: the same on a model's details page.
 */
(function () {
  "use strict";

  const { element, icon, panelButton, removePanel, NOT_SAVED } = window.threedbutler;
  let open = null;  // {container, button, panel, list, input, status, url, title, fingerprint, keywords}

  function chipsOf(keywords, small) {
    const chips = element("span", { class: small ? "chips small" : "chips" });
    chips.append(...keywords.map((keyword) => element("span", { class: "chip" }, keyword)));
    return chips;
  }

  function shownKeywords(button) {
    return [...button.querySelectorAll(".chip")].map((chip) => chip.textContent);
  }

  function showOnButton(button, keywords) {
    const hint = element("span", { class: "add-hint" }, "Add keywords");
    const small = button.closest(".card-keywords").classList.contains("small");  // small on the overview
    button.replaceChildren(...(keywords.length ? [chipsOf(keywords, small)] : [hint]));
    button.classList.toggle("empty", keywords.length === 0);  // Q-252: the hint shows on hover or focus
  }

  function setUp(root) {
    root.querySelectorAll(".card-keywords[data-edit-keywords]:not([data-ready])").forEach((container) => {
      container.dataset.ready = "true";
      const keywords = [...container.querySelectorAll(".chip")].map((chip) => chip.textContent);
      const button = panelButton("keywords-button", `Edit keywords of ${container.dataset.title}`);
      container.replaceChildren(button);
      showOnButton(button, keywords);
    });
  }

  function render(state) {
    const { list, keywords } = state;
    list.replaceChildren(...keywords.map((keyword) => {
      const item = element("li", { class: "chip keyword" }, keyword);
      const remove = element("button", { type: "button", class: "chip-remove", "data-keyword": keyword,
                                         "aria-label": `Remove ${keyword}` });
      remove.append(icon("x"));
      item.append(remove);
      return item;
    }));
    showOnButton(state.button, keywords);
  }

  function say(text) {
    if (open) open.status.textContent = text || "";
  }

  async function send(fields) {
    const state = open;
    await state.loaded;  // the version to save against (MOD-09)
    if (!state.fingerprint) return;
    const body = new URLSearchParams({ fingerprint: state.fingerprint, ...fields });
    let response;
    try {
      response = await fetch(state.url, { method: "POST", body });
    } catch (error) {
      say(NOT_SAVED);
      return;
    }
    const data = await response.json().catch(() => ({}));
    if (response.ok || response.status === 409) {
      state.keywords = data.keywords;
      state.fingerprint = data.fingerprint;
      render(state);  // also when the panel was closed meanwhile: the card shows what is stored
      const time = document.querySelector(".details [data-changed]");  // DET-02a
      if (time) time.textContent = data.changed;
    }
    if (open !== state) return;
    if (response.ok) say("");
    else say(response.status === 409 ? data.message : data.error || "The change could not be saved.");
  }

  function addTyped() {
    const text = open.input.value;
    if (!text.replace(/,/g, "").trim()) { open.input.value = ""; return null; }
    open.input.value = "";
    return send({ add: text });
  }

  function close(returnFocus, discard) {
    if (!open) return;
    const state = open;
    if (!discard && state.input.value.trim()) addTyped();  // typed text is kept, except with Esc (KEY-04, Q-423)
    open = null;
    removePanel(state, returnFocus);
  }

  function openPanel(button) {
    const container = button.closest(".card-keywords");
    close(false);
    const panel = element("div", { class: "keyword-panel", role: "dialog",
                                   "aria-label": `Keywords of ${container.dataset.title}` });
    const list = element("ul", { class: "chips keyword-chips" });
    const input = element("input", { type: "text", list: "keyword-suggestions", autocomplete: "off",
                                     "aria-label": "Add keywords", placeholder: "Keyword, then Enter" });
    const status = element("p", { class: "panel-status", role: "status" });
    panel.append(list, input, status);
    container.append(panel);
    button.setAttribute("aria-expanded", "true");
    const state = { container, button, panel, list, input, status, url: container.dataset.editKeywords,
                    title: container.dataset.title, fingerprint: "", keywords: shownKeywords(button) };
    open = state;
    render(state);
    input.focus();
    state.loaded = load(state);
  }

  async function load(state) {
    try {
      const response = await fetch(state.url);
      const data = await response.json();
      if (!response.ok) { if (open === state) say(data.error || "The keywords could not be read."); return; }
      const changed = data.keywords.join("\n") !== state.keywords.join("\n");
      state.keywords = data.keywords;
      state.fingerprint = data.fingerprint;  // also when closed meanwhile: typed text is still saved
      render(state);
      if (changed && open === state) say("The keywords were changed elsewhere; they are shown as they are now.");  // KWO-02
    } catch (error) {
      say("The keywords could not be read: 3D Butler did not answer.");
    }
  }

  document.addEventListener("click", (event) => {
    const button = event.target.closest(".keywords-button");
    if (button) {
      if (open && open.button === button) close(true);
      else openPanel(button);
      return;
    }
    const remove = event.target.closest(".keyword-panel .chip-remove");
    if (remove && open) {
      send({ remove: remove.dataset.keyword });
      open.input.focus();
      return;
    }
    if (open && !open.panel.contains(event.target)) close(false);
  });

  document.addEventListener("keydown", (event) => {
    if (!open) return;
    if (event.key === "Escape") { event.preventDefault(); close(true, true); return; }
    if (event.target === open.input && event.key === "Enter") {
      event.preventDefault();
      addTyped();
    }
  });

  document.addEventListener("input", (event) => {  // a comma ends a keyword
    if (open && event.target === open.input && open.input.value.includes(",")) addTyped();
  });

  setUp(document);
  document.body.addEventListener("htmx:afterSwap", () => {  // filters replace the results
    if (open && !document.contains(open.container)) open = null;
    setUp(document);
  });
})();
