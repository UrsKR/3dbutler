/*
 * Pages notice when 3D Butler has stopped (SPEC-016 LCH-14) and quitting keeps the page (LCH-08, Q-174).
 * Every few seconds, and when the window gets focus, the page asks /api/health. If there is no
 * answer, a notice covers the page; when a newly started 3D Butler answers (another instance), the
 * notice offers "Reload". Nothing reloads by itself, so unsaved input stays. If the same instance
 * answers again (e.g. after the computer slept), the notice simply goes away.
 */
(function () {
  "use strict";

  const STOPPED = "3D Butler has stopped. Start it again to continue.";
  const AGAIN = "3D Butler is running again.";
  const body = document.body;
  const instance = body.dataset.instance;
  const interval = Number(body.dataset.livenessInterval) || 5000;
  let notice = null;
  let quitting = false;  // after "Quit", the stopping server may still answer for a moment
  let checking = false;

  function show(running) {
    if (!notice) {
      notice = document.createElement("dialog");
      notice.className = "app-dialog liveness-notice";
      notice.setAttribute("aria-labelledby", "liveness-title");
      notice.addEventListener("cancel", (event) => event.preventDefault());  // cannot be dismissed
      const title = document.createElement("h2");
      title.id = "liveness-title";
      title.textContent = "3D Butler";
      const text = document.createElement("p");
      text.setAttribute("role", "status");
      const buttons = document.createElement("div");
      buttons.className = "buttons";
      const reload = document.createElement("button");
      reload.type = "button";
      reload.className = "primary";
      reload.textContent = "Reload";
      reload.addEventListener("click", () => window.location.reload());
      buttons.append(reload);
      notice.append(title, text, buttons);
      document.querySelectorAll("dialog[open]").forEach((d) => d.close());
      window.threedbutler.showKeys(notice);  // SPEC-061 DLG-08
      body.append(notice);
      notice.showModal();
    }
    notice.querySelector("p").textContent = running ? AGAIN : STOPPED;
    notice.querySelector(".buttons").hidden = !running;
    if (running) notice.querySelector("button").focus();
  }

  function hide() {
    if (notice) {
      notice.close();
      notice.remove();
      notice = null;
    }
  }

  async function check() {
    if (checking) return;
    checking = true;
    try {
      const response = await fetch("/api/health", { cache: "no-store" });
      const answer = await response.json();
      if (answer.instance !== instance) show(true);
      else if (!quitting) hide();
    } catch (error) {
      show(false);
    } finally {
      checking = false;
    }
  }

  window.setInterval(check, interval);
  window.addEventListener("focus", check);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) check(); });

  // LCH-08: after the confirmation (confirm.js), quit in the background and keep the page.
  document.addEventListener("submit", (event) => {
    const form = event.target;
    if (event.defaultPrevented || form.getAttribute("action") !== "/quit") return;
    event.preventDefault();
    quitting = true;
    show(false);
    fetch("/quit", { method: "POST" }).catch(() => {});
  });
})();
