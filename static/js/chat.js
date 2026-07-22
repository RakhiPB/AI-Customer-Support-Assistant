// chat.js — drives the chat interface: sending messages, rendering
// bubbles, typing indicator, clear/new chat actions.

document.addEventListener("DOMContentLoaded", function () {
  const chatMain = document.querySelector(".chat-main");
  if (!chatMain) return;

  const conversationId = chatMain.dataset.conversationId;
  const chatWindow = document.getElementById("chatWindow");
  const composer = document.getElementById("chatComposer");
  const input = document.getElementById("chatInput");
  const sendBtn = document.getElementById("chatSendBtn");
  const clearBtn = document.getElementById("clearChatBtn");
  const newChatBtn = document.getElementById("newChatBtn");
  const emptyState = document.getElementById("chatEmptyState");

  const currentUserInitial =
    (document.querySelector(".sidebar-avatar")?.textContent || "U").trim();

  function scrollToBottom() {
    chatWindow.scrollTop = chatWindow.scrollHeight;
  }

  function formatTime(date) {
    return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  }

  function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
  }

  function removeEmptyState() {
    if (emptyState) emptyState.remove();
  }

  function appendUserMessage(text) {
    removeEmptyState();
    const row = document.createElement("div");
    row.className = "chat-msg chat-msg-user";
    row.innerHTML = `
      <div class="chat-avatar chat-avatar-user">${escapeHtml(currentUserInitial)}</div>
      <div class="chat-bubble-wrap">
        <div class="chat-bubble">${escapeHtml(text)}</div>
        <span class="chat-timestamp">${formatTime(new Date())}</span>
      </div>`;
    chatWindow.appendChild(row);
    scrollToBottom();
  }

  function appendTypingIndicator() {
    const row = document.createElement("div");
    row.className = "chat-msg chat-msg-assistant";
    row.id = "typingRow";
    row.innerHTML = `
      <div class="chat-avatar chat-avatar-assistant">🤖</div>
      <div class="chat-bubble-wrap">
        <div class="chat-typing-bubble"><span></span><span></span><span></span></div>
      </div>`;
    chatWindow.appendChild(row);
    scrollToBottom();
  }

  function removeTypingIndicator() {
    const row = document.getElementById("typingRow");
    if (row) row.remove();
  }

  function appendAssistantMessage(text, intent) {
    const row = document.createElement("div");
    row.className = "chat-msg chat-msg-assistant";
    row.innerHTML = `
      <div class="chat-avatar chat-avatar-assistant">🤖</div>
      <div class="chat-bubble-wrap">
        ${intent ? `<span class="chat-intent-tag">${escapeHtml(intent)}</span>` : ""}
        <div class="chat-bubble">${escapeHtml(text)}</div>
        <span class="chat-timestamp">${formatTime(new Date())}</span>
      </div>`;
    chatWindow.appendChild(row);
    scrollToBottom();
  }

  function appendErrorMessage(text) {
    appendAssistantMessage(text, null);
  }

  async function sendMessage(text) {
    if (!text.trim()) return;

    appendUserMessage(text);
    input.value = "";
    autoResize();
    sendBtn.disabled = true;
    appendTypingIndicator();

    try {
      const res = await fetch(`/api/chat/${conversationId}/message`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text }),
      });
      const data = await res.json();

      removeTypingIndicator();

      if (data.ok) {
        appendAssistantMessage(data.reply, data.intent);
        // Update the topbar title the first time a conversation is titled
        const titleEl = document.querySelector(".chat-topbar-info .app-topbar-title");
        if (titleEl && titleEl.textContent.trim() === "New Conversation") {
          titleEl.textContent = text.length > 48 ? text.slice(0, 48) + "…" : text;
        }
      } else {
        appendErrorMessage(data.error || "Something went wrong. Please try again.");
      }
    } catch (err) {
      console.error("Chat request failed:", err);
      removeTypingIndicator();
      appendErrorMessage(
        "I couldn't reach the server. Please check your connection and try again."
      );
    } finally {
      sendBtn.disabled = false;
      input.focus();
    }
  }

  function autoResize() {
    input.style.height = "auto";
    input.style.height = Math.min(input.scrollHeight, 160) + "px";
  }

  input?.addEventListener("input", autoResize);

  input?.addEventListener("keydown", function (e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      composer.requestSubmit();
    }
  });

  composer?.addEventListener("submit", function (e) {
    e.preventDefault();
    sendMessage(input.value);
  });

  document.querySelectorAll(".chat-suggestion").forEach((btn) => {
    btn.addEventListener("click", function () {
      sendMessage(btn.textContent.trim());
    });
  });

  clearBtn?.addEventListener("click", async function () {
    if (!confirm("Clear this entire conversation? This cannot be undone.")) return;
    try {
      const res = await fetch(`/api/chat/${conversationId}/clear`, { method: "POST" });
      const data = await res.json();
      if (data.ok) {
        window.location.reload();
      }
    } catch (err) {
      console.error("Failed to clear conversation:", err);
    }
  });

  newChatBtn?.addEventListener("click", async function () {
    try {
      const res = await fetch("/api/chat/new", { method: "POST" });
      const data = await res.json();
      if (data.ok) {
        window.location.href = `/chat/${data.conversation_id}`;
      }
    } catch (err) {
      console.error("Failed to start a new chat:", err);
    }
  });

  scrollToBottom();
  input?.focus();
});
