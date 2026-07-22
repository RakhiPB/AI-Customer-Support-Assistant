"""
main.py
-------
Entry point for the AI Customer Support Assistant.

Run with:
    python main.py

Type 'exit', 'quit', or 'bye' at any time to end the conversation.
"""

import sys

import config
from chat import ChatSession
from knowledge_base import load_knowledge_base
from utils import logger, print_banner, print_typing_response


def main() -> None:
    print_banner("AI Customer Support Assistant")
    print(
        "\nHi! I'm your virtual support assistant. How can I help you today?\n"
        "(Type 'exit', 'quit', or 'bye' to end the chat.)\n"
    )

    # Validate configuration up-front so failures are clear immediately.
    config.validate_config()

    knowledge_base = load_knowledge_base()
    if not knowledge_base or not knowledge_base.is_loaded():
        print(
            "[Warning] Knowledge base could not be loaded. "
            "I'll still try to help using general knowledge.\n"
        )
        logger.warning("Starting session without a loaded knowledge base.")

    session = ChatSession(knowledge_base)

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n\nAssistant: Goodbye! Have a great day.\n")
            break

        if not user_input:
            print("Assistant: I didn't catch that — could you type your question?\n")
            continue

        if user_input.lower() in config.EXIT_COMMANDS:
            print("\nAssistant: Thanks for reaching out! Have a wonderful day. Goodbye!\n")
            break

        reply = session.get_response(user_input)
        print_typing_response("Assistant:", reply)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001 - top-level safety net
        logger.exception("Fatal unhandled error: %s", exc)
        print(
            "\nA fatal error occurred and the application needs to close. "
            "Details have been written to assistant.log.\n"
        )
        sys.exit(1)
