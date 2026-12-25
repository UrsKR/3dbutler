/*
 * Menus in the top bar (SPEC-005 OVR-17): a <details class="menu"> opens with a click, Enter or Space
 * (built into the browser); Escape and a click outside close it.
 */
(function () {
  "use strict";
  const menus = () => document.querySelectorAll("details.menu[open]");
  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape") return;
    menus().forEach((menu) => { event.preventDefault(); menu.open = false; menu.querySelector("summary").focus(); });
  });
  document.addEventListener("click", (event) => {
    menus().forEach((menu) => { if (!menu.contains(event.target)) menu.open = false; });
  });
})();
