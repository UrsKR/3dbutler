// Grouping (SPEC-035, Q-133): typing in or choosing from a target's fields selects that target. On the document, so that
// it works in a dialog too (SPEC-061).
for (const type of ["focusin", "input", "change"]) {
  document.addEventListener(type, (event) => {
    if (!event.target.matches(".move-target input:not([type=radio]), .move-target select")) return;
    event.target.closest(".move-target").querySelector("input[type=radio]").checked = true;
  });
}
