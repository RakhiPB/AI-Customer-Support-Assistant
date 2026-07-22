"""
app.py
------
Main Flask application for the AI Customer Support Assistant web app.

Run with:
    python app.py

Then open http://127.0.0.1:5000 in your browser.
"""

import sqlite3
from datetime import datetime
from functools import wraps

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    jsonify,
    flash,
    g,
)
from werkzeug.security import generate_password_hash, check_password_hash

import config
from backend.chat import get_response
from backend.knowledge_base import get_knowledge_base
from backend.utils import logger

app = Flask(__name__)
app.config["SECRET_KEY"] = config.SECRET_KEY

INTENT_CATEGORIES = [
    "Product Inquiry", "Order Status", "Shipping", "Returns", "Refunds",
    "Warranty", "Technical Support", "Payment Issues", "Account Issues",
    "Complaints", "General Query",
]

# ----------------------------------------------------------------------
# Database helpers
# ----------------------------------------------------------------------
import os

os.makedirs(config.INSTANCE_DIR, exist_ok=True)


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(config.DATABASE_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    conn = sqlite3.connect(config.DATABASE_PATH)
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL DEFAULT 'New Conversation',
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id INTEGER NOT NULL,
            role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
            content TEXT NOT NULL,
            intent TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (conversation_id) REFERENCES conversations (id) ON DELETE CASCADE
        );
        """
    )
    conn.commit()
    conn.close()


# ----------------------------------------------------------------------
# Auth helpers
# ----------------------------------------------------------------------
def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please sign in to continue.", "error")
            return redirect(url_for("signin", next=request.path))
        return view(*args, **kwargs)

    return wrapped


@app.context_processor
def inject_user():
    user = None
    if session.get("user_id"):
        user = {"id": session["user_id"], "name": session.get("user_name"), "email": session.get("user_email")}
    return {"current_user": user, "now_year": datetime.utcnow().year}


# ----------------------------------------------------------------------
# Public pages
# ----------------------------------------------------------------------
@app.route("/")
def homepage():
    return render_template("homepage.html")


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/faq")
def faq():
    return render_template("faq.html")


@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        message = request.form.get("message", "").strip()

        if not name or not email or not message:
            flash("Please fill in all fields before sending your message.", "error")
        else:
            logger.info("Contact form submission from %s <%s>", name, email)
            flash("Thanks for reaching out! Our team will get back to you shortly.", "success")
            return redirect(url_for("contact"))

    return render_template("contact.html")


# ----------------------------------------------------------------------
# Authentication
# ----------------------------------------------------------------------
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not name or not email or not password:
            flash("All fields are required.", "error")
            return render_template("signup.html")

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return render_template("signup.html")

        if len(password) < 6:
            flash("Password must be at least 6 characters long.", "error")
            return render_template("signup.html")

        db = get_db()
        existing = db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if existing:
            flash("An account with that email already exists. Please sign in instead.", "error")
            return render_template("signup.html")

        password_hash = generate_password_hash(password)
        db.execute(
            "INSERT INTO users (name, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
            (name, email, password_hash, datetime.utcnow().isoformat()),
        )
        db.commit()

        user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        session["user_id"] = user["id"]
        session["user_name"] = user["name"]
        session["user_email"] = user["email"]

        flash(f"Welcome, {name}! Your account has been created.", "success")
        return redirect(url_for("dashboard"))

    return render_template("signup.html")


@app.route("/signin", methods=["GET", "POST"])
def signin():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()

        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Invalid email or password. Please try again.", "error")
            return render_template("signin.html")

        session["user_id"] = user["id"]
        session["user_name"] = user["name"]
        session["user_email"] = user["email"]

        flash(f"Welcome back, {user['name']}!", "success")
        next_url = request.args.get("next") or url_for("dashboard")
        return redirect(next_url)

    return render_template("signin.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been signed out.", "success")
    return redirect(url_for("homepage"))


# ----------------------------------------------------------------------
# Dashboard / Profile / Settings
# ----------------------------------------------------------------------
@app.route("/dashboard")
@login_required
def dashboard():
    db = get_db()
    conversations = db.execute(
        "SELECT c.id, c.title, c.created_at, "
        "(SELECT content FROM messages m WHERE m.conversation_id = c.id ORDER BY m.id DESC LIMIT 1) AS last_message "
        "FROM conversations c WHERE c.user_id = ? ORDER BY c.created_at DESC LIMIT 10",
        (session["user_id"],),
    ).fetchall()

    total_conversations = db.execute(
        "SELECT COUNT(*) AS n FROM conversations WHERE user_id = ?", (session["user_id"],)
    ).fetchone()["n"]

    total_messages = db.execute(
        "SELECT COUNT(*) AS n FROM messages m JOIN conversations c ON m.conversation_id = c.id "
        "WHERE c.user_id = ? AND m.role = 'user'",
        (session["user_id"],),
    ).fetchone()["n"]

    return render_template(
        "dashboard.html",
        conversations=conversations,
        total_conversations=total_conversations,
        total_messages=total_messages,
        intent_categories=INTENT_CATEGORIES,
    )


@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    db = get_db()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()

        if not name or not email:
            flash("Name and email cannot be empty.", "error")
        else:
            existing = db.execute(
                "SELECT id FROM users WHERE email = ? AND id != ?", (email, session["user_id"])
            ).fetchone()
            if existing:
                flash("That email is already in use by another account.", "error")
            else:
                db.execute(
                    "UPDATE users SET name = ?, email = ? WHERE id = ?",
                    (name, email, session["user_id"]),
                )
                db.commit()
                session["user_name"] = name
                session["user_email"] = email
                flash("Profile updated successfully.", "success")

    user = db.execute("SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()
    return render_template("profile.html", user=user)


@app.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    db = get_db()

    if request.method == "POST":
        current_password = request.form.get("current_password", "")
        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")

        user = db.execute("SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()

        if not check_password_hash(user["password_hash"], current_password):
            flash("Current password is incorrect.", "error")
        elif len(new_password) < 6:
            flash("New password must be at least 6 characters long.", "error")
        elif new_password != confirm_password:
            flash("New passwords do not match.", "error")
        else:
            db.execute(
                "UPDATE users SET password_hash = ? WHERE id = ?",
                (generate_password_hash(new_password), session["user_id"]),
            )
            db.commit()
            flash("Password updated successfully.", "success")

    return render_template("settings.html")


# ----------------------------------------------------------------------
# Chat page + API
# ----------------------------------------------------------------------
@app.route("/chat")
@app.route("/chat/<int:conversation_id>")
@login_required
def chat_page(conversation_id=None):
    db = get_db()

    if conversation_id is not None:
        convo = db.execute(
            "SELECT * FROM conversations WHERE id = ? AND user_id = ?",
            (conversation_id, session["user_id"]),
        ).fetchone()
        if convo is None:
            flash("Conversation not found.", "error")
            return redirect(url_for("chat_page"))
    else:
        convo = db.execute(
            "SELECT * FROM conversations WHERE user_id = ? ORDER BY created_at DESC LIMIT 1",
            (session["user_id"],),
        ).fetchone()

        if convo is None:
            cur = db.execute(
                "INSERT INTO conversations (user_id, title, created_at) VALUES (?, ?, ?)",
                (session["user_id"], "New Conversation", datetime.utcnow().isoformat()),
            )
            db.commit()
            convo = db.execute("SELECT * FROM conversations WHERE id = ?", (cur.lastrowid,)).fetchone()

    messages = db.execute(
        "SELECT * FROM messages WHERE conversation_id = ? ORDER BY id ASC", (convo["id"],)
    ).fetchall()

    conversations = db.execute(
        "SELECT id, title, created_at FROM conversations WHERE user_id = ? ORDER BY created_at DESC",
        (session["user_id"],),
    ).fetchall()

    return render_template(
        "chat.html",
        conversation=convo,
        messages=messages,
        conversations=conversations,
        intent_categories=INTENT_CATEGORIES,
    )


@app.route("/api/chat/new", methods=["POST"])
@login_required
def api_new_conversation():
    db = get_db()
    cur = db.execute(
        "INSERT INTO conversations (user_id, title, created_at) VALUES (?, ?, ?)",
        (session["user_id"], "New Conversation", datetime.utcnow().isoformat()),
    )
    db.commit()
    return jsonify({"ok": True, "conversation_id": cur.lastrowid})


@app.route("/api/chat/<int:conversation_id>/clear", methods=["POST"])
@login_required
def api_clear_conversation(conversation_id):
    db = get_db()
    convo = db.execute(
        "SELECT id FROM conversations WHERE id = ? AND user_id = ?",
        (conversation_id, session["user_id"]),
    ).fetchone()
    if convo is None:
        return jsonify({"ok": False, "error": "Conversation not found."}), 404

    db.execute("DELETE FROM messages WHERE conversation_id = ?", (conversation_id,))
    db.execute("UPDATE conversations SET title = ? WHERE id = ?", ("New Conversation", conversation_id))
    db.commit()
    return jsonify({"ok": True})


@app.route("/api/chat/<int:conversation_id>/message", methods=["POST"])
@login_required
def api_send_message(conversation_id):
    db = get_db()
    convo = db.execute(
        "SELECT * FROM conversations WHERE id = ? AND user_id = ?",
        (conversation_id, session["user_id"]),
    ).fetchone()
    if convo is None:
        return jsonify({"ok": False, "error": "Conversation not found."}), 404

    payload = request.get_json(silent=True) or {}
    user_message = (payload.get("message") or "").strip()

    if not user_message:
        return jsonify({"ok": False, "error": "Message cannot be empty."}), 400

    try:
        prior_rows = db.execute(
            "SELECT role, content FROM messages WHERE conversation_id = ? ORDER BY id ASC "
            "LIMIT ?",
            (conversation_id, config.MAX_HISTORY_TURNS * 2),
        ).fetchall()
        db_history = [{"role": row["role"], "content": row["content"]} for row in prior_rows]

        result = get_response(user_message, db_history, user_name=session.get("user_name"))

        if result is None:
            reply, intent = (
                "I'm having trouble processing that right now. Please try again in a moment.",
                "General Query",
            )
        else:
            reply, intent = result

        now = datetime.utcnow().isoformat()
        db.execute(
            "INSERT INTO messages (conversation_id, role, content, intent, created_at) VALUES (?, 'user', ?, ?, ?)",
            (conversation_id, user_message, intent, now),
        )
        db.execute(
            "INSERT INTO messages (conversation_id, role, content, intent, created_at) VALUES (?, 'assistant', ?, ?, ?)",
            (conversation_id, reply, intent, now),
        )

        # Auto-title new conversations from the first message
        if convo["title"] == "New Conversation":
            title = user_message[:48] + ("…" if len(user_message) > 48 else "")
            db.execute("UPDATE conversations SET title = ? WHERE id = ?", (title, conversation_id))

        db.commit()

        return jsonify({"ok": True, "reply": reply, "intent": intent, "timestamp": now})

    except Exception as exc:  # noqa: BLE001
        logger.exception("Fatal error handling chat message: %s", exc)
        return jsonify({
            "ok": False,
            "error": "Something went wrong while generating a response. Please try again.",
        }), 500


# ----------------------------------------------------------------------
# Error handlers
# ----------------------------------------------------------------------
@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404


@app.errorhandler(500)
def server_error(e):
    logger.exception("Unhandled server error: %s", e)
    return render_template("404.html", server_error=True), 500


if __name__ == "__main__":
    init_db()
    if not get_knowledge_base().is_loaded():
        logger.warning("Knowledge base failed to load at startup; check data/knowledge.json.")
    if not config.is_configured():
        print(
            "\n[Warning] GROQ_API_KEY is not set. Copy .env.example to .env and add your key "
            "before using the chat assistant.\n"
        )
    app.run(host=config.FLASK_HOST, port=config.FLASK_PORT, debug=config.FLASK_DEBUG)
