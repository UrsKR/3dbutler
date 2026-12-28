/*
 * The search and the sorting only replace the results and the address, not the rest of the page. So what else leads on
 * from here takes them from the form (OVR-21, OVR-11): the filters in the side bar, the category in the top bar, and "Rescan library".
 * Without JavaScript the links work as rendered.
 * It also has the search shown in the top bar (OVR-37), and records search and filters for the trail of the details pages,
 * for this tab only (OVR-27, OVR-30); trail.js does both.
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
    const link = event.target.closest('.sidebar a[href^="/?"], .sidebar a[href="/"], .trail a');
    if (link) link.href = now(link.getAttribute("href"));  // the browser then follows the updated link
  });

  document.addEventListener("submit", (event) => {
    if (event.target.getAttribute("action") !== "/rescan") return;
    const { next } = event.target.elements;
    next.value = now(next.value);
  }, true);

  function record() {
    const { address, category } = document.querySelector(".trail").dataset;
    const parts = window.showSelection(form.elements.q.value);
    if (!parts.length) sessionStorage.removeItem("results");  // OVR-29
    else sessionStorage.setItem("results", JSON.stringify(
      { address: now(address), parts, category }));
  }

  record();
  form.addEventListener("input", record);  // also the sorting
  window.addEventListener("pageshow", record);  // "Back" of the browser can show the page without loading it

  const last = sessionStorage.getItem("open-last");  // OVR-31
  if (last) {
    sessionStorage.removeItem("open-last");
    form.elements.q.focus({ preventScroll: true });  // before "autofocus", which would scroll back to the top
    document.addEventListener("DOMContentLoaded", () => {  // the other scripts change the height of the entries
      document.querySelector(`#results [data-model-id="${CSS.escape(last)}"]`)?.scrollIntoView({ block: "center" });
    });
  }
})();
