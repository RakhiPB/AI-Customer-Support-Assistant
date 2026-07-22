"""
utils.py
--------
Helper utilities shared across the project:
    * Logging setup
    * Input validation
    * Safe-execution decorator for graceful error handling
"""

import functools
import logging
import os
import sys


def setup_logging(log_file: str = "assistant.log") -> logging.Logger:
    """
    Configure and return a logger that writes to both a log file
    and (at WARNING level and above) the console, so normal chat
    output stays clean.
    """
    logger = logging.getLogger("ai_support_assistant")
    logger.setLevel(logging.DEBUG)

    if logger.handlers:
        # Avoid attaching duplicate handlers if setup_logging is called twice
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


def validate_input(user_input: str) -> str:
    """
    Clean and validate raw user input.

    Returns the trimmed string. Raises ValueError if the input
    is empty after stripping whitespace.
    """
    if user_input is None:
        raise ValueError("empty_input")

    cleaned = user_input.strip()
    if not cleaned:
        raise ValueError("empty_input")

    return cleaned


def safe_run(default_message: str = "Something went wrong. Please try again."):
    """
    Decorator that wraps a function in a try/except block, logs any
    exception, and returns a friendly fallback message instead of
    letting the application crash.
    """

    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as exc:  # noqa: BLE001 - intentional broad catch
                logger.exception("Error in %s: %s", func.__name__, exc)
                return default_message

        return wrapper

    return decorator


def print_banner(title: str) -> None:
    """Print a simple decorative banner to the terminal."""
    width = max(len(title) + 4, 50)
    print("=" * width)
    print(title.center(width))
    print("=" * width)


def print_typing_response(prefix: str, message: str) -> None:
    """Print an assistant response with a consistent, readable prefix."""
    print(f"\n{prefix} {message}\n")
