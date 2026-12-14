/*
 * DET-13: warn before leaving a form with unsaved changes. Submitting the form
 * (saving) never warns. Browsers show their own wording for this question.
 * KEY-04: keyword chips; Enter or a comma turns the typed text into chips.
 */
(function () {
  "use strict";

  document.querySelectorAll("form[data-unsaved-warning]").forEach((form) => {
    let dirty = false;
    const markDirty = () => { dirty = true; };
    form.addEventListener("input", markDirty);
    form.addEventListener("submit", () => { dirty = false; });
    window.addEventListener("beforeunload", (event) => {
      if (!dirty) return;
      event.preventDefault();
      event.returnValue = "";
    });

    const editor = form.querySelector(".keyword-editor");
    if (!editor) return;
    const list = editor.querySelector("ul.chips");
    const input = editor.querySelector('input[name="new_keywords"]');

    function existing() {
      return Array.from(list.querySelectorAll('input[name="keywords"]')).map((i) => i.value.toLowerCase());
    }

    function addChip(text) {
      const name = text.replace(/\s+/g, " ").trim();
      if (!name || existing().includes(name.toLowerCase())) return;
      const item = document.createElement("li");
      item.className = "chip keyword";
      const hidden = document.createElement("input");
      hidden.type = "hidden"; hidden.name = "keywords"; hidden.value = name;
      const remove = document.createElement("button");
      remove.type = "button"; remove.className = "chip-remove";
      remove.setAttribute("aria-label", "Remove " + name); remove.textContent = "×";
      item.append(hidden, document.createTextNode(name + " "), remove);
      list.append(item);
      markDirty();
    }

    function takeInput() {
      input.value.split(",").forEach(addChip);
      input.value = "";
    }

    input.addEventListener("keydown", (event) => {
      if (event.key === "Enter") { event.preventDefault(); takeInput(); }
    });
    input.addEventListener("input", () => {
      if (input.value.includes(",")) takeInput();
    });
    list.addEventListener("click", (event) => {
      const button = event.target.closest(".chip-remove");
      if (!button) return;
      button.closest("li").remove();
      markDirty();
    });
  });
})();
