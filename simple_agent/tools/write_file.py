"""
write_file tool.

Atomically creates or overwrites a file. Creates parent directories as needed.
"""

import os
import tempfile

# ---- Handler ---------------------------------------------------------------

def write_file(filepath: str, content: str) -> str:
    """
    Write content to a file, creating it (and any parent directories) if needed.
    Overwrites the file entirely if it already exists.

    Args:
        filepath: Absolute or relative path to the destination file.
        content:  Full text content to write.
    """
    try:
        abs_path = os.path.abspath(filepath)
        os.makedirs(os.path.dirname(abs_path), exist_ok=True)

        # Write to a temp file in the same directory, then rename for atomicity.
        dir_path = os.path.dirname(abs_path)
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=dir_path, delete=False, suffix=".tmp"
        ) as tmp:
            tmp.write(content)
            tmp_path = tmp.name

        os.replace(tmp_path, abs_path)
        lines = content.count("\n") + (1 if content and not content.endswith("\n") else 0)
        return f"Wrote {len(content)} bytes ({lines} lines) to {abs_path}"
    except Exception as e:
        return f"Error writing {filepath}: {e}"


# ---- Schema ----------------------------------------------------------------

SCHEMA = {
    "name": "write_file",
    "description": (
        "Create or overwrite a file with the given content. "
        "Parent directories are created automatically. "
        "Use this to create new files or replace an entire file's contents."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "filepath": {
                "type": "string",
                "description": "Absolute or relative path to the file to write.",
            },
            "content": {
                "type": "string",
                "description": "The full text content to write to the file.",
            },
        },
        "required": ["filepath", "content"],
    },
}

HANDLER = write_file

GUIDELINES = [
    "Use write_file only to create new files or to replace an entire file's contents.",
    "Prefer edit_file for targeted changes to existing files.",
]
