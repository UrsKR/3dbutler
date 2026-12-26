/*
 * The explanations of the overview and of the page of a model or group (SPEC-052 GDE-01 to GDE-17): shown once to a new user
 * (data-due), by the link in the footer (data-explain) and by addresses with ?explain. The page stays usable, and
 * what a click edits is highlighted while the box is shown (the class "explained"). It stays when the page is loaded
 * again, e.g. after a new name, but not on another one.
 */
(function () {
  "use strict";

  const box = document.querySelector(".page-guide");
  const page = box && document.querySelector("article.details, .overview");
  if (!page) return;
  const address = new URL(location.href);
  const asked = address.searchParams.has("explain");
  const KEY = "3dbutler-page-guide";

  function toggle(shown) {
    box.hidden = !shown;
    page.classList.toggle("explained", shown);
    page.parentElement.style.paddingBottom = shown ? `${box.offsetHeight + 32}px` : "";  // nothing stays under the box
    if (shown) sessionStorage.setItem(KEY, location.pathname);
    else sessionStorage.removeItem(KEY);
  }

  function show() {
    toggle(true);
    if (asked) {
      address.searchParams.delete("explain");
      address.searchParams.delete("from");
      history.replaceState(history.state, "", address);
    }
    if ("due" in box.dataset) {
      const seen = box.dataset.due;
      delete box.dataset.due;
      fetch(seen, { method: "POST" }).catch(() => {});  // it is only shown once more then
    }
  }

  window.threedbutler.showKeys(box);
  box.querySelector("button").addEventListener("click", () => toggle(false));
  if (asked || "due" in box.dataset || sessionStorage.getItem(KEY) === location.pathname) show();
  else toggle(false);

  document.querySelector("a[data-explain]").addEventListener("click", (event) => {  // GDE-02: here, not loaded again
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    show();
    window.scrollTo(0, 0);
  });
  const link = box.querySelector("a");  // GDE-14, GDE-16: the page is left
  if (link) link.addEventListener("click", () => sessionStorage.removeItem(KEY));

  window.addEventListener("keydown", (event) => {  // last: panels, menus and dialogs come first
    if (event.key !== "Escape" || event.defaultPrevented || event.isComposing || box.hidden) return;
    if (document.querySelector("dialog[open]")) return;
    event.preventDefault();
    toggle(false);
  });
})();
