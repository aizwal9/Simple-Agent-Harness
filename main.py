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
        ts = s["ts"][:16].replace("T", " ") if s.get("ts") else "unknown"
        cwd = s.get("cwd", "")
        msgs = s.get("message_count", 0)
        comps = s.get("compaction_count", 0)
        comp_str = f" ({comps} compactions)" if comps else ""
        print(f"  {i}. {ts}  |  {msgs} msg{'s' if msgs != 1 else ''}{comp_str}  |  {cwd}")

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


def _handle_slash_command(cmd: str, agent: Agent) -> bool:
    """
    Handle special slash commands (/compact, /tokens, /help).
    Returns True if handled, False otherwise.
    """
    cmd_lower = cmd.lower().strip()

    if cmd_lower == "/help":
        print("\n\033[1mCommands:\033[0m")
        print("  \033[36m/compact\033[0m  - Manually summarize and compact older conversation turns")
        print("  \033[36m/tokens\033[0m   - View token usage stats and active message count")
        print("  \033[36m/help\033[0m     - Show this help message")
        print("  \033[36mexit\033[0m      - Exit the session\n")
        return True

    if cmd_lower in {"/tokens", "/status"}:
        stats = agent.get_token_usage()
        print(f"\n\033[1mSession Stats:\033[0m")
        print(f"  Session ID:       {agent.session.session_id}")
        print(f"  Active Messages:  {stats['message_count']}")
        print(f"  Estimated Tokens: ~{stats['estimated_tokens']:,}")
        print(f"  Auto-compact at:  ~{stats['auto_compact_threshold']:,} tokens\n")
        return True

    if cmd_lower == "/compact":
        stats_before = agent.get_token_usage()
        print(f"\nCurrent context: ~{stats_before['estimated_tokens']:,} tokens in {stats_before['message_count']} messages.")
        res = agent.compact(keep_recent_tokens=0)  # On manual compact, compact as much older context as possible
        if not res:
            print("\033[33mNot enough conversation history to compact yet (needs at least 2 conversational turns).\033[0m\n")
        else:
            print(f"\n\033[32m✔ Compaction Complete!\033[0m")
            print(f"  Summarized:   {res['messages_summarized']} turns")
            print(f"  Tokens:       ~{res['tokens_before']:,} -> ~{res['tokens_after']:,} (saved ~{res['tokens_saved']:,} tokens)")
            print(f"\n\033[1mSummary Preview:\033[0m\n{res['summary']}\n")
        return True

    return False


def main() -> None:
    print("Initializing agent...")

    session_id = _pick_session()

    agent = Agent(session_id=session_id)

    tool_names = list(agent.registry._handlers.keys())
    print(f"Tools: {', '.join(tool_names)}")
    print("\n=======================================================")
    print("Agent ready. Type 'exit' or 'quit' to stop, or /help for commands.")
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

            if user_input.startswith("/"):
                if _handle_slash_command(user_input, agent):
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
