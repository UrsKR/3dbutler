/*
 * Confirmation before actions that change files (NFR-06): a form or its submit button
 * carries data-confirm with the question and data-confirm-action with the label of the
 * confirming button (DLG-14). The dialog is part of the page, titled
 * with the application name, not the browser's own dialog, which shows the server address.
 * With data-confirm-from, the server is asked for the question first ({"question": ...}).
 * A form with data-known is that of a new model (ADD-55): the server is asked there first whether it seems to be in the
 * library already; if not, no question appears. Only the names and sizes of the chosen files are sent, and those that can hold a link.
 * Without JavaScript the action runs without the question; the server repeats every check.
 */
(function () {
  "use strict";

  const { element } = window.threedbutler;
  function show(message, action) {
    return new Promise((resolve) => {
      const box = element("dialog", { class: "app-dialog", "aria-labelledby": "app-dialog-title" });
      const buttons = element("div", { class: "buttons" });
      const button = (label, value, css) => {
        const b = element("button", { type: "button", class: css }, label);
        b.addEventListener("click", () => box.close(value));
        buttons.append(b);
        return b;
      };
      const cancel = action ? button("Cancel", "no") : null;
      const confirm = button(action || "OK", "yes", action === "Delete" ? "primary danger" : "primary");  // last, as everywhere (DLG-10); FED-08
      (cancel || confirm).dataset.cancel = "";  // Escape does the same
      box.append(element("h2", { id: "app-dialog-title" }, "3D Butler"), ...(typeof message === "string" ? [element("p", {}, message)] : message), buttons);
      box.addEventListener("close", () => { box.remove(); resolve(box.returnValue === "yes"); });
      window.threedbutler.showKeys(box);  // DLG-08
      document.body.append(box);
      box.showModal();
      (cancel || confirm).focus();  // Cancel by default
    });
  }

  Object.assign(window.threedbutler, {
    ask: (message, action) => show(message, action || "OK"),
    tell: (message) => show(message, null),
  });

  async function questionOf(source) {
    if (!source.dataset.confirmFrom) return source.dataset.confirm;
    try {
      const answer = await fetch(source.dataset.confirmFrom, { cache: "no-store" });
      return (await answer.json()).question || source.dataset.confirm;
    } catch (error) {
      return source.dataset.confirm;
    }
  }

  async function knownModels(form) {
    const body = new FormData();
    for (const [name, value] of new FormData(form)) {
      if (!(value instanceof File)) body.append(name, value);
      else {
        body.append("file", JSON.stringify([value.name, value.size]));
        if (/\.(webloc|url|desktop|pdf)$|readme\.txt$/i.test(value.name)) body.append(name, value);  // as linkfiles.py and download_details.py
      }
    }
    try {
      const answer = await fetch(form.dataset.known, { method: "POST", body });
      if (answer.status !== 200) return null;
      const page = new DOMParser().parseFromString(await answer.text(), "text/html");
      return [...page.body.children].map((node) => document.adoptNode(node));
    } catch (error) {
      return null;  // adding it says what is wrong
    }
  }

  const waiting = new WeakSet();  // forms whose question is on its way or open
  async function askAboutKnown(form, submitter) {
    waiting.add(form);
    try {
      const known = await knownModels(form);
      if (!form.isConnected || (known && !await show(known, "Add anyway")) || !form.isConnected) return;
      confirmed.add(form);
      form.requestSubmit(submitter || undefined);
    } finally {
      waiting.delete(form);
    }
  }

  const confirmed = new WeakSet();
  document.addEventListener("submit", (event) => {
    const source = (event.submitter && event.submitter.dataset.confirm) ? event.submitter : event.target;
    const question = source.dataset.confirm;
    const known = event.target.dataset.known;
    if (!question && !known) return;
    if (confirmed.has(event.target)) { confirmed.delete(event.target); return; }
    event.preventDefault();
    if (known) {
      if (!waiting.has(event.target)) askAboutKnown(event.target, event.submitter);
      return;
    }
    const form = event.target, submitter = event.submitter;
    questionOf(source).then((text) => show(text, source.dataset.confirmAction || "OK")).then((yes) => {
      if (!yes) return;
      confirmed.add(form);
      form.requestSubmit(submitter || undefined);
    });
  });
})();
