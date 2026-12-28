/*
 * The way back to the results (OVR-27 to OVR-33): if this tab showed the overview with a search or filters last, the
 * trail of a details page names them in place of the category. overview.js records them. The page loads this script
 * right behind the trail, not deferred, so that the category does not show up first.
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
  const results = JSON.parse(sessionStorage.getItem("results"));
  if (!results) return;

  const trail = document.querySelector(".trail");
  const icons = document.getElementById("trail-icons").content;
  const [first, ...others] = results.parts;
  const spoken = ({ kind, name }) => `${LOOKS[kind][0]}: ${name}`;

  const link = document.createElement("a");
  link.href = results.address;
  link.className = "results";
  link.title = [...results.parts.map(spoken), ...(results.category ? [`Category: ${results.category}`] : [])].join("\n");
  const icon = icons.querySelector(`[data-kind="${first.kind}"] svg`);
  if (icon) link.append(icon.cloneNode(true));
  const name = document.createElement("span");
  name.className = `name ${LOOKS[first.kind][1]}`.trim();
  name.textContent = first.name;
  link.append(name);
  let label = spoken(first);
  if (others.length) {  // OVR-33
    const more = document.createElement("span");
    more.className = "more";
    more.textContent = ` + ${others.length} more`;
    link.append(more);
    label += more.textContent;
  }
  link.setAttribute("aria-label", label);

  const entry = document.createElement("li");
  entry.append(link);
  trail.querySelectorAll("li:not([data-group])").forEach((level) => level.remove());
  trail.querySelector("ol").prepend(entry);

  link.addEventListener("click", (event) => {  // OVR-31; not for a new tab
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    sessionStorage.setItem("open-last", trail.dataset.card);
  });
})();
