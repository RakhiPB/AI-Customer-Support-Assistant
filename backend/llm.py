"""
backend/llm.py
---------------
Configures the LangChain <-> Groq connection used by the web app, and
wraps invocation with error handling for auth/network/timeout failures.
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
from backend.utils import logger

_llm_instance = None


def get_llm() -> ChatGroq:
    """Lazily create and cache a single ChatGroq client for the app."""
    global _llm_instance

    if _llm_instance is None:
        if not config.is_configured():
            raise RuntimeError(
                "GROQ_API_KEY is not set. Add it to your .env file."
            )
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
    Send LangChain message objects to the Groq-backed LLM and return
    the plain-text reply, handling common failure modes gracefully.
    """
    try:
        llm = get_llm()
        response = llm.invoke(messages)
        return response.content.strip()

    except RuntimeError as exc:
        logger.error(str(exc))
        return (
            "I'm unable to connect to the AI service right now because the "
            "server isn't configured with a valid Groq API key. Please "
            "contact the site administrator."
        )

    except AuthenticationError:
        logger.error("Invalid Groq API key.")
        return (
            "I'm unable to connect to the AI service because the API key "
            "appears to be invalid. Please check the GROQ_API_KEY in .env."
        )

    except APITimeoutError:
        logger.error("Groq API request timed out.")
        return (
            "That took longer than expected to respond. Please check your "
            "connection and try again."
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
        return "The AI service returned an unexpected error. Please try again shortly."

    except Exception as exc:  # noqa: BLE001
        logger.exception("Unexpected error while calling the LLM: %s", exc)
        return "Something unexpected happened on my end. Please try again."
