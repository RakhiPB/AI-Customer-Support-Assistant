"""
backend/utils.py
-----------------
Shared helpers: logging setup, input validation, and a safe-execution
decorator so AI/backend errors never crash a Flask request.
"""

import functools
import logging
import os
import sys


def setup_logging(log_file: str = "assistant.log") -> logging.Logger:
    logger = logging.getLogger("ai_support_assistant")
    logger.setLevel(logging.DEBUG)

    if logger.handlers:
        return logger

    log_dir = os.path.dirname(log_file)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    )

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.WARNING)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    return logger


logger = setup_logging()


def validate_input(user_input) -> str:
    """Clean and validate raw chat input. Raises ValueError if empty."""
    if user_input is None:
        raise ValueError("empty_input")
    cleaned = str(user_input).strip()
    if not cleaned:
        raise ValueError("empty_input")
    if len(cleaned) > 2000:
        cleaned = cleaned[:2000]
    return cleaned


def safe_run(default_message: str = "Something went wrong. Please try again."):
    """Decorator: catch exceptions, log them, return a fallback value."""

    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as exc:  # noqa: BLE001
                logger.exception("Error in %s: %s", func.__name__, exc)
                return default_message

        return wrapper

    return decorator
