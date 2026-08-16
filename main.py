"""
main.py — entry point for the Simple Agent Harness.

Run:
    python main.py
"""

import os
import sys
from simple_agent.agent import Agent
from simple_agent.session_manager import SessionManager


def _pick_session() -> str | None:
    """
    Show recent sessions and let the user choose to resume one or start fresh.
    Returns a session_id to resume, or None to start fresh.
    """
    sessions = SessionManager.list_sessions(limit=5)
    if not sessions:
        return None

    print("\nRecent sessions:")
    for i, s in enumerate(sessions, 1):
        # Format: "  1. 2026-08-21 13:06  |  12 msgs  |  /Users/..."
        ts = s["ts"][:16].replace("T", " ") if s.get("ts") else "unknown"
        cwd = s.get("cwd", "")
        msgs = s.get("message_count", 0)
        print(f"  {i}. {ts}  |  {msgs} msg{'s' if msgs != 1 else ''}  |  {cwd}")

    print(f"  {len(sessions) + 1}. Start a new session")
    print()

    while True:
        try:
            raw = input(f"Choose [1-{len(sessions) + 1}] (default: new): ").strip()
        except (EOFError, KeyboardInterrupt):
            return None

        if not raw:
            return None

        try:
            choice = int(raw)
        except ValueError:
            print("Enter a number.")
            continue

        if 1 <= choice <= len(sessions):
            return sessions[choice - 1]["session_id"]
        if choice == len(sessions) + 1:
            return None
        print(f"Enter a number between 1 and {len(sessions) + 1}.")


def main() -> None:
    print("Initializing agent...")

    session_id = _pick_session()

    agent = Agent(session_id=session_id)

    tool_names = list(agent.registry._handlers.keys())
    print(f"Tools: {', '.join(tool_names)}")
    print("\n=======================================================")
    print("Agent ready. Type 'exit' or 'quit' to stop.")
    print(f"Session file: ~/.simple_agent/sessions/{agent.session.session_id}.jsonl")
    print("=======================================================\n")

    while True:
        try:
            user_input = input("You: ").strip()

            if user_input.lower() in {"exit", "quit"}:
                print("Goodbye!")
                break

            if not user_input:
                continue

            agent.send_message(user_input)
            print()

        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except Exception as e:
            print(f"\033[31mError: {e}\033[0m\n")


if __name__ == "__main__":
    main()
