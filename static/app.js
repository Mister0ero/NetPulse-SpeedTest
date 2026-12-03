(() => {
  "use strict";
  const form = document.getElementById("test-form");
  const button = document.getElementById("run-button");
  const message = document.getElementById("progress-message");
  if (!form || !button) return;

  form.addEventListener("submit", () => {
    button.disabled = true;
    const label = button.querySelector(".button-label");
    if (label) label.textContent = "TEST EN COURS…";
    if (message) message.textContent = "Mesure en cours. Ne fermez pas cette page.";
  });
})();
