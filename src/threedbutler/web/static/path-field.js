// SPEC-048 DEP-13: below a category path field, say while typing what saving will use and create; a path that
// would be refused shows the reason and disables the form's main button. The server checks again when saving.
document.querySelectorAll("input[data-path-field]").forEach((field) => {
  const status = document.getElementById(field.getAttribute("aria-describedby"));
  const form = field.form;
  const button = form && form.querySelector("button[type=submit].primary");
  const target = field.closest(".move-target")?.querySelector("input[type=radio]");  // the move page (SPEC-035)
  let problem = status && status.classList.contains("path-error");
  let timer = null;
  let asked = 0;

  const update = () => {
    if (!button) return;
    const counts = !field.disabled && (!target || target.checked);
    button.disabled = Boolean(problem && counts);
  };

  const ask = async () => {
    const number = ++asked;
    try {
      const level = field.dataset.describeLevel;  // the Rename or move page (DEP-08, DEP-09)
      const query = `path=${encodeURIComponent(field.value)}` + (level ? `&level=${encodeURIComponent(level)}` : "");
      const response = await fetch(`/categories/describe?${query}`);
      const data = await response.json();
      if (number !== asked || !status) return;  // an answer to an older text
      problem = Boolean(data.error);
      status.textContent = data.error || data.text;
      status.classList.toggle("path-error", problem);
    } catch {
      problem = false;  // no answer: the server checks when saving
    }
    update();
  };

  field.addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(ask, 200);
  });
  form?.querySelectorAll("input[type=radio], select[data-group-choice]").forEach((choice) =>
    choice.addEventListener("change", () => setTimeout(update)));  // after group-choice.js and move.js
  update();
});
