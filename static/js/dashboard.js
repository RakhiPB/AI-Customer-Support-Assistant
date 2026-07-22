// dashboard.js — sidebar toggle for small screens + "New Chat" handling
// shared by dashboard.html (and reused conceptually by profile/settings).

document.addEventListener("DOMContentLoaded", function () {
  const toggle = document.getElementById("sidebarToggle");
  const sidebar = document.getElementById("appSidebar");

  if (toggle && sidebar) {
    toggle.addEventListener("click", function () {
      sidebar.classList.toggle("open");
    });

    document.addEventListener("click", function (e) {
      if (
        sidebar.classList.contains("open") &&
        !sidebar.contains(e.target) &&
        e.target !== toggle
      ) {
        sidebar.classList.remove("open");
      }
    });
  }

  // "New Chat" forms (sidebar + dashboard hero) create a conversation via
  // the API, then redirect straight into the chat page for it.
  document.querySelectorAll("#sidebarNewChatForm, #dashNewChatForm").forEach((form) => {
    form.addEventListener("submit", async function (e) {
      e.preventDefault();
      const btn = form.querySelector("button");
      const originalText = btn.textContent;
      btn.disabled = true;
      btn.textContent = "Starting…";

      try {
        const res = await fetch(form.action, { method: "POST" });
        const data = await res.json();
        if (data.ok) {
          window.location.href = `/chat/${data.conversation_id}`;
        } else {
          btn.disabled = false;
          btn.textContent = originalText;
        }
      } catch (err) {
        console.error("Failed to start a new chat:", err);
        btn.disabled = false;
        btn.textContent = originalText;
      }
    });
  });
});
