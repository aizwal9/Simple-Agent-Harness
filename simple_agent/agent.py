"""
Agent class — Phase 6.

Includes:
  - SessionManager for JSONL persistence
  - Context window compaction (automatic + manual via compact())
  - Rich UI integration for status, spinners, and summaries
"""

import os
from google import genai
from google.genai import types

from simple_agent.config import (
    MODEL_NAME,
    GCP_PROJECT_ID,
    GCP_LOCATION,
    AUTO_COMPACT_THRESHOLD,
    KEEP_RECENT_TOKENS,
)
from simple_agent.tool_registry import ToolRegistry
from simple_agent.agent_loop import run_agent_loop
from simple_agent.system_prompt import build_system_prompt
from simple_agent.tools import build_registry
from simple_agent.session_manager import SessionManager
from simple_agent.compaction import (
    estimate_history_tokens,
    find_cut_point,
    summarize_messages,
    create_summary_turn,
)
from simple_agent.ui import console, render_compaction, status_spinner


class Agent:
    def __init__(self, cwd: str | None = None, session_id: str | None = None):
        self.client = genai.Client(
            vertexai=True,
            project=GCP_PROJECT_ID,
            location=GCP_LOCATION,
        )
        self.model_name = MODEL_NAME
        self.cwd = cwd or os.getcwd()

        self.registry: ToolRegistry = build_registry()
        self.system_instruction: str = build_system_prompt(self.registry, self.cwd)

        # Session manager handles all persistence
        self.session = SessionManager()

        if session_id:
            # Resume an existing session — loads history from disk (including compactions)
            self.history = self.session.load_session(session_id)
            tokens = estimate_history_tokens(self.history)
            console.print(f"[dim]Resumed session [bold cyan]{session_id}[/bold cyan] ({len(self.history)} messages, ~{tokens:,} estimated tokens)[/dim]")
        else:
            # Start a fresh session
            self.history: list[types.Content] = []
            new_id = self.session.new_session(self.cwd)

    def get_token_usage(self) -> dict:
        """Return token and message statistics for the active history."""
        tokens = estimate_history_tokens(self.history)
        return {
            "estimated_tokens": tokens,
            "message_count": len(self.history),
            "auto_compact_threshold": AUTO_COMPACT_THRESHOLD,
        }

    def compact(self, keep_recent_tokens: int = KEEP_RECENT_TOKENS) -> dict | None:
        """
        Manually or automatically compact conversation history.
        Summarizes older messages using Gemini, replacing them with a structured summary turn.
        """
        cut_idx = find_cut_point(self.history, keep_recent_tokens=keep_recent_tokens)
        if cut_idx <= 0:
            return None

        tokens_before = estimate_history_tokens(self.history)
        messages_to_summarize = self.history[:cut_idx]
        messages_to_keep = self.history[cut_idx:]

        with status_spinner("Summarizing and compacting context history..."):
            summary = summarize_messages(
                client=self.client,
                model_name=self.model_name,
                messages=messages_to_summarize,
            )

        u_turn, m_turn = create_summary_turn(summary)
        self.history = [u_turn, m_turn] + messages_to_keep
        tokens_after = estimate_history_tokens(self.history)

        # Persist compaction entry to session file
        self.session.append_compaction(
            summary=summary,
            messages_summarized=len(messages_to_summarize),
            tokens_before=tokens_before,
            tokens_after=tokens_after,
        )

        return {
            "summary": summary,
            "messages_summarized": len(messages_to_summarize),
            "tokens_before": tokens_before,
            "tokens_after": tokens_after,
            "tokens_saved": max(0, tokens_before - tokens_after),
        }

    def send_message(self, user_text: str) -> str:
        """
        Append user message, check for auto-compaction, persist, and run the agent loop.
        """
        user_content = types.Content(
            role="user",
            parts=[types.Part.from_text(text=user_text)],
        )
        self.history.append(user_content)
        self.session.append(user_content)

        # Check for auto-compaction if context is large
        current_tokens = estimate_history_tokens(self.history)
        if current_tokens > AUTO_COMPACT_THRESHOLD:
            compaction_info = self.compact()
            if compaction_info:
                render_compaction(compaction_info)

        return run_agent_loop(
            client=self.client,
            model_name=self.model_name,
            history=self.history,
            system_instruction=self.system_instruction,
            registry=self.registry,
            on_message=self.session.append,
        )
