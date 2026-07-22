"""
chat.py
-------
Controls the overall conversation flow:
    * Keeps track of conversation history for context
    * Classifies intent for each new message
    * Retrieves relevant knowledge base information
    * Builds the prompt and calls the LLM through llm.py
    * Returns the assistant's reply to main.py for display
"""

from langchain_core.messages import HumanMessage, AIMessage

import config
from prompts import conversation_prompt
from intent_classifier import classify_intent
from knowledge_base import KnowledgeBase
from llm import invoke_llm
from utils import logger, safe_run, validate_input


class ChatSession:
    """
    Represents a single, in-memory conversation session with a customer.
    History is kept only for the lifetime of the running process, as
    required (no persistence needed between runs).
    """

    def __init__(self, knowledge_base: KnowledgeBase):
        self.history = []  # list of HumanMessage / AIMessage
        self.knowledge_base = knowledge_base
        self.last_intent = "General Query"

    def _trim_history(self) -> None:
        """Keep only the most recent N turns to bound prompt size."""
        max_messages = config.MAX_HISTORY_TURNS * 2  # user + assistant per turn
        if len(self.history) > max_messages:
            self.history = self.history[-max_messages:]

    @safe_run(
        default_message=(
            "I'm having trouble processing that right now. Could you please "
            "try rephrasing your message?"
        )
    )
    def get_response(self, raw_user_input: str) -> str:
        """
        Process one turn of the conversation and return the assistant's
        natural-language reply.
        """
        # 1. Validate input
        try:
            user_input = validate_input(raw_user_input)
        except ValueError:
            return "I didn't quite catch that — could you type your question again?"

        # 2. Classify intent using conversation context
        intent = classify_intent(user_input, self.history)
        self.last_intent = intent

        # 3. Retrieve relevant knowledge base context
        if self.knowledge_base and self.knowledge_base.is_loaded():
            knowledge_context = self.knowledge_base.retrieve(intent, user_input)
        else:
            knowledge_context = (
                "Knowledge base is currently unavailable; answer helpfully "
                "using general customer support best practices and ask for "
                "any details you need."
            )

        # 4. Build the full prompt (system + history + new input)
        formatted_messages = conversation_prompt.format_messages(
            intent=intent,
            knowledge_context=knowledge_context,
            history=self.history,
            input=user_input,
        )

        # 5. Call the LLM
        reply = invoke_llm(formatted_messages)

        # 6. Update history
        self.history.append(HumanMessage(content=user_input))
        self.history.append(AIMessage(content=reply))
        self._trim_history()

        logger.debug("Intent=%s | User=%r | Reply=%r", intent, user_input, reply)

        return reply
