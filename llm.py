"""
llm.py
------
Configures the LangChain <-> Groq connection used throughout the app.

Exposes a single function, get_llm(), that returns a ready-to-use
ChatGroq instance, plus a thin wrapper for invoking it with proper
error handling for network/timeout/authentication problems.
"""

from langchain_groq import ChatGroq
from groq import (
    APIConnectionError,
    APITimeoutError,
    AuthenticationError,
    RateLimitError,
    APIStatusError,
)

import config
from utils import logger, safe_run

_llm_instance = None


def get_llm() -> ChatGroq:
    """
    Lazily create and cache a single ChatGroq client for the whole
    application (avoids re-authenticating on every call).
    """
    global _llm_instance

    if _llm_instance is None:
        config.validate_config()
        _llm_instance = ChatGroq(
            api_key=config.GROQ_API_KEY,
            model=config.MODEL_NAME,
            temperature=config.LLM_TEMPERATURE,
            max_tokens=config.LLM_MAX_TOKENS,
            timeout=config.REQUEST_TIMEOUT,
        )

    return _llm_instance


def invoke_llm(messages) -> str:
    """
    Send a list of LangChain message objects to the Groq-backed LLM
    and return the plain-text response.

    Handles the most common failure modes so the rest of the app
    never has to deal with raw exceptions from the API client.
    """
    llm = get_llm()

    try:
        response = llm.invoke(messages)
        return response.content.strip()

    except AuthenticationError:
        logger.error("Invalid Groq API key.")
        return (
            "I'm unable to connect to the AI service because the API key "
            "appears to be invalid. Please check your GROQ_API_KEY in the .env file."
        )

    except APITimeoutError:
        logger.error("Groq API request timed out.")
        return (
            "The request took too long to respond. Please check your "
            "internet connection and try again."
        )

    except APIConnectionError:
        logger.error("Could not connect to the Groq API (network issue).")
        return (
            "I couldn't reach the AI service. Please check your internet "
            "connection and try again in a moment."
        )

    except RateLimitError:
        logger.error("Groq API rate limit exceeded.")
        return (
            "We're receiving too many requests right now. Please wait a "
            "few seconds and try again."
        )

    except APIStatusError as exc:
        logger.error("Groq API returned an error status: %s", exc)
        return (
            "The AI service returned an unexpected error. Please try again "
            "shortly."
        )

    except Exception as exc:  # noqa: BLE001 - final safety net
        logger.exception("Unexpected error while calling the LLM: %s", exc)
        return "Something unexpected happened on my end. Please try again."
