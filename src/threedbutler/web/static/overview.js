/*
 * The search and the sorting only replace the results and the address, not the rest of the page. So what else leads on
 * from here takes them from the form (OVR-21, OVR-11): the filters in the side bar, and "Rescan library".
 * Without JavaScript the links work as rendered.
 */
(function () {
  "use strict";

  const form = document.querySelector("#filters");
  if (!form) return;

  function now(address) {
    const url = new URL(address, window.location.href);
    const text = form.elements.q.value;
    const sort = form.elements.sort.value;
    if (text.trim()) url.searchParams.set("q", text);
    else url.searchParams.delete("q");
    if (sort !== "title") url.searchParams.set("sort", sort);
    else url.searchParams.delete("sort");
    return url.pathname + url.search;
  }

  document.addEventListener("click", (event) => {
    const link = event.target.closest('.sidebar a[href^="/?"], .sidebar a[href="/"]');
    if (link) link.href = now(link.getAttribute("href"));  // the browser then follows the updated link
  });

  document.addEventListener("submit", (event) => {
    if (event.target.getAttribute("action") !== "/rescan") return;
    const { next } = event.target.elements;
    next.value = now(next.value);
  }, true);
})();
