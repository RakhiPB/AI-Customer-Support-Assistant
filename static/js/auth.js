// auth.js — lightweight client-side validation for signin/signup forms.
// Server-side validation in app.py remains the source of truth.

document.addEventListener("DOMContentLoaded", function () {
  const form = document.querySelector(".auth-form");
  if (!form) return;

  const password = form.querySelector("#password");
  const confirm = form.querySelector("#confirm_password");

  if (password && confirm) {
    const validateMatch = () => {
      if (confirm.value && password.value !== confirm.value) {
        confirm.setCustomValidity("Passwords do not match.");
      } else {
        confirm.setCustomValidity("");
      }
    };
    password.addEventListener("input", validateMatch);
    confirm.addEventListener("input", validateMatch);
  }

  form.addEventListener("submit", function () {
    const submitBtn = form.querySelector('button[type="submit"]');
    if (submitBtn) {
      submitBtn.disabled = true;
      submitBtn.textContent = "Please wait…";
    }
  });
});
