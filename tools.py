"""
Tool definitions: handler functions + their JSON schemas for the Gemini API.

Each tool is defined as:
  - A plain Python function (the handler)
  - A JSON schema dict (what we send to Gemini so it knows the tool exists)

The schema format follows the OpenAPI / Gemini FunctionDeclaration spec.
"""

import datetime
import os
import subprocess


# ---------------------------------------------------------------------------
# Handlers
# ---------------------------------------------------------------------------

def read_file(filepath: str) -> str:
    """Reads the contents of a file and returns it as a string."""
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        return f"Error reading file: {e}"


def get_current_time() -> str:
    """Returns the current local time."""
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def run_terminal_command(command: str) -> str:
    """Runs a shell command and returns the combined stdout/stderr output."""
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=15,
        )
        output = result.stdout
        if result.stderr:
            output += f"\n[stderr]\n{result.stderr}"
        return output.strip() or "Command executed successfully with no output."
    except subprocess.TimeoutExpired:
        return "Error: Command timed out after 15 seconds."
    except Exception as e:
        return f"Error executing command: {e}"


# ---------------------------------------------------------------------------
# JSON Schemas (FunctionDeclaration format)
# ---------------------------------------------------------------------------

READ_FILE_SCHEMA = {
    "name": "read_file",
    "description": "Reads the contents of a file at the given path and returns it as a string.",
    "parameters": {
        "type": "object",
        "properties": {
            "filepath": {
                "type": "string",
                "description": "The absolute or relative path to the file to read.",
            }
        },
        "required": ["filepath"],
    },
}

GET_CURRENT_TIME_SCHEMA = {
    "name": "get_current_time",
    "description": "Returns the current local date and time.",
    "parameters": {
        "type": "object",
        "properties": {},
    },
}

RUN_TERMINAL_COMMAND_SCHEMA = {
    "name": "run_terminal_command",
    "description": "Runs a shell command and returns the combined stdout and stderr output. Use for listing directories, running scripts, checking system info, etc.",
    "parameters": {
        "type": "object",
        "properties": {
            "command": {
                "type": "string",
                "description": "The bash command to execute.",
            }
        },
        "required": ["command"],
    },
}


# ---------------------------------------------------------------------------
# Registry entries: (handler, schema) pairs
# ---------------------------------------------------------------------------

TOOL_DEFINITIONS = [
    (read_file, READ_FILE_SCHEMA),
    (get_current_time, GET_CURRENT_TIME_SCHEMA),
    (run_terminal_command, RUN_TERMINAL_COMMAND_SCHEMA),
]
