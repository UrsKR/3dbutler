// New model and Import folder (SPEC-035 MEM-04): while a group is chosen, the category fields are not used and
// are disabled.
document.querySelectorAll("select[data-group-choice]").forEach((select) => {
  const form = select.form;
  const fields = ["category", "subcategory"].map((name) => form.querySelector(`input[name=${name}]`)).filter(Boolean);
  const update = () => fields.forEach((field) => { field.disabled = select.value !== ""; });
  select.addEventListener("change", update);
  update();
});
