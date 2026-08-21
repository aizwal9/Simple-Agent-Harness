"""
main.py — entry point for the Simple Agent Harness with Rich UI.

Run:
    python main.py
"""

import sys
from simple_agent.agent import Agent
from simple_agent.session_manager import SessionManager
from simple_agent.ui import (
    console,
    print_banner,
    render_session_picker,
    render_session_stats,
    render_compaction,
)


def _handle_slash_command(cmd: str, agent: Agent) -> bool:
    """
    Handle special slash commands (/compact, /tokens, /help).
    Returns True if handled, False otherwise.
    """
    cmd_lower = cmd.lower().strip()

    if cmd_lower == "/help":
        console.print("\n[bold cyan]Available Commands:[/bold cyan]")
        console.print("  [bold yellow]/compact[/bold yellow]  - Summarize older turns and reduce context tokens")
        console.print("  [bold yellow]/tokens[/bold yellow]   - View active message turns, tokens, and context usage")
        console.print("  [bold yellow]/help[/bold yellow]     - Show this help menu")
        console.print("  [bold yellow]exit[/bold yellow]      - Exit the session\n")
        return True

    if cmd_lower in {"/tokens", "/status"}:
        stats = agent.get_token_usage()
        render_session_stats(stats, agent.session.session_id)
        return True

    if cmd_lower == "/compact":
        stats_before = agent.get_token_usage()
        console.print(f"\n[dim]Current context: ~{stats_before['estimated_tokens']:,} tokens in {stats_before['message_count']} messages.[/dim]")
        res = agent.compact(keep_recent_tokens=0)
        if not res:
            console.print("[yellow]Not enough conversation history to compact yet (needs at least 2 conversational turns).[/yellow]\n")
        else:
            render_compaction(res)
        return True

    return False


def main() -> None:
    # 1. Session Picker
    sessions = SessionManager.list_sessions(limit=5)
    session_id = render_session_picker(sessions) if sessions else None

    # 2. Agent Initialization
    agent = Agent(session_id=session_id)
    tool_names = list(agent.registry._handlers.keys())

    # 3. Header Banner
    print_banner(
        model_name=agent.model_name,
        tools=tool_names,
        session_id=agent.session.session_id,
        cwd=agent.cwd,
    )

    # 4. Interactive REPL
    while True:
        try:
            user_input = console.input("[bold green]You:[/bold green] ").strip()

            if user_input.lower() in {"exit", "quit"}:
                console.print("[bold yellow]Goodbye![/bold yellow]")
                break

            if not user_input:
                continue

            if user_input.startswith("/"):
                if _handle_slash_command(user_input, agent):
                    continue

            agent.send_message(user_input)
            console.print()

        except KeyboardInterrupt:
            console.print("\n[bold yellow]Goodbye![/bold yellow]")
            break
        except Exception as e:
            console.print(f"[bold red]Error: {e}[/bold red]\n")


if __name__ == "__main__":
    main()
