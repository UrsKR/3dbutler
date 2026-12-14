/*
 * OVR-04 (P-02): filter links in the sidebar keep the current search text, also
 * when it was typed without reloading the page (the live search only replaces the
 * results, so the links still carry the search text of the last page load).
 * Without JavaScript the links work as rendered.
 */
(function () {
  "use strict";

  document.addEventListener("click", (event) => {
    const link = event.target.closest(".sidebar a[href]");
    const search = document.querySelector('#filters input[name="q"]');
    if (!link || !search) return;
    const url = new URL(link.href, window.location.href);
    if (search.value.trim()) url.searchParams.set("q", search.value);
    else url.searchParams.delete("q");
    link.href = url.pathname + url.search;  // the browser then follows the updated link
  });
})();
