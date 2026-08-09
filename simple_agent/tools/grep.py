"""
grep tool.

Searches files for a pattern (literal or regex) and returns matching lines
with file name, line number, and content.
"""

import os
import re
from simple_agent.config import GREP_MAX_LINES


# ---- Handler ---------------------------------------------------------------

def grep(
    pattern: str,
    path: str = ".",
    file_glob: str = "*",
    is_regex: bool = False,
    case_sensitive: bool = True,
    max_results: int = 0,
) -> str:
    """
    Search files for a pattern and return matching lines.

    Args:
        pattern:        The text or regex pattern to search for.
        path:           File or directory to search. Defaults to current directory.
        file_glob:      Glob pattern to filter files (e.g. '*.py'). Only used when
                        path is a directory.
        is_regex:       If True, treat pattern as a regex. Otherwise literal match.
        case_sensitive: If False, perform case-insensitive matching.
        max_results:    Maximum number of matching lines to return. 0 = use default cap.
    """
    import fnmatch

    cap = max_results if max_results > 0 else GREP_MAX_LINES
    abs_path = os.path.abspath(path)
    results: list[str] = []
    total_matches = 0

    flags = 0 if case_sensitive else re.IGNORECASE
    try:
        compiled = re.compile(pattern if is_regex else re.escape(pattern), flags)
    except re.error as e:
        return f"Error: invalid regex pattern: {e}"

    def _search_file(filepath: str) -> bool:
        """Returns True if we hit the cap."""
        nonlocal total_matches
        try:
            with open(filepath, "r", encoding="utf-8", errors="replace") as f:
                for lineno, line in enumerate(f, 1):
                    if compiled.search(line):
                        total_matches += 1
                        rel = os.path.relpath(filepath, abs_path if os.path.isdir(abs_path) else os.path.dirname(abs_path))
                        results.append(f"{rel}:{lineno}: {line.rstrip()}")
                        if total_matches >= cap:
                            return True
        except (PermissionError, IsADirectoryError):
            pass
        return False

    if os.path.isfile(abs_path):
        _search_file(abs_path)
    elif os.path.isdir(abs_path):
        for root, dirs, files in os.walk(abs_path):
            dirs[:] = sorted(d for d in dirs if not d.startswith("."))
            for fname in sorted(files):
                if not fnmatch.fnmatch(fname, file_glob):
                    continue
                if _search_file(os.path.join(root, fname)):
                    break
            else:
                continue
            break
    else:
        return f"Error: path does not exist: {path}"

    if not results:
        return f"No matches found for {repr(pattern)} in {abs_path}"

    header = f"{total_matches} match{'es' if total_matches != 1 else ''}"
    if total_matches >= cap:
        header += f" (capped at {cap})"
    return header + "\n" + "\n".join(results)


# ---- Schema ----------------------------------------------------------------

SCHEMA = {
    "name": "grep",
    "description": (
        "Search files for a text pattern or regex and return matching lines "
        "with file name and line number. "
        "Use file_glob to restrict which files are searched (e.g. '*.py', '*.ts')."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "pattern": {
                "type": "string",
                "description": "The text or regex pattern to search for.",
            },
            "path": {
                "type": "string",
                "description": "File or directory to search. Defaults to current directory.",
            },
            "file_glob": {
                "type": "string",
                "description": "Glob pattern to filter files, e.g. '*.py'. Defaults to '*' (all files).",
            },
            "is_regex": {
                "type": "boolean",
                "description": "If true, treat pattern as a regular expression. Defaults to false (literal match).",
            },
            "case_sensitive": {
                "type": "boolean",
                "description": "If false, perform case-insensitive search. Defaults to true.",
            },
        },
        "required": ["pattern"],
    },
}

HANDLER = grep

GUIDELINES = [
    "Use file_glob to restrict the search to relevant file types (e.g. '*.py').",
    "Use is_regex=true for pattern-based searches.",
]
