"""
intent_classifier.py
---------------------
Classifies each customer message into exactly one predefined intent
category, using the Groq-backed LLM for context-aware classification
(so short follow-ups like "still broken" inherit the right intent from
earlier in the conversation).

Falls back to a lightweight keyword matcher if the LLM call fails for
any reason, so the app can keep running even during an outage.
"""

import re

from prompts import intent_prompt, INTENT_CATEGORIES
from llm import get_llm
from utils import logger, safe_run

# Simple keyword fallback map, used only if the LLM is unavailable.
_KEYWORD_MAP = {
    "Order Status": ["order status", "track", "tracking", "where is my order", "order id"],
    "Returns & Refunds": ["return", "refund", "money back", "exchange"],
    "Technical Support": ["not working", "won't turn on", "wont turn on", "error", "bug", "crash", "not turning on"],
    "Payment Issues": ["payment failed", "charged twice", "billing", "credit card", "declined"],
    "Shipping": ["shipping", "delivery", "delayed", "courier", "dispatch"],
    "Warranty": ["warranty", "guarantee"],
    "Account Issues": ["account locked", "can't log in", "cant log in", "password", "login"],
    "Complaints": ["complaint", "unhappy", "disappointed", "terrible", "worst", "angry"],
    "Product Inquiry": ["specs", "specification", "price", "does it come", "available in"],
}


def _keyword_fallback(message: str) -> str:
    lowered = message.lower()
    for intent, keywords in _KEYWORD_MAP.items():
        if any(keyword in lowered for keyword in keywords):
            return intent
    return "General Query"


def _normalize_intent(raw_text: str) -> str:
    """Map the LLM's raw output to one of the exact allowed categories."""
    cleaned = raw_text.strip().strip('"').strip("'")
    cleaned = re.sub(r"^\W+|\W+$", "", cleaned)

    for category in INTENT_CATEGORIES:
        if cleaned.lower() == category.lower():
            return category

    # Loose containment match as a second attempt
    for category in INTENT_CATEGORIES:
        if category.lower() in cleaned.lower():
            return category

    return "General Query"


@safe_run(default_message="General Query")
def classify_intent(user_message: str, history_messages) -> str:
    """
    Determine the customer's intent for the given message.

    Parameters
    ----------
    user_message : str
        The latest raw user input.
    history_messages : list
        LangChain message objects representing prior conversation turns
        (used so short follow-ups are classified with context).

    Returns
    -------
    str
        One of the values in prompts.INTENT_CATEGORIES.
    """
    try:
        llm = get_llm()
        formatted = intent_prompt.format_messages(
            categories="\n".join(f"- {c}" for c in INTENT_CATEGORIES),
            history=history_messages,
            input=user_message,
        )
        result = llm.invoke(formatted)
        intent = _normalize_intent(result.content)
        logger.debug("Classified intent for %r -> %s", user_message, intent)
        return intent

    except Exception as exc:  # noqa: BLE001
        logger.warning("Intent classification via LLM failed (%s); using keyword fallback.", exc)
        return _keyword_fallback(user_message)
