// homepage.js — small progressive-enhancement touches for the landing page.

document.addEventListener("DOMContentLoaded", function () {
  // Restart the mock chat animation in a loop so it doesn't sit static
  // for visitors who linger on the page.
  const mockBody = document.getElementById("mockChatBody");
  if (mockBody) {
    const messages = mockBody.querySelectorAll(".mock-msg");
    const cycleMs = 5200;

    setInterval(() => {
      messages.forEach((el) => {
        el.style.animation = "none";
        // Force reflow so the animation can be reapplied
        void el.offsetWidth;
        el.style.animation = "";
      });
    }, cycleMs);
  }

  // Smooth-scroll for in-page anchor links (e.g. footer -> #features)
  document.querySelectorAll('a[href*="#"]').forEach((link) => {
    const url = new URL(link.href, window.location.href);
    if (url.pathname === window.location.pathname && url.hash) {
      link.addEventListener("click", function (e) {
        const target = document.querySelector(url.hash);
        if (target) {
          e.preventDefault();
          target.scrollIntoView({ behavior: "smooth", block: "start" });
        }
      });
    }
  });
});
