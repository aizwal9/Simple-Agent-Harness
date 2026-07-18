"""
Tool registry: maps tool names to their Python handlers and JSON schemas.

Instead of passing Python callables to the Gemini SDK (which triggers automatic
function calling), we pass JSON schema dicts. This gives us manual control over
the execution loop.
"""

import json
from typing import Callable


class ToolRegistry:
    def __init__(self):
        # name -> callable
        self._handlers: dict[str, Callable] = {}
        # List of JSON schema dicts in the format Gemini expects
        self._schemas: list[dict] = []

    def register(self, func: Callable, schema: dict) -> None:
        """Register a tool handler and its JSON schema."""
        name = schema["name"]
        self._handlers[name] = func
        self._schemas.append(schema)

    def get_handler(self, name: str) -> Callable | None:
        return self._handlers.get(name)

    def get_schemas(self) -> list[dict]:
        return self._schemas

    def dispatch(self, name: str, args: dict) -> str:
        """Execute a tool by name with the given arguments. Always returns a string."""
        handler = self._handlers.get(name)
        if handler is None:
            return f"Error: unknown tool '{name}'"
        try:
            result = handler(**args)
            # Ensure the result is always a string
            return result if isinstance(result, str) else json.dumps(result)
        except Exception as e:
            return f"Error executing tool '{name}': {e}"
