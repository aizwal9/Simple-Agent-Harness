"""
Agent class — Phase 4.

Now includes a SessionManager that persists every conversation turn to an
append-only JSONL file under ~/.simple_agent/sessions/.
"""

import os
from google import genai
from google.genai import types

from simple_agent.config import MODEL_NAME, GCP_PROJECT_ID, GCP_LOCATION
from simple_agent.tool_registry import ToolRegistry
from simple_agent.agent_loop import run_agent_loop
from simple_agent.system_prompt import build_system_prompt
from simple_agent.tools import build_registry
from simple_agent.session_manager import SessionManager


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
            # Resume an existing session — loads history from disk
            self.history = self.session.load_session(session_id)
            print(f"Resumed session {session_id} ({len(self.history)} messages)")
        else:
            # Start a fresh session
            self.history: list[types.Content] = []
            new_id = self.session.new_session(self.cwd)
            print(f"New session: {new_id}")

    def send_message(self, user_text: str) -> str:
        """Append the user message, persist it, run the loop, return final text."""
        user_content = types.Content(
            role="user",
            parts=[types.Part.from_text(text=user_text)],
        )
        self.history.append(user_content)
        self.session.append(user_content)   # persist user turn immediately

        return run_agent_loop(
            client=self.client,
            model_name=self.model_name,
            history=self.history,
            system_instruction=self.system_instruction,
            registry=self.registry,
            on_message=self.session.append,  # persist each model/tool turn
        )
