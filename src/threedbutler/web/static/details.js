// Details page: "Add files" opens the file dialog; confirming it adds the files (SPEC-006 DET-11).
document.querySelectorAll("form.add-files").forEach((form) => {
  const input = form.querySelector("input[type=file]");
  form.querySelector("button").addEventListener("click", () => input.click());
  input.addEventListener("change", () => {
    if (input.files.length > 0) form.submit();
  });
});
