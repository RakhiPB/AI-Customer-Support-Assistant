"""
backend/intent_classifier.py
------------------------------
Classifies each customer message into exactly one predefined intent
category, using the Groq-backed LLM with conversation context. Falls
back to keyword matching if the LLM call fails.
"""

import re

from backend.prompts import intent_prompt, INTENT_CATEGORIES
from backend.llm import get_llm
from backend.utils import logger

_KEYWORD_MAP = {
    "Order Status": ["order status", "track", "tracking", "where is my order", "order id"],
    "Returns": ["return", "exchange", "send it back"],
    "Refunds": ["refund", "money back", "reimburse"],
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
    cleaned = raw_text.strip().strip('"').strip("'")
    cleaned = re.sub(r"^\W+|\W+$", "", cleaned)

    for category in INTENT_CATEGORIES:
        if cleaned.lower() == category.lower():
            return category
    for category in INTENT_CATEGORIES:
        if category.lower() in cleaned.lower():
            return category
    return "General Query"


def classify_intent(user_message: str, history_messages) -> str:
    """Determine the customer's intent for the given message."""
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
