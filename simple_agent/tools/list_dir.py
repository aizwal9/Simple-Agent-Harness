"""
list_dir tool.

Lists files and directories at a given path with size, type, and modification time.
"""

import os
import datetime
from simple_agent.config import LIST_DIR_MAX_ENTRIES


# ---- Handler ---------------------------------------------------------------

def list_dir(path: str = ".", recursive: bool = False) -> str:
    """
    List the contents of a directory.

    Args:
        path:      Directory path to list. Defaults to current working directory.
        recursive: If True, list subdirectories recursively.
    """
    try:
        abs_path = os.path.abspath(path)
        if not os.path.exists(abs_path):
            return f"Error: path does not exist: {path}"
        if not os.path.isdir(abs_path):
            return f"Error: path is not a directory: {path}"

        entries: list[str] = []
        count = 0

        if recursive:
            for root, dirs, files in os.walk(abs_path):
                # Skip hidden directories
                dirs[:] = [d for d in sorted(dirs) if not d.startswith(".")]
                rel_root = os.path.relpath(root, abs_path)
                prefix = "" if rel_root == "." else rel_root + "/"
                for fname in sorted(files):
                    if count >= LIST_DIR_MAX_ENTRIES:
                        entries.append(f"[...truncated after {LIST_DIR_MAX_ENTRIES} entries]")
                        break
                    fpath = os.path.join(root, fname)
                    entries.append(_format_entry(fpath, prefix + fname))
                    count += 1
                if count >= LIST_DIR_MAX_ENTRIES:
                    break
        else:
            items = sorted(os.listdir(abs_path))
            for name in items:
                if count >= LIST_DIR_MAX_ENTRIES:
                    entries.append(f"[...truncated after {LIST_DIR_MAX_ENTRIES} entries]")
                    break
                fpath = os.path.join(abs_path, name)
                entries.append(_format_entry(fpath, name))
                count += 1

        header = f"{abs_path}  ({count} item{'s' if count != 1 else ''})"
        return header + "\n" + "\n".join(entries)

    except PermissionError:
        return f"Error: permission denied reading directory: {path}"
    except Exception as e:
        return f"Error listing {path}: {e}"


def _format_entry(full_path: str, display_name: str) -> str:
    try:
        stat = os.stat(full_path)
        is_dir = os.path.isdir(full_path)
        size = "" if is_dir else _human_size(stat.st_size)
        mtime = datetime.datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M")
        kind = "dir " if is_dir else "file"
        name_str = display_name + ("/" if is_dir else "")
        return f"  {kind}  {mtime}  {size:>8}  {name_str}"
    except Exception:
        return f"  ????  {display_name}"


def _human_size(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f}{unit}" if unit == "B" else f"{n:.1f}{unit}"
        n /= 1024
    return f"{n:.1f}TB"


# ---- Schema ----------------------------------------------------------------

SCHEMA = {
    "name": "list_dir",
    "description": (
        "List the files and directories at a given path, with file sizes and "
        "modification times. Optionally recurse into subdirectories."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Directory path to list. Defaults to current working directory.",
            },
            "recursive": {
                "type": "boolean",
                "description": "If true, list all files recursively. Defaults to false.",
            },
        },
        "required": [],
    },
}

HANDLER = list_dir

GUIDELINES = [
    "Use recursive=true only when you need the full tree; it can be slow for large projects.",
]
