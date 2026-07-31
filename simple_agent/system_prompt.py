"""
Dynamic system prompt builder.

Assembles the system prompt from composable sections at runtime:
  1. Persona / identity
  2. Available tools list (auto-generated from registry)
  3. Per-tool guidelines
  4. Project context from AGENTS.md files discovered in the directory hierarchy
  5. Runtime metadata (date, cwd, OS)
"""

import datetime
import os
import platform
from simple_agent.tool_registry import ToolRegistry

# Guidelines each tool contributes to the prompt
_TOOL_GUIDELINES: dict[str, list[str]] = {
    "read_file": [
        "Use start_line/end_line for large files rather than reading them all at once.",
        "Check if a file is binary before trying to parse it as text.",
    ],
    "write_file": [
        "Use write_file only to create new files or replace entire file contents.",
        "Prefer edit_file for targeted changes to existing files.",
    ],
    "edit_file": [
        "Make old_text as specific as needed to match exactly one location.",
        "Include enough surrounding context in old_text to make it unique.",
        "You can pass multiple edits in one call; they are applied atomically.",
    ],
    "bash": [
        "Prefer non-interactive commands; avoid commands that prompt for user input.",
        "Use pipes and flags (e.g. ls -la, cat -n) instead of interactive pagers.",
    ],
    "list_dir": [
        "Use recursive=true only when you need the full tree; it can be slow for large projects.",
    ],
    "grep": [
        "Use file_glob to restrict the search to relevant file types (e.g. '*.py').",
        "Use is_regex=true for pattern-based searches.",
    ],
}


def build_system_prompt(registry: ToolRegistry, cwd: str | None = None) -> str:
    """Build and return the complete system prompt string."""
    cwd = cwd or os.getcwd()
    sections: list[str] = []

    # 1. Persona
    sections.append(
        "You are a helpful coding assistant with access to tools that let you "
        "read and write files, run shell commands, and search codebases. "
        "Be concise and precise. Show file paths clearly. "
        "Prefer edit_file over write_file when modifying existing files."
    )

    # 2. Available tools list
    schemas = registry.get_schemas()
    if schemas:
        tool_lines = [f"- {s['name']}: {s['description'].splitlines()[0]}" for s in schemas]
        sections.append("## Available Tools\n" + "\n".join(tool_lines))

    # 3. Per-tool guidelines
    all_guidelines: list[str] = []
    for schema in schemas:
        name = schema["name"]
        guidelines = _TOOL_GUIDELINES.get(name, [])
        for g in guidelines:
            all_guidelines.append(f"- ({name}) {g}")
    if all_guidelines:
        sections.append("## Tool Guidelines\n" + "\n".join(all_guidelines))

    # 4. Project context from AGENTS.md files
    project_ctx = _discover_project_context(cwd)
    if project_ctx:
        sections.append("## Project Context\n" + "\n\n".join(project_ctx))

    # 5. Runtime metadata
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    sections.append(
        f"## Runtime\n"
        f"- Date/time: {now}\n"
        f"- Working directory: {cwd}\n"
        f"- OS: {platform.system()} {platform.release()}"
    )

    return "\n\n---\n\n".join(sections)


def _discover_project_context(cwd: str) -> list[str]:
    """
    Walk from the filesystem root down to cwd, collecting any AGENTS.md files.
    Returns their contents in order from root → cwd.
    """
    parts = os.path.abspath(cwd).split(os.sep)
    candidates: list[str] = []

    # Build paths from root to cwd: /, /Users, /Users/foo, ...
    for i in range(1, len(parts) + 1):
        dir_path = os.sep + os.path.join(*parts[1:i]) if parts[1:i] else os.sep
        agents_path = os.path.join(dir_path, "AGENTS.md")
        if os.path.isfile(agents_path):
            try:
                with open(agents_path, "r", encoding="utf-8") as f:
                    content = f.read().strip()
                if content:
                    candidates.append(f"### {agents_path}\n{content}")
            except Exception:
                pass

    return candidates
