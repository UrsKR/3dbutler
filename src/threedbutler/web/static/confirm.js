/*
 * Confirmation before actions that change files (NFR-06): a form or its submit button
 * carries data-confirm with the question and data-confirm-action with the label of the
 * confirming button (SPEC-029 D-1, SPEC-034 D-3). The dialog is part of the page, titled
 * with the application name, not the browser's own dialog, which shows the server address.
 * With data-confirm-from, the server is asked for the question first ({"question": ...}).
 * Without JavaScript the action runs without the question; the server repeats every check.
 */
(function () {
  "use strict";

  function show(message, action) {
    return new Promise((resolve) => {
      const box = document.createElement("dialog");
      box.className = "app-dialog";
      box.setAttribute("aria-labelledby", "app-dialog-title");
      const title = document.createElement("h2");
      title.id = "app-dialog-title";
      title.textContent = "3D Butler";
      const text = document.createElement("p");
      text.textContent = message;
      const buttons = document.createElement("div");
      buttons.className = "buttons";
      const button = (label, value, primary) => {
        const b = document.createElement("button");
        b.type = "button";
        b.textContent = label;
        if (primary) b.className = "primary";
        b.addEventListener("click", () => box.close(value));
        buttons.append(b);
        return b;
      };
      const cancel = action ? button("Cancel", "no", false) : null;
      const confirm = button(action || "OK", "yes", true);  // last, as everywhere (SPEC-061)
      (cancel || confirm).dataset.cancel = "";  // Escape does the same
      box.append(title, text, buttons);
      box.addEventListener("close", () => { box.remove(); resolve(box.returnValue === "yes"); });
      window.threedbutler.showKeys(box);  // SPEC-061 DLG-08
      document.body.append(box);
      box.showModal();
      (cancel || confirm).focus();  // Cancel by default
    });
  }

  window.threedbutler = Object.assign(window.threedbutler || {}, {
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

  const confirmed = new WeakSet();
  document.addEventListener("submit", (event) => {
    const source = (event.submitter && event.submitter.dataset.confirm) ? event.submitter : event.target;
    const question = source.dataset.confirm;
    if (!question) return;
    if (confirmed.has(event.target)) { confirmed.delete(event.target); return; }
    event.preventDefault();
    const form = event.target, submitter = event.submitter;
    questionOf(source).then((text) => show(text, source.dataset.confirmAction || "OK")).then((yes) => {
      if (!yes) return;
      confirmed.add(form);
      form.requestSubmit(submitter || undefined);
    });
  });
})();
