/*
 * SPEC-039 WIN-06 (Q-214): "Open in browser" is shown only when the page is in 3D Butler's own window.
 * pywebview gives its pages a window.pywebview object, sometimes only after the event "pywebviewready".
 * The link has target="_blank", which the window opens in the default browser (WIN-03); it always
 * points at the page as it is now.
 */
(function () {
  "use strict";

  function reveal() {
    document.querySelectorAll(".open-in-browser").forEach((link) => {
      link.hidden = false;
      link.addEventListener("click", () => { link.href = window.location.href; });
    });
  }

  if (window.pywebview) {
    reveal();
  } else {
    window.addEventListener("pywebviewready", reveal, { once: true });
  }
})();
