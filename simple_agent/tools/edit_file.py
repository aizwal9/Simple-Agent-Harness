"""
edit_file tool.

Applies multiple targeted search-and-replace edits to a file.

Design (from pi):
  - Takes an array of {old_text, new_text} pairs.
  - Validates each old_text appears EXACTLY ONCE (prevents ambiguous edits).
  - Validates edits don't overlap.
  - Applies replacements in reverse offset order so earlier indices stay stable.
  - Returns a unified diff of the changes.
"""

import os
import difflib


# ---- Handler ---------------------------------------------------------------

def edit_file(filepath: str, edits: list) -> str:
    """
    Apply targeted search-and-replace edits to a file.

    Args:
        filepath: Path to the file to edit.
        edits:    List of dicts, each with keys:
                    'old_text' - exact string to find (must appear exactly once)
                    'new_text' - string to replace it with
    """
    try:
        abs_path = os.path.abspath(filepath)
        with open(abs_path, "r", encoding="utf-8") as f:
            original = f.read()
    except FileNotFoundError:
        return f"Error: file not found: {filepath}"
    except Exception as e:
        return f"Error reading {filepath}: {e}"

    if not edits:
        return "Error: 'edits' list is empty."

    # --- Validate and locate each edit ---
    located: list[tuple[int, int, str]] = []  # (start, end, new_text)

    for i, edit in enumerate(edits):
        old = edit.get("old_text", "")
        new = edit.get("new_text", "")
        if not old:
            return f"Error: edit #{i+1} has empty 'old_text'."

        count = original.count(old)
        if count == 0:
            # Provide a helpful snippet from the file for debugging
            preview = original[:300].replace("\n", "\\n")
            return (
                f"Error: edit #{i+1} — 'old_text' not found in {filepath}.\n"
                f"  old_text starts with: {repr(old[:80])}\n"
                f"  File starts with: {preview}"
            )
        if count > 1:
            return (
                f"Error: edit #{i+1} — 'old_text' found {count} times in {filepath}. "
                f"Make old_text more specific so it matches exactly once."
            )

        start = original.index(old)
        end = start + len(old)
        located.append((start, end, new))

    # --- Validate no overlaps ---
    located.sort(key=lambda x: x[0])
    for j in range(len(located) - 1):
        if located[j][1] > located[j + 1][0]:
            return f"Error: edits #{j+1} and #{j+2} overlap. Edits must target non-overlapping regions."

    # --- Apply in reverse order ---
    result = original
    for start, end, new_text in reversed(located):
        result = result[:start] + new_text + result[end:]

    # --- Write atomically ---
    try:
        import tempfile
        dir_path = os.path.dirname(abs_path)
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=dir_path, delete=False, suffix=".tmp"
        ) as tmp:
            tmp.write(result)
            tmp_path = tmp.name
        os.replace(tmp_path, abs_path)
    except Exception as e:
        return f"Error writing {filepath}: {e}"

    # --- Generate unified diff for display ---
    diff_lines = list(
        difflib.unified_diff(
            original.splitlines(keepends=True),
            result.splitlines(keepends=True),
            fromfile=f"a/{os.path.basename(filepath)}",
            tofile=f"b/{os.path.basename(filepath)}",
            lineterm="",
        )
    )
    n_edits = len(edits)
    if diff_lines:
        diff_str = "\n".join(diff_lines[:100])  # cap display
        return f"Applied {n_edits} edit(s) to {abs_path}.\n\n{diff_str}"
    return f"Applied {n_edits} edit(s) to {abs_path} (no diff generated)."


# ---- Schema ----------------------------------------------------------------

SCHEMA = {
    "name": "edit_file",
    "description": (
        "Apply one or more targeted search-and-replace edits to an existing file. "
        "Each edit specifies an 'old_text' that must appear exactly once in the file "
        "and a 'new_text' to replace it with. "
        "Prefer this over write_file when only changing specific parts of a file."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "filepath": {
                "type": "string",
                "description": "Path to the file to edit.",
            },
            "edits": {
                "type": "array",
                "description": "List of edits to apply.",
                "items": {
                    "type": "object",
                    "properties": {
                        "old_text": {
                            "type": "string",
                            "description": "Exact string to find. Must appear exactly once in the file.",
                        },
                        "new_text": {
                            "type": "string",
                            "description": "String to replace old_text with.",
                        },
                    },
                    "required": ["old_text", "new_text"],
                },
            },
        },
        "required": ["filepath", "edits"],
    },
}

HANDLER = edit_file

GUIDELINES = [
    "Make old_text specific enough to appear exactly once in the file.",
    "Include enough surrounding context in old_text to make it unique.",
    "You can pass multiple edits in one call; they are applied atomically.",
]
