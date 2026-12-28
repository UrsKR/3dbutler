/* SET-44: the hint that points to "Add" goes away for good with "Close", Escape or when "Add" is opened. */
(function () {
  "use strict";

  const hint = document.querySelector(".points-to-add");
  const address = new URL(location.href);
  address.searchParams.delete("hint");
  history.replaceState(history.state, "", address);  // not again when the page is loaded again

  hint.querySelector("a").addEventListener("click", (event) => {
    event.preventDefault();
    hint.remove();
  });
  document.querySelector("details.menu").addEventListener("toggle", () => hint.remove());
  document.addEventListener("keydown", (event) => {  // before the box "How your library is organized"
    if (event.key !== "Escape" || event.defaultPrevented || !hint.isConnected || document.querySelector("dialog[open]")) return;
    event.preventDefault();
    hint.remove();
  });
})();
