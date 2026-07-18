"""
Agent harness - Phase 1: Manual loop with streaming.

Architecture:
  Agent        - holds the client, config, and conversation history
  ToolRegistry - maps tool names -> handlers + JSON schemas
  agent_loop   - the manual streaming loop (replaces SDK auto function calling)
"""

import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

from tool_registry import ToolRegistry
from agent_loop import run_agent_loop
from tools import TOOL_DEFINITIONS

load_dotenv()

SYSTEM_INSTRUCTION = """\
You are a helpful coding assistant. You have access to tools that let you read
files, check the time, and run terminal commands. Use them when needed.
Be concise. When showing file contents or command output, quote the relevant
parts rather than paraphrasing.
"""


class Agent:
    def __init__(self):
        self.client = genai.Client(
            vertexai=True,
            project=os.getenv("GCP_PROJECT_ID"),
            location=os.getenv("GCP_LOCATION", "us-central1"),
        )
        self.model_name = "gemini-2.5-flash"

        # Conversation history: list of Content objects we manage ourselves
        self.history: list[types.Content] = []

        # Build the tool registry from our tool definitions
        self.registry = ToolRegistry()
        for handler, schema in TOOL_DEFINITIONS:
            self.registry.register(handler, schema)

    def send_message(self, user_text: str) -> str:
        """Append the user message to history, run the agent loop, return response."""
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
            system_instruction=SYSTEM_INSTRUCTION,
            registry=self.registry,
        )


if __name__ == "__main__":
    print("Initializing Agent...")
    agent = Agent()

    print("\n=======================================================")
    print("Agent is ready! Type 'exit' or 'quit' to stop.")
    print("=======================================================\n")

    while True:
        try:
            user_input = input("You: ")

            if user_input.lower() in ["exit", "quit"]:
                print("Goodbye!")
                break

            if not user_input.strip():
                continue

            # run_agent_loop streams the response directly to stdout,
            # so we don't need to print the return value here.
            agent.send_message(user_input)
            print()

        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except Exception as e:
            print(f"Error: {e}\n")
