/*
 * "Add model" (DLG-21, DLG-25, DLG-26), as a dialog and as a page: a file of Printables or MakerWorld or the first model file
 * proposes the title until the user types one, a source link in the files is proposed as well (RDM-15), and files can be dropped on the form. Everything listens on the document, because the form comes and
 * goes with its dialog.
 */
(function () {
  "use strict";

  const SHOWN = 10;  // names of chosen files
  const DETAILS = ["3dbutler.json", "3dbutler-group.json", "3dbutler-ignore.json"];
  let proposal = null;  // the title proposed last
  let chosen = 0;  // how often files were chosen

  const form = () => document.querySelector("form[data-new-model]");
  const area = () => form() && (form().closest("dialog") || form().closest("section"));

  document.addEventListener("input", (event) => {
    if (event.target.matches("form[data-new-model] #title")) proposal = null;  // typed by the user
  });

  document.addEventListener("change", (event) => {
    const input = event.target;
    if (!input.matches("form[data-new-model] input[type=file]")) return;
    const names = [...input.files].map((file) => file.name);
    const more = names.length - SHOWN;
    input.form.querySelector("[data-chosen-files]").textContent =  // the browser itself names a single file only
      names.length < 2 ? "" : names.slice(0, SHOWN).join(", ") + (more > 0 ? ` and ${more} more` : "");
    input.form.querySelector("[data-drop-problem]").textContent = "";
    if (event.detail === "kept") return;  // after a refusal: the title came back with the page
    const endings = input.form.dataset.newModel.split(" ");
    const model = names.find((name) => endings.some((ending) => name.toLowerCase().endsWith(ending)));
    input.form.querySelector("[data-only-archive]").hidden =  // ADD-70
      Boolean(model) || !names.some((name) => name.toLowerCase().endsWith(".zip"));
    if (model) propose(input.form, model.replace(/\.[^.]+$/, ""));
    proposeLink(input.form, "");  // that of the files chosen before is no longer right
    proposeFromFiles(input);
  });

  async function proposeFromFiles(input) {  // RDM-11, RDM-15; the answer comes after the other proposals and replaces them
    const now = ++chosen;
    const body = new FormData();
    for (const file of input.files) if (/\.(pdf|3mf|txt)$/i.test(file.name)) body.append("files", file);
    if (!body.has("files")) return;
    try {
      const { title, link } = await (await fetch("/models/new/found", { method: "POST", body })).json();
      if (now !== chosen || !input.isConnected) return;
      if (title) propose(input.form, title);
      if (link && ![...input.files].some((file) => /\.(webloc|url|desktop)$/i.test(file.name))) proposeLink(input.form, link);
    } catch (error) { /* the proposal stays as it is */ }
  }

  function propose(target, text) {
    const title = target.elements.title;
    if (title.value && title.value !== proposal) return;
    proposal = text;
    title.value = text;
    window.threedbutler.nameHint(target);
  }

  function proposeLink(target, link) {  // RDM-15; the server gets the proposal, too, and so knows if the user removed it
    const { source_urls: links, source_proposed: proposed } = target.elements;
    if (!links.value || links.value === proposed.value) {
      links.value = link;
      if (link) links.closest("details").open = true;
    }
    proposed.value = link;
  }

  const withFiles = (event) => Boolean(form()) && event.dataTransfer && event.dataTransfer.types.includes("Files");

  function over(event) {  // by position: beside a dialog, the browser reports the dialog itself
    const box = area().getBoundingClientRect();
    return event.clientX >= box.left && event.clientX <= box.right && event.clientY >= box.top
      && event.clientY <= box.bottom && area().getAttribute("aria-busy") !== "true";
  }

  function mark(on) {
    if (area()) area().classList.toggle("drop-target", on);
  }

  ["dragenter", "dragover"].forEach((name) => document.addEventListener(name, (event) => {
    if (!withFiles(event)) return;
    event.preventDefault();  // elsewhere too: the browser would open the file and leave the page
    event.dataTransfer.dropEffect = over(event) ? "copy" : "none";
    mark(over(event));
  }));

  document.addEventListener("dragleave", (event) => { if (!event.relatedTarget) mark(false); });  // out of the window

  document.addEventListener("drop", (event) => {
    if (!withFiles(event)) return;
    event.preventDefault();
    mark(false);
    if (!over(event)) return;
    const target = form();
    const files = event.dataTransfer.files;
    // the entries can be asked for only now, not after waiting for something
    const entries = [...event.dataTransfer.items].map((item) => item.webkitGetAsEntry && item.webkitGetAsEntry());
    const folder = entries.find((entry) => entry && entry.isDirectory);
    if (!folder) {
      if (files.length) choose(target, files);
    } else if (entries.length > 1) {
      refuse(target, "Only one folder can be dropped here, and no files with it." + ELSE);
    } else {
      fromFolder(folder).then((found) => {
        if (!target.isConnected) return;
        if (found.problem) return refuse(target, found.problem);
        choose(target, found.files);
        propose(target, folder.name);
      }, () => refuse(target, "The folder could not be read." + ELSE));
    }
  });

  const ELSE = " To take over whole folders, use \u201cAdd folder / archive\u201d.";

  function refuse(target, text) {
    target.querySelector("[data-drop-problem]").textContent = text;
  }

  function choose(target, files) {
    const input = target.elements.files;
    input.files = files;
    input.dispatchEvent(new Event("change", { bubbles: true }));
  }

  async function fromFolder(folder) {  // DLG-26
    const reader = folder.createReader();
    const entries = [];
    for (;;) {  // the browser hands them out in portions
      const portion = await new Promise((resolve, reject) => reader.readEntries(resolve, reject));
      if (!portion.length) break;
      entries.push(...portion);
    }
    const shown = entries.filter((entry) => !entry.name.startsWith(".")
      && !["thumbs.db", "desktop.ini"].includes(entry.name.toLowerCase()));  // as filetypes.is_ignored
    if (shown.some((entry) => entry.isDirectory)) return { problem: "This folder has sub-folders." + ELSE };
    if (shown.some((entry) => DETAILS.includes(entry.name))) {
      return { problem: "This folder has 3D Butler details, which would be lost here." + ELSE };
    }
    if (!shown.length) return { problem: "This folder has no files in it." };
    shown.sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true }));
    const transfer = new DataTransfer();
    for (const entry of shown) {
      transfer.items.add(await new Promise((resolve, reject) => entry.file(resolve, reject)));
    }
    return { files: transfer.files };
  }
})();
