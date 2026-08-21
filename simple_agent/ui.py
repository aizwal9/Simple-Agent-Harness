"""
Rich Terminal UI — Phase 6.

Provides styled terminal rendering using the `rich` library:
  - Formatted startup banners and session picker tables
  - Token streaming with color accents
  - Tool call / result visualization panels
  - Colored unified diff rendering for file edits
  - Compaction and session metrics panels
  - Activity status indicators (spinners)
"""

import json
from contextlib import contextmanager
from typing import Generator

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.syntax import Syntax
from rich.markdown import Markdown


console = Console()


def print_banner(model_name: str, tools: list[str], session_id: str, cwd: str) -> None:
    """Render the application startup header panel."""
    table = Table(show_header=False, box=None, padding=(0, 1))
    table.add_row("[bold cyan]Model:[/bold cyan]", f"[yellow]{model_name}[/yellow]")
    table.add_row("[bold cyan]Workspace:[/bold cyan]", f"[dim]{cwd}[/dim]")
    table.add_row("[bold cyan]Session ID:[/bold cyan]", f"[dim]{session_id}[/dim]")
    table.add_row("[bold cyan]Tools:[/bold cyan]", ", ".join(f"[green]{t}[/green]" for t in tools))

    panel = Panel(
        table,
        title="[bold magenta]⚡ Simple Agent Harness[/bold magenta]",
        subtitle="[dim]Type [bold white]/help[/bold white] for commands, [bold white]exit[/bold white] to quit[/dim]",
        border_style="cyan",
        padding=(1, 2),
    )
    console.print(panel)
    console.print()


def render_session_picker(sessions: list[dict]) -> str | None:
    """Display a formatted table of recent sessions and prompt the user to select one."""
    if not sessions:
        return None

    table = Table(
        title="Recent Conversation Sessions",
        title_style="bold cyan",
        border_style="dim",
        header_style="bold magenta",
    )
    table.add_column("#", style="bold yellow", justify="right", width=4)
    table.add_column("Last Active", style="cyan", width=18)
    table.add_column("Msgs", justify="right", width=6)
    table.add_column("Compact", justify="center", width=8)
    table.add_column("Workspace", style="dim")

    for i, s in enumerate(sessions, 1):
        ts = s["ts"][:16].replace("T", " ") if s.get("ts") else "unknown"
        cwd = s.get("cwd", "")
        msgs = str(s.get("message_count", 0))
        comps = str(s.get("compaction_count", 0)) if s.get("compaction_count") else "-"
        table.add_row(str(i), ts, msgs, comps, cwd)

    table.add_row(str(len(sessions) + 1), "[italic green]Start fresh[/italic green]", "-", "-", "[italic green]New session[/italic green]")

    console.print(table)
    console.print()

    while True:
        try:
            raw = console.input(f"[bold cyan]Select session [1-{len(sessions) + 1}][/bold cyan] (default: new): ").strip()
        except (EOFError, KeyboardInterrupt):
            return None

        if not raw:
            return None

        try:
            choice = int(raw)
        except ValueError:
            console.print("[red]Please enter a valid number.[/red]")
            continue

        if 1 <= choice <= len(sessions):
            return sessions[choice - 1]["session_id"]
        if choice == len(sessions) + 1:
            return None
        console.print(f"[red]Enter a number between 1 and {len(sessions) + 1}.[/red]")


@contextmanager
def status_spinner(message: str) -> Generator[None, None, None]:
    """Display a live spinner while executing an action."""
    with console.status(f"[bold yellow]{message}[/bold yellow]", spinner="dots"):
        yield


def render_tool_call(tool_name: str, args: dict) -> None:
    """Format and print a tool call header."""
    args_items = []
    for k, v in args.items():
        v_str = str(v)
        if len(v_str) > 80:
            v_str = v_str[:77] + "..."
        args_items.append(f"[bold cyan]{k}[/bold cyan]=[yellow]{json.dumps(v_str)}[/yellow]")
    
    args_display = ", ".join(args_items) if args_items else "[dim]none[/dim]"
    
    call_text = Text.from_markup(
        f"  [bold yellow]⚡ Tool Call:[/bold yellow] [bold green]{tool_name}[/bold green]({args_display})"
    )
    console.print(call_text)


def render_tool_result(tool_name: str, result: str) -> None:
    """Format and print a tool result, with specialized diff highlighting if applicable."""
    is_error = result.startswith("Error:") or result.startswith("[stderr]")
    border_color = "red" if is_error else "dim"

    # Check if result contains unified diff output (e.g. from edit_file)
    if "--- a/" in result and "+++ b/" in result:
        # Split message prefix and diff content
        parts = result.split("\n\n--- a/", 1)
        prefix = parts[0]
        diff_body = "--- a/" + parts[1] if len(parts) > 1 else result

        console.print(f"  [bold green]✔ Edit Applied:[/bold green] {prefix}")
        syntax = Syntax(diff_body, "diff", theme="monokai", line_numbers=False, word_wrap=True)
        panel = Panel(syntax, title=f"[green]Diff ({tool_name})[/green]", border_style="green", padding=(0, 1))
        console.print(panel)
        return

    # Regular result display
    preview = result.strip()
    if len(preview) > 500:
        preview = preview[:500] + "\n... [truncated for display]"

    if is_error:
        panel = Panel(
            Text(preview, style="bold red"),
            title=f"[red]Error ({tool_name})[/red]",
            border_style="red",
            padding=(0, 1),
        )
        console.print(panel)
    else:
        # Compact result line for concise output
        one_liner = preview.replace("\n", " ")
        if len(one_liner) > 140:
            one_liner = one_liner[:137] + "..."
        console.print(f"  [bold green]↳ Result:[/bold green] [dim]{one_liner}[/dim]\n")


def render_compaction(info: dict) -> None:
    """Render a styled panel summarizing a compaction operation."""
    table = Table(show_header=False, box=None, padding=(0, 1))
    table.add_row("[bold cyan]Turns Summarized:[/bold cyan]", f"[yellow]{info['messages_summarized']}[/yellow]")
    table.add_row("[bold cyan]Token Reduction:[/bold cyan]", f"[yellow]~{info['tokens_before']:,}[/yellow] → [green]~{info['tokens_after']:,}[/green]")
    table.add_row("[bold cyan]Tokens Saved:[/bold cyan]", f"[bold green]~{info['tokens_saved']:,}[/bold green]")

    summary_md = Markdown(info["summary"])
    
    panel = Panel(
        table,
        title="[bold green]📦 Conversation History Compacted[/bold green]",
        border_style="green",
        padding=(1, 2),
    )
    console.print(panel)
    console.print(Panel(summary_md, title="[bold cyan]Context Summary[/bold cyan]", border_style="cyan"))
    console.print()


def render_session_stats(stats: dict, session_id: str) -> None:
    """Display session token and turn metrics."""
    table = Table(title="Session Token & Context Metrics", title_style="bold cyan", border_style="cyan")
    table.add_column("Metric", style="bold white")
    table.add_column("Value", style="yellow")

    table.add_row("Session ID", f"[dim]{session_id}[/dim]")
    table.add_row("Active Messages", str(stats["message_count"]))
    table.add_row("Estimated Tokens", f"~{stats['estimated_tokens']:,}")
    table.add_row("Auto-Compact Threshold", f"~{stats['auto_compact_threshold']:,}")

    # Usage bar calculation
    usage_pct = min(100, int((stats["estimated_tokens"] / max(1, stats["auto_compact_threshold"])) * 100))
    bar_length = 20
    filled = int((usage_pct / 100) * bar_length)
    bar_color = "green" if usage_pct < 60 else ("yellow" if usage_pct < 85 else "red")
    bar = f"[{bar_color}]{'█' * filled}{'░' * (bar_length - filled)}[/{bar_color}] {usage_pct}%"
    table.add_row("Context Usage", bar)

    console.print(table)
    console.print()
