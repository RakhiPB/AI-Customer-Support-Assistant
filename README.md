# NovaDesk — AI Customer Support Assistant (Web App)

A full **Flask web application** delivering an AI-powered customer support
assistant in the browser — built with **LangChain** and the **Groq API**,
styled like a real e-commerce support site (think Flipkart/Amazon/Myntra
support, not a bare chatbot demo).

Run `python app.py` and open **http://127.0.0.1:5000**.

---

## Overview

NovaDesk is a multi-page site with authentication, a dashboard, and a
ChatGPT-style chat interface. Every message sent in the chat is classified
into one of eleven customer-support intents, grounded against a JSON
knowledge base, and answered by a Groq-backed LLM through LangChain —
with full conversation memory and instructions to never repeat a response
verbatim.

---

## Features

- **Complete multi-page site**: homepage, sign in/up, dashboard, chat,
  profile, settings, about, contact, FAQ, and a custom 404/500 page.
- **Real authentication**: password hashing (Werkzeug), session-based
  login, protected routes via a `login_required` decorator.
- **Dashboard**: stats (conversations, messages sent), recent conversation
  list, and a quick view of every support category.
- **ChatGPT-style chat interface**: bubbles, avatars, timestamps, a typing
  animation, auto-resizing composer, Enter-to-send / Shift+Enter for a new
  line, Clear Chat, and New Chat.
- **Intent classification** into: Product Inquiry, Order Status, Shipping,
  Returns, Refunds, Warranty, Technical Support, Payment Issues, Account
  Issues, Complaints, General Query.
- **Knowledge-base grounded, non-repetitive responses** — the system
  prompt explicitly instructs the model to vary wording across repeated
  questions while keeping facts consistent.
- **SQLite persistence** for users, conversations, and messages
  (`instance/database.db`, created automatically on first run).
- **Robust error handling** — invalid API key, network/timeout errors,
  empty input, and a missing knowledge base are all handled gracefully,
  in both the backend and the chat UI.
- **Responsive, distinctive UI** — a navy-and-amber design system (not a
  Bootstrap template), with its own type scale, animated hero mock-chat,
  and a custom sidebar app shell for the logged-in experience.

---

## Folder Structure

```text
AI-Customer-Support-Assistant/
│
├── app.py                     # Flask app: routes, auth, chat API, error handlers
├── config.py                  # Environment variable loading & validation
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
├── LICENSE
│
├── templates/
│   ├── base.html              # Shared layout (nav, flash messages, footer)
│   ├── homepage.html
│   ├── signin.html
│   ├── signup.html
│   ├── dashboard.html
│   ├── chat.html
│   ├── profile.html
│   ├── settings.html
│   ├── about.html
│   ├── contact.html
│   ├── faq.html
│   ├── 404.html
│   └── partials/
│       ├── navbar.html
│       ├── footer.html
│       ├── flash.html
│       └── sidebar.html       # App-shell sidebar (dashboard/chat/profile/settings)
│
├── static/
│   ├── css/
│   │   ├── style.css          # Design tokens, nav, footer, buttons, forms
│   │   ├── homepage.css       # Landing page sections
│   │   ├── auth.css           # Sign in / Sign up split layout
│   │   ├── dashboard.css      # App shell: sidebar, topbar, dashboard, profile, settings
│   │   └── chat.css           # Chat bubbles, composer, typing animation
│   ├── js/
│   │   ├── homepage.js
│   │   ├── auth.js
│   │   ├── dashboard.js
│   │   └── chat.js
│   └── images/
│       ├── logo.svg           # Inline-SVG brand mark (see images/README.md)
│       └── README.md
│
├── backend/
│   ├── chat.py                # Orchestrates one conversation turn
│   ├── llm.py                 # LangChain + Groq client & error handling
│   ├── prompts.py              # System prompts & templates
│   ├── intent_classifier.py    # Intent detection (LLM + keyword fallback)
│   ├── knowledge_base.py       # Loads & retrieves data/knowledge.json
│   └── utils.py                 # Logging, validation, safe-execution decorator
│
├── data/
│   └── knowledge.json          # Predefined support knowledge base
│
└── instance/
    └── database.db             # SQLite database (created automatically)
```

> **Note on images**: the UI uses inline SVG for the logo, icons, and hero
> illustration instead of raster PNGs, so the interface renders crisply
> without needing placeholder image files. See `static/images/README.md`
> if you'd like to drop in your own `logo.png` / `hero.png` / `chatbot.png`.

---

## Technologies Used

- Python 3.14, Flask 3
- LangChain (`langchain`, `langchain-core`) + `langchain-groq`
- Groq API (fast LLM inference)
- SQLite (via Python's built-in `sqlite3`) for users, conversations, messages
- Jinja2 templates, vanilla HTML/CSS/JS (no frontend framework)
- `python-dotenv`, `Werkzeug` (password hashing)

---

## Installation

### 1. Extract the project and enter the folder

```bash
cd AI-Customer-Support-Assistant
```

### 2. Create a virtual environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

---

## Groq API Setup

1. Create a free account and API key at the [Groq Console](https://console.groq.com/keys).
2. Copy the environment template:

   ```bash
   # Windows
   copy .env.example .env

   # macOS / Linux
   cp .env.example .env
   ```

3. Open `.env` and set:

   ```env
   GROQ_API_KEY=your_actual_groq_api_key
   MODEL_NAME=llama-3.3-70b-versatile
   SECRET_KEY=some-long-random-string
   ```

---

## How to Run

```bash
python app.py
```

Then open your browser to:

```
http://127.0.0.1:5000
```

The SQLite database (`instance/database.db`) is created automatically the
first time you run the app. Create an account via **Sign Up**, and you'll
be redirected straight to the **Dashboard**, from which you can start a new
chat.

---

## Screenshots

Add your own screenshots after running the app locally — for example:

- Homepage hero and features section
- Sign up / sign in screens
- Dashboard with recent conversations
- The chat interface mid-conversation

(Placeholder note included in `static/images/README.md`.)

---

## Error Handling

The application is designed to never crash unexpectedly. It gracefully handles:

- Invalid or missing `GROQ_API_KEY` (clear in-chat message + server log)
- Network/connection failures reaching the Groq API
- Request timeouts
- Empty or whitespace-only chat input
- A missing or corrupted `data/knowledge.json`
- Duplicate email sign-ups, incorrect sign-in credentials, and password
  mismatches
- Unknown routes (custom 404 page) and unhandled server errors (custom
  500 page), both logged to `assistant.log`

---

## Future Improvements

- Real-time streaming of assistant responses token-by-token
- File/image attachments in the chat (e.g. photo of a damaged product)
- Admin view for reviewing flagged complaints across all users
- Email notifications for ticket-style escalations
- Multi-language support
- OAuth-based sign-in (Google/GitHub) alongside email/password

---

## License

This project is released under the [MIT License](LICENSE).
