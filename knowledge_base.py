"""
knowledge_base.py
------------------
Loads the JSON knowledge base and retrieves the most relevant snippets
for a given intent + query, to ground the LLM's response and reduce
hallucination.
"""

import json
import os
import random
import re

import config
from utils import logger, safe_run

_STOPWORDS = {
    "the", "a", "an", "is", "are", "my", "i", "to", "for", "of", "on",
    "in", "and", "it", "this", "that", "was", "with", "me", "please",
    "can", "you", "do", "does", "have", "has", "not", "how",
}


class KnowledgeBase:
    """In-memory wrapper around data/knowledge.json."""

    def __init__(self, path: str = None):
        self.path = path or config.KNOWLEDGE_BASE_PATH
        self.data = {}
        self._load()

    def _load(self) -> None:
        if not os.path.exists(self.path):
            logger.error("Knowledge base file not found at %s", self.path)
            self.data = {}
            return

        try:
            with open(self.path, "r", encoding="utf-8") as f:
                self.data = json.load(f)
        except (json.JSONDecodeError, OSError) as exc:
            logger.error("Failed to load knowledge base: %s", exc)
            self.data = {}

    def is_loaded(self) -> bool:
        return bool(self.data)

    def get_category(self, intent: str) -> dict:
        return self.data.get(intent, {})

    @staticmethod
    def _keywords(text: str):
        words = re.findall(r"[a-zA-Z']+", text.lower())
        return [w for w in words if w not in _STOPWORDS and len(w) > 2]

    def retrieve(self, intent: str, query: str, max_items: int = 3) -> str:
        """
        Return a short block of the most relevant knowledge base text
        for the given intent, ranked loosely by keyword overlap with
        the user's query. Falls back to the category's general info
        if nothing scores well, and to the General Query bucket if the
        intent itself is unknown.
        """
        if not self.is_loaded():
            return "No knowledge base information is currently available."

        category = self.get_category(intent) or self.get_category("General Query")
        if not category:
            return "No specific information found for this topic."

        candidates = []
        for value in category.values():
            if isinstance(value, list):
                candidates.extend(value)

        if not candidates:
            return "No specific information found for this topic."

        query_keywords = set(self._keywords(query))

        def score(sentence: str) -> int:
            sentence_keywords = set(self._keywords(sentence))
            return len(query_keywords & sentence_keywords)

        ranked = sorted(candidates, key=score, reverse=True)
        top_scoring = [c for c in ranked if score(c) > 0]

        if top_scoring:
            selected = top_scoring[:max_items]
        else:
            # Nothing matched keywords closely; give a random helpful sample
            # so responses still vary across repeated similar questions.
            selected = random.sample(candidates, k=min(max_items, len(candidates)))

        return "\n".join(f"- {item}" for item in selected)


@safe_run(default_message=None)
def load_knowledge_base() -> KnowledgeBase:
    return KnowledgeBase()
