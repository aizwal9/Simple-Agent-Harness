"""
read_file tool.

Reads a text file with optional line range and a hard byte cap.
Returns the content as a string, with a truncation notice if the file
exceeds READ_FILE_MAX_BYTES.
"""

import os
from simple_agent.config import READ_FILE_MAX_BYTES

# ---- Handler ---------------------------------------------------------------

def read_file(filepath: str, start_line: int = 1, end_line: int = 0) -> str:
    """
    Read a file and return its contents.

    Args:
        filepath:   Absolute or relative path to the file.
        start_line: First line to return, 1-indexed (default 1).
        end_line:   Last line to return, inclusive. 0 means read to EOF.
    """
    try:
        # Binary probe — return a notice instead of garbled text
        with open(filepath, "rb") as f:
            raw = f.read(512)
        if b"\x00" in raw:
            return f"[binary file, cannot display as text: {filepath}]"

        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            if start_line == 1 and end_line == 0:
                content = f.read(READ_FILE_MAX_BYTES + 1)
            else:
                lines = f.readlines()
                sl = max(1, start_line) - 1
                el = end_line if end_line > 0 else len(lines)
                content = "".join(lines[sl:el])

        truncated = len(content) > READ_FILE_MAX_BYTES
        if truncated:
            content = content[:READ_FILE_MAX_BYTES]

        result = content
        if truncated:
            result += f"\n\n[...truncated: file exceeds {READ_FILE_MAX_BYTES} bytes. Use start_line/end_line to read specific sections.]"
        return result

    except FileNotFoundError:
        return f"Error: file not found: {filepath}"
    except Exception as e:
        return f"Error reading {filepath}: {e}"


# ---- Schema ----------------------------------------------------------------

SCHEMA = {
    "name": "read_file",
    "description": (
        "Read the contents of a text file. Supports line ranges for large files. "
        "Returns binary notice for non-text files."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "filepath": {
                "type": "string",
                "description": "Absolute or relative path to the file.",
            },
            "start_line": {
                "type": "integer",
                "description": "First line to return, 1-indexed. Defaults to 1.",
            },
            "end_line": {
                "type": "integer",
                "description": "Last line to return (inclusive). 0 means read to end of file.",
            },
        },
        "required": ["filepath"],
    },
}

HANDLER = read_file

GUIDELINES = [
    "Use start_line/end_line for large files rather than reading them all at once.",
    "Check if a file is binary before trying to parse it as text.",
]
