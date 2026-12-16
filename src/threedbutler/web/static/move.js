// Move page (SPEC-035, Q-133): typing in or choosing from a target's fields selects that target.
document.querySelectorAll(".move-target").forEach((section) => {
  const radio = section.querySelector("input[type=radio]");
  if (!radio) return;
  section.querySelectorAll("input:not([type=radio]), select").forEach((field) => {
    for (const event of ["focus", "input", "change"]) {
      field.addEventListener(event, () => { radio.checked = true; });
    }
  });
});
