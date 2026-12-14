/*
 * DET-13: warn before leaving a form with unsaved changes. Submitting the form
 * (saving) never warns. Browsers show their own wording for this question.
 */
(function () {
  "use strict";

  document.querySelectorAll("form[data-unsaved-warning]").forEach((form) => {
    let dirty = false;
    form.addEventListener("input", () => { dirty = true; });
    form.addEventListener("submit", () => { dirty = false; });
    window.addEventListener("beforeunload", (event) => {
      if (!dirty) return;
      event.preventDefault();
      event.returnValue = "";
    });
  });
})();
