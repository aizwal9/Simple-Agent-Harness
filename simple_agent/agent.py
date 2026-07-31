"""
Agent class — Phase 2.

Holds the Vertex AI client, conversation history, tool registry, and
the dynamically-built system prompt. Delegates execution to agent_loop.
"""

import os
from google import genai
from google.genai import types

from simple_agent.config import MODEL_NAME, GCP_PROJECT_ID, GCP_LOCATION
from simple_agent.tool_registry import ToolRegistry
from simple_agent.agent_loop import run_agent_loop
from simple_agent.system_prompt import build_system_prompt
from simple_agent.tools import build_registry


class Agent:
    def __init__(self, cwd: str | None = None):
        self.client = genai.Client(
            vertexai=True,
            project=GCP_PROJECT_ID,
            location=GCP_LOCATION,
        )
        self.model_name = MODEL_NAME
        self.cwd = cwd or os.getcwd()

        # History managed manually so we control exactly what goes in/out
        self.history: list[types.Content] = []

        # Build tool registry with all built-in tools
        self.registry: ToolRegistry = build_registry()

        # Build system prompt dynamically from registry + project context
        self.system_instruction: str = build_system_prompt(self.registry, self.cwd)

    def send_message(self, user_text: str) -> str:
        """Append the user message and run the agent loop. Returns final text."""
        self.history.append(
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=user_text)],
            )
        )
        return run_agent_loop(
            client=self.client,
            model_name=self.model_name,
            history=self.history,
            system_instruction=self.system_instruction,
            registry=self.registry,
        )
