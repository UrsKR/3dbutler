// Splitting a model (SPEC-060 SPL-02 to SPL-06, SPL-10, SPL-12, SPL-13): files move between the proposed models on the page, so that it
// always shows what "Split" will do. Nothing is saved before that.
(() => {
  const form = document.querySelector(".split-form");
  if (!form) return;
  const models = form.querySelector("[data-models]");
  const rest = form.querySelector("[data-rest]");
  const restList = rest.querySelector("ul");
  const all = form.querySelector("[data-all]");
  const combine = form.querySelector("[data-combine]");
  const template = form.querySelector("[data-model-template]");
  const LABELS = {
    leave: "Leave in the folder", copy: "Copy to every model", ignore: "Ignore and don't ask again",
    delete: "Delete for good", own: "Keep as the group's own",
  };
  let next = models.children.length;

  const boxes = () => [...models.children];
  const title = (box) => box.querySelector("input[name=title]");
  const result = () => form.querySelector("input[name=result]:checked").value;
  const OTHERS = { separate: ["leave", "copy", "ignore", "delete"], group: ["own"], dissolve: ["copy", "delete"] };
  const MODEL_FILES = { separate: ["ignore"], group: ["own"], dissolve: [] };
  const choices = (row) => (row.dataset.modelFile === "yes" ? MODEL_FILES : OTHERS)[result()];
  const stem = (row) => row.querySelector(".split-name").textContent.replace(/\.[^.]+$/, "");

  function option(value, text) {
    const element = document.createElement("option");
    element.value = value;
    element.textContent = text;
    return element;
  }

  function refresh() {
    [...restList.children].filter((row) => !choices(row).length).forEach((row) => {  // it has to belong to a model
      insert(addModel(stem(row)).querySelector("ul"), row);
    });
    boxes().forEach((box) => { if (!box.querySelector(".split-file")) box.remove(); });
    const named = boxes().map((box) => [box.dataset.key, title(box).value.trim() || "(no name)"]);
    form.querySelectorAll(".split-file").forEach((row) => {
      const select = row.querySelector("select");
      const box = row.closest(".split-model");
      const allowed = choices(row);
      let value = box ? box.dataset.key : select.value;
      if (!box && !allowed.includes(value)) value = allowed[0];
      const moves = document.createElement("optgroup");
      moves.label = "Move to";
      moves.append(...named.map(([key, text]) => option(key, text)), option("new", "New model"));
      select.replaceChildren(moves, ...allowed.map((key) => option(key, LABELS[key])));
      select.value = value;
    });
    boxes().forEach((box) => {
      box.querySelector("input[type=checkbox]").setAttribute("aria-label", `Select ${title(box).value} to combine`);
    });
    form.querySelector("[data-count]").textContent = boxes().length;
    rest.hidden = !restList.children.length;
    all.hidden = result() === "group" || !restList.querySelector("[data-model-file=no]");
    all.replaceChildren(all.options[0], ...OTHERS[result()].map((key) => option(key, LABELS[key])));
    form.querySelectorAll("[data-hint]").forEach((hint) => {
      hint.hidden = !hint.dataset.hint.split(" ").includes(result());
    });
    combine.disabled = models.querySelectorAll("input[type=checkbox]:checked").length < 2;
  }

  function insert(list, row) {  // in the order of the names
    const name = (r) => r.querySelector(".split-name").textContent;
    const after = [...list.children].find((r) => name(r).localeCompare(name(row)) > 0);
    list.insertBefore(row, after || null);
  }

  function addModel(name) {
    const box = template.content.firstElementChild.cloneNode(true);
    box.dataset.key = `m${next}`;
    next += 1;
    box.querySelector("input[name=model]").value = box.dataset.key;
    title(box).value = name;
    models.append(box);
    return box;
  }

  function moved(select) {
    const row = select.closest(".split-file");
    let box = boxes().find((b) => b.dataset.key === select.value);
    if (select.value === "new") box = addModel(stem(row));
    insert(box ? box.querySelector("ul") : restList, row);
    refresh();
    row.querySelector("select").focus();
  }

  form.addEventListener("change", (event) => {
    const target = event.target;
    if (target.name === "to") moved(target);
    else if (target === all) {
      restList.querySelectorAll("[data-model-file=no] select").forEach((select) => { select.value = all.value; });
      all.value = "";
    } else refresh();
    if (target.name === "result") {
      document.querySelectorAll("a[data-by]").forEach((link) => {
        const url = new URL(link.href);
        url.searchParams.set("result", target.value);
        link.href = url;
      });
    }
  });

  combine.addEventListener("click", () => {
    const [first, ...others] = boxes().filter((box) => box.querySelector("input[type=checkbox]").checked);
    others.forEach((box) => {
      [...box.querySelectorAll(".split-file")].forEach((row) => insert(first.querySelector("ul"), row));
    });
    first.querySelector("input[type=checkbox]").checked = false;
    refresh();
    title(first).focus();
    title(first).select();
  });

  refresh();
})();
