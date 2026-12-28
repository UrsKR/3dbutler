/*
 * Pages as dialogs (DLG-01 to DLG-05, DLG-10, DLG-12): a link with data-dialog shows the <section> of its
 * page in a dialog over the present page. Its forms are sent in the background with the header X-Dialog; instead of
 * redirecting, the server then names the next page in X-Location. If that is the dialog's own page, the dialog stays
 * open; any other answer than that is shown in it, e.g. a refusal. Links with data-dialog in a dialog, and its forms
 * with the method "get", show the next page in the same dialog; the server names a page that is none in X-Location. Without JavaScript the link opens the page.
 */
(function () {
  "use strict";

  const { element, NOT_SAVED } = window.threedbutler;
  const HEADERS = { "X-Dialog": "1" };
  const NO_PAGE = "The page could not be shown: 3D Butler did not answer.";
  const here = () => location.pathname + location.search;
  let open = null;  // {dialog, opener, path, changed, busy}
  let opening = false;
  const active = () => (open && open.dialog.open ? open : null);  // the browser reports closing a moment later

  async function contentOf(response) {
    const page = new DOMParser().parseFromString(await response.text(), "text/html");
    const section = page.querySelector("main > section");
    const report = page.querySelector(".rescan-report");
    return section && [...(report ? [report] : []), section].map((node) => document.adoptNode(node));
  }

  function fill(state, content) {
    state.dialog.replaceChildren(...content);
    const own = state.dialog.querySelector("section[data-path]");  // shown as the answer to a form of another page
    if (own) state.path = own.dataset.path;
    const title = state.dialog.querySelector("h1");
    if (title) title.id = "page-dialog-title";
    window.threedbutler.showKeys(state.dialog);
    window.threedbutler.pathFields(state.dialog);
  }

  function close(state) {
    if (state.dialog.open) state.dialog.close();  // the browser's "close" event does the rest
    else if (!state.dialog.isConnected) closed(state);  // closed by the user while the answer was on its way
  }

  function setBusy(state, busy, saving = false) {  // while files are copied, the dialog stays (DLG-20)
    state.busy = busy;
    state.saving = saving;
    state.dialog.setAttribute("aria-busy", busy);
  }

  function closed(state) {
    const leave = state.dialog.querySelector("[data-cancel][data-leave]");  // SET-38, SET-39: it leads to a page
    if (leave && !state.next) state.next = leave.href;
    if (open === state) open = null;
    state.dialog.remove();
    if (document.querySelector(".liveness-notice")) return;  // 3D Butler has stopped (LCH-14)
    if (state.next || state.changed) document.dispatchEvent(new Event("threedbutler:saved"));  // the page is left
    if (state.next) location.assign(state.next);
    else if (state.changed) location.reload();  // DLG-03
    else state.opener.focus();
  }

  async function show(address, opener) {
    const url = new URL(address, location.href);
    opening = true;
    try {
      let content;
      try {
        const response = await fetch(url, { headers: HEADERS });
        content = response.ok && !response.redirected && await contentOf(response);
      } catch {
        window.threedbutler.tell(NO_PAGE);  // DLG-15
        return;
      }
      if (!content) { location.assign(url); return; }
      const dialog = element("dialog", { class: "page-dialog", tabindex: "-1", "aria-labelledby": "page-dialog-title" });
      const state = { dialog, opener, path: url.pathname, changed: false, busy: false, next: null };
      dialog.addEventListener("close", (event) => { if (event.target === dialog) closed(state); });
      dialog.addEventListener("cancel", (event) => { if (event.target === dialog && state.saving) event.preventDefault(); });
      document.body.append(dialog);
      fill(state, content);
      open = state;
      dialog.showModal();
      focusFirst(state);
      dialog.scrollTop = 0;  // DLG-10: the focus may be on a button at the end
    } catch {
      location.assign(url);
    } finally {
      opening = false;
    }
  }

  function focusFirst(state) {
    const field = state.dialog.querySelector("[autofocus]");  // DLG-10
    if (field) field.focus();
    else if (!state.dialog.contains(document.activeElement)) state.dialog.focus();
  }

  async function load(state, address) {  // another page in the same dialog (ADD-40, DLG-37)
    const url = new URL(address, location.href);
    setBusy(state, true);
    try {
      const response = await fetch(url, { headers: HEADERS });
      if (!state.dialog.isConnected) return;  // closed by the user in the meantime
      const next = response.redirected ? response.url : response.headers.get("X-Location");
      if (next) {
        state.next = new URL(next, location.href).href;
        close(state);
        return;
      }
      const content = await contentOf(response);
      if (!content) throw new Error("no page");
      if (!state.dialog.isConnected) return;  // closed by the user in the meantime
      state.path = url.pathname;
      state.inside = true;
      fill(state, content);
      focusFirst(state);
      state.dialog.scrollTop = 0;
    } catch {
      window.threedbutler.tell(NO_PAGE);
    } finally {
      setBusy(state, false);
    }
  }

  document.addEventListener("DOMContentLoaded", () => {  // SET-38, SET-39: a dialog that opens with the page
    const link = document.querySelector("a[data-at-once]");
    if (link) show(link.href, link);
  });

  function goTo(address) {  // in the open dialog, or as a page
    if (!active()) location.assign(address);
    else if (!open.busy) load(open, address);
  }
  Object.assign(window.threedbutler, { goTo, openDialog: show });

  async function send(state, form, submitter) {
    if (form.method === "get") {
      return load(state, `${form.getAttribute("action")}?${new URLSearchParams(new FormData(form))}`);
    }
    const body = new FormData(form);
    if (submitter && submitter.name) body.append(submitter.name, submitter.value);
    if (!body.has("next")) body.append("next", here());
    setBusy(state, true, true);
    try {
      let response = await fetch(form.getAttribute("action"), { method: "POST", body, headers: HEADERS });
      const next = response.headers.get("X-Location");
      if (next) {
        const url = new URL(next, location.href);
        if (url.pathname === state.path) {
          state.changed = true;
          response = await fetch(url, { headers: HEADERS });
        } else {
          const theme = body.get("appearance");
          if (url.pathname + url.search !== here()) state.next = url.href;
          else if (theme) {  // the settings: the page stays, with what was typed in it
            document.documentElement.dataset.theme = theme;
            document.documentElement.toggleAttribute("data-system-cursor", body.getAll("system_cursor").includes("on"));  // INE-15
          }
          else state.changed = true;
          close(state);
          return;
        }
      }
      const content = await contentOf(response);
      if (!content) throw new Error("no page");
      if (!state.dialog.isConnected) {  // the browser lets a second Escape through
        window.threedbutler.tell("The change was refused, nothing was saved.");
        return;
      }
      const chosen = [...state.dialog.querySelectorAll("input[type=file]")].map((input) => [input.name, input.files]);
      fill(state, content);
      chosen.forEach(([name, files]) => {  // the server cannot send them back (DLG-24)
        const input = state.dialog.querySelector(`input[type=file][name="${name}"]`);
        if (!input || !files.length) return;
        input.files = files;
        input.dispatchEvent(new CustomEvent("change", { bubbles: true, detail: "kept" }));
      });
      focusFirst(state);
    } catch {
      window.threedbutler.tell(NOT_SAVED);
    } finally {
      setBusy(state, false);
    }
  }

  // INE-17: "Cancel" with data-back leads back to the page in the dialog it was opened from
  const wayBack = () => (active() && open.inside ? open.dialog.querySelector("[data-cancel][data-back]") : null);

  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape" || event.isComposing || !wayBack()) return;
    if ([...document.querySelectorAll("dialog[open]")].pop() !== open.dialog) return;  // a message on top
    event.preventDefault();
    if (!open.busy) load(open, wayBack().href);
  });

  document.addEventListener("click", (event) => {
    if (active() && open.dialog.contains(event.target) && event.target.closest("[data-cancel]")) {
      event.preventDefault();
      if (wayBack()) {
        if (!open.busy) load(open, wayBack().href);
        return;
      }
      if (!open.saving) close(open);
      return;
    }
    const link = event.target.closest("a[data-dialog]");
    if (!link || event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    if (active()) {  // a link in the dialog
      event.preventDefault();
      goTo(link.href);
      return;
    }
    if (new URL(link.href).pathname === location.pathname) return;  // the page itself
    event.preventDefault();
    const menu = link.closest("details.menu");
    if (menu) menu.open = false;
    if (!opening) show(link.href, menu ? menu.querySelector("summary") : link);
  });

  document.addEventListener("submit", (event) => {  // after confirm.js, which may ask first
    const first = !active() && !event.defaultPrevented && event.target.querySelector("input:checked[data-dialog-first]");
    if (first) {  // an answer that is asked about in a dialog before the form is sent (CLN-07)
      event.preventDefault();
      if (!opening) show(first.dataset.dialogFirst, event.submitter || document.activeElement);
      return;
    }
    if (!active() || event.defaultPrevented || !open.dialog.contains(event.target)) return;
    event.preventDefault();
    if (!open.busy) send(open, event.target, event.submitter);
  });
})();
