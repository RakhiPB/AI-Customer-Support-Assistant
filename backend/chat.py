"""
backend/chat.py
----------------
Orchestrates a single conversation turn for the Flask web app:
    * Validates input
    * Classifies intent (with conversation context)
    * Retrieves relevant knowledge base information
    * Builds the full prompt and calls the LLM
    * Returns (reply, intent) for app.py to persist and send back to
      the browser

Unlike a long-running terminal session, the web app is stateless per
request: app.py loads recent history from SQLite, passes it in here,
and stores the new turn back to the database after this returns.
"""

from langchain_core.messages import HumanMessage, AIMessage

from backend.prompts import conversation_prompt
from backend.intent_classifier import classify_intent
from backend.knowledge_base import get_knowledge_base
from backend.llm import invoke_llm
from backend.utils import logger, safe_run, validate_input


def build_history_messages(db_messages):
    """
    Convert a list of {"role": "user"/"assistant", "content": ...} dicts
    (as stored in SQLite) into LangChain message objects.
    """
    history = []
    for msg in db_messages:
        if msg["role"] == "user":
            history.append(HumanMessage(content=msg["content"]))
        else:
            history.append(AIMessage(content=msg["content"]))
    return history


@safe_run(default_message=None)
def get_response(user_message: str, db_history, user_name: str = "there"):
    """
    Process one turn of the conversation.

    Parameters
    ----------
    user_message : str
        The latest raw user input from the chat widget.
    db_history : list[dict]
        Prior messages for this conversation, oldest first, each shaped
        like {"role": "user"|"assistant", "content": str}.
    user_name : str
        Display name of the logged-in customer, used to personalize tone.

    Returns
    -------
    tuple(str, str) | None
        (reply_text, detected_intent), or None if a fatal error occurred
        (safe_run will have already logged it; the caller should treat
        None as "please show a generic error").
    """
    try:
        clean_input = validate_input(user_message)
    except ValueError:
        return "I didn't quite catch that — could you type your question again?", "General Query"

    history_messages = build_history_messages(db_history)

    intent = classify_intent(clean_input, history_messages)

    kb = get_knowledge_base()
    if kb.is_loaded():
        knowledge_context = kb.retrieve(intent, clean_input)
    else:
        knowledge_context = (
            "Knowledge base is currently unavailable; answer helpfully using "
            "general customer support best practices and ask for any "
            "details you need."
        )

    formatted_messages = conversation_prompt.format_messages(
        user_name=user_name or "there",
        intent=intent,
        knowledge_context=knowledge_context,
        history=history_messages,
        input=clean_input,
    )

    reply = invoke_llm(formatted_messages)

    logger.debug("Intent=%s | User=%r | Reply=%r", intent, clean_input, reply)

    return reply, intent
