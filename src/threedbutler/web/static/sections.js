// Collapsible sections on the group and model pages (COL-01), and the lists of the files in ZIP archives (ZIP-01).
// The state is kept in the browser's local storage, one entry per group or per model and grouping
// (COL-05): the keys of the collapsed sections. Nothing is written into the library.
(() => {
  const { element } = window.threedbutler;
  const PREFIX = "threedbutler.collapsed.";

  function load(key) {
    try {
      const value = JSON.parse(localStorage.getItem(PREFIX + key) || "[]");
      return new Set(Array.isArray(value) ? value : []);
    } catch {
      return new Set();
    }
  }

  function save(key, collapsed) {
    try {
      if (collapsed.size) localStorage.setItem(PREFIX + key, JSON.stringify([...collapsed]));
      else localStorage.removeItem(PREFIX + key);
    } catch {
      // Storage may be unavailable (e.g. blocked); the sections still work, only nothing is remembered.
    }
  }

  function setUpSections(root) {
    root.querySelectorAll(".section-toggle[aria-controls]").forEach((button) => button.addEventListener("click", () => {
      const list = document.getElementById(button.getAttribute("aria-controls"));
      list.hidden = !list.hidden;
      button.setAttribute("aria-expanded", String(!list.hidden));
    }));

    // Group page: one <details> per member (COL-01, COL-05, COL-06).
    root.querySelectorAll(".members[data-collapse-key]").forEach((container) => {
      const key = container.dataset.collapseKey;
      const members = [...container.querySelectorAll("details.member[data-member]")];
      const collapsed = load(key);
      const keep = () => {
        const changed = members.filter((member) => member.open === collapsed.has(member.dataset.member));
        changed.forEach((member) => {
          if (member.open) collapsed.delete(member.dataset.member);
          else collapsed.add(member.dataset.member);
        });
        if (changed.length) save(key, collapsed);
      };
      members.forEach((member) => {
        if (collapsed.has(member.dataset.member)) member.open = false;  // COL-05: otherwise expanded
        member.addEventListener("toggle", keep);
      });
      window.addEventListener("pagehide", keep);  // "toggle" comes a moment after the click, perhaps too late
    });

    // Model page: the sections of the file list are row groups of one table (COL-01, COL-05, COL-06).
    root.querySelectorAll("table.files[data-collapse-key]").forEach((table) => {
      const key = table.dataset.collapseKey;
      const collapsed = load(key);
      table.querySelectorAll("tbody[data-section]").forEach((section) => {
        const name = section.dataset.section;
        const cell = section.querySelector("tr.group-row > th");
        if (!cell) return;
        const button = element("button", { type: "button", class: "section-toggle" }, cell.textContent);
        cell.replaceChildren(button);
        const show = (open) => {
          section.classList.toggle("collapsed", !open);
          button.setAttribute("aria-expanded", String(open));
        };
        show(!collapsed.has(name));
        button.addEventListener("click", () => {
          const open = section.classList.contains("collapsed");
          show(open);
          if (open) collapsed.delete(name);
          else collapsed.add(name);
          save(key, collapsed);
        });
      });
    });
  }

  Object.assign(window.threedbutler, { setUpSections });  // edit.js replaces the lists
  setUpSections(document);
})();
