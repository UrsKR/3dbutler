/*
 * The search and the filters in the top bar, in place of the category: on the overview what is selected now (OVR-34,
 * OVR-37), and on a details page the way back to the results, if this tab showed the overview with a search or filters
 * last (OVR-27 to OVR-33). The page loads this script right behind the trail, not deferred, so that the category does
 * not show up first. overview.js calls window.showSelection when the search changes, and records it for the details pages.
 */
(function () {
  "use strict";

  const LOOKS = {  // OVR-28: the word for screen readers and the tooltip, and the class of the name
    search: ["Search", ""],
    keyword: ["Keyword", "chip"],
    creator: ["Creator", ""],
    type: ["File type", "type"],
    adopted: ["Rescan", ""],
  };
  const trail = document.querySelector(".trail");
  const icons = document.getElementById("trail-icons").content;
  const levels = [...trail.querySelectorAll("li:not([data-group])")];  // the category
  const spoken = ({ kind, name }) => `${LOOKS[kind][0]}: ${name}`;

  function span(className, text) {
    const node = document.createElement("span");
    node.className = className;
    node.textContent = text;
    return node;
  }

  /* results: {parts, category, address}; without an address, it is the page that is shown (OVR-36) */
  function entryFor({ parts, category, address }) {
    const [first, ...others] = parts;
    const more = others.length ? ` + ${others.length} more` : "";  // OVR-33
    const entry = document.createElement(address ? "a" : "span");
    entry.classList.add("results");
    entry.title = [...parts.map(spoken), ...(category ? [`Category: ${category}`] : [])].join("\n");
    if (address) {
      entry.href = address;
      entry.setAttribute("aria-label", spoken(first) + more);
    } else {
      entry.setAttribute("aria-current", "page");
      entry.append(span("visually-hidden", `${LOOKS[first.kind][0]}: `));  // "aria-label" is only for links and the like
    }
    const icon = icons.querySelector(`[data-kind="${first.kind}"] svg`);
    if (icon) entry.append(icon.cloneNode(true));
    entry.append(span(`name ${LOOKS[first.kind][1]}`.trim(), first.name));
    if (more) entry.append(span("more", more));
    return entry;
  }

  function show(results) {
    trail.querySelectorAll("li:not([data-group])").forEach((level) => level.remove());
    if (!results.parts.length) {
      trail.querySelector("ol").prepend(...levels);
      return;
    }
    const item = document.createElement("li");
    item.append(entryFor(results));
    trail.querySelector("ol").prepend(item);
  }

  const { parts, text, category } = trail.dataset;
  if (parts) {  // the overview
    const filters = JSON.parse(parts);
    const main = document.querySelector('.site .nav-link');
    window.showSelection = (search) => {
      const selected = [...(search.trim() ? [{ kind: "search", name: search.trim() }] : []), ...filters];
      show({ parts: selected, category });
      trail.hidden = !trail.querySelector("li");
      if (trail.hidden) main.setAttribute("aria-current", "page");  // OVR-16, OVR-36
      else main.removeAttribute("aria-current");
      return selected;
    };
    window.showSelection(text);
    return;
  }

  const results = JSON.parse(sessionStorage.getItem("results"));
  if (!results) return;
  show(results);
  trail.querySelector(".results").addEventListener("click", (event) => {  // OVR-31; not for a new tab
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    sessionStorage.setItem("open-last", trail.dataset.card);
  });
})();
