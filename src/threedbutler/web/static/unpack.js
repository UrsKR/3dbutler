/*
 * Unpacking ZIP archives in the library (ZIP-13, ZIP-15): the form says that it is unpacking, and offers "A group" only
 * while every ticked archive has model files directly in its folder.
 * It listens on the document, because the form may come and go with a dialog.
 */
(function () {
  "use strict";

  document.addEventListener("submit", (event) => {
    const form = event.target;
    if (!form.matches("[data-unpack]")) return;
    const page = !form.closest("dialog");  // page-dialog.js sends the others, and only once
    if (page && form.dataset.sent) { event.preventDefault(); return; }
    if (page) form.dataset.sent = "yes";
    const chosen = new FormData(form, event.submitter).get("answer");
    const ticks = form.querySelectorAll("input[name=archive]");
    const count = ticks.length ? form.querySelectorAll("input[name=archive]:checked").length : 1;
    const unpacks = chosen !== "ignore" && count > 0 && (chosen || !form.querySelector("input[name=answer]"));
    form.querySelector("[data-unpacking]").textContent = unpacks ? `Unpacking the ${count > 1 ? "archives" : "archive"} ...` : "";
  });

  window.addEventListener("pageshow", () => {  // back in the history, the page is as it was left
    for (const form of document.querySelectorAll("form[data-sent]")) {
      delete form.dataset.sent;
      form.querySelector("[data-unpacking]").textContent = "";
    }
    document.querySelectorAll("form[data-unpack]").forEach(offerGroup);
  });

  function offerGroup(form) {
    const group = form.querySelector("input[name=answer][value=group]");
    if (!group) return;
    const deeper = [...form.querySelectorAll("[data-not-in-group]:checked")].map((tick) => tick.value);
    const more = deeper.length > 3 ? ` and ${deeper.length - 3} more` : "";
    const reason = form.querySelector("[data-group-refused]");
    group.disabled = deeper.length > 0;
    if (group.disabled) group.checked = false;
    reason.hidden = !group.disabled;
    reason.textContent = `Not possible with ${deeper.slice(0, 3).join(", ")}${more}. To form a group, every archive needs model files directly in its folder.`;
  }

  document.addEventListener("change", (event) => {
    const form = event.target.closest("form[data-unpack]");
    if (form && event.target.name === "archive") offerGroup(form);
  });
})();
