"""
Dynamic system prompt builder — Phase 3.

Introduces a PromptBuilder class that assembles the system prompt from
independently composable sections. Each section is a (heading, body) pair.

Sections assembled at startup:
  1. Persona
  2. Available tools  (auto-generated from registry schemas)
  3. Tool guidelines  (read from each tool module's GUIDELINES list)
  4. Workspace snapshot  (top-level file tree of cwd)
  5. Project context  (AGENTS.md files discovered from root → cwd)
  6. Skills  (SKILLS.md files discovered in cwd and ~/.simple_agent/skills/)
  7. Runtime metadata

Adding a new section: call builder.add(heading, body) before build().
Removing a section: don't call add() for it, or subclass PromptBuilder.
"""

import datetime
import os
import platform
from simple_agent.tool_registry import ToolRegistry


class PromptSection:
    """A single named section of the system prompt."""

    def __init__(self, heading: str, body: str) -> None:
        self.heading = heading
        self.body = body

    def render(self) -> str:
        if self.heading:
            return f"## {self.heading}\n{self.body}"
        return self.body


class PromptBuilder:
    """
    Composable system prompt builder.

    Usage:
        builder = PromptBuilder()
        builder.add("My Section", "Some content.")
        prompt = builder.build()
    """

    _SEPARATOR = "\n\n---\n\n"

    def __init__(self) -> None:
        self._sections: list[PromptSection] = []

    def add(self, heading: str, body: str) -> "PromptBuilder":
        """Append a section. Returns self for chaining."""
        if body.strip():
            self._sections.append(PromptSection(heading, body.strip()))
        return self

    def build(self) -> str:
        return self._SEPARATOR.join(s.render() for s in self._sections)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def build_system_prompt(registry: ToolRegistry, cwd: str | None = None) -> str:
    """Build and return the complete system prompt string."""
    cwd = cwd or os.getcwd()
    builder = PromptBuilder()

    # 1. Persona
    builder.add(
        "",
        "You are a helpful coding assistant with access to tools that let you "
        "read and write files, run shell commands, and search codebases. "
        "Be concise and precise. Show file paths clearly. "
        "Prefer edit_file over write_file when modifying existing files.",
    )

    # 2. Available tools list (auto-generated from registry)
    schemas = registry.get_schemas()
    if schemas:
        lines = [f"- {s['name']}: {s['description'].splitlines()[0]}" for s in schemas]
        builder.add("Available Tools", "\n".join(lines))

    # 3. Per-tool guidelines (read from each tool module)
    guidelines = _collect_tool_guidelines(registry)
    if guidelines:
        builder.add("Tool Guidelines", "\n".join(guidelines))

    # 4. Workspace snapshot (shallow directory listing of cwd)
    snapshot = _workspace_snapshot(cwd)
    if snapshot:
        builder.add("Workspace", snapshot)

    # 5. Project context from AGENTS.md hierarchy
    project_ctx = _discover_project_context(cwd)
    if project_ctx:
        builder.add("Project Context", "\n\n".join(project_ctx))

    # 6. Skills from SKILLS.md files
    skills = _discover_skills(cwd)
    if skills:
        builder.add("Available Skills", "\n\n".join(skills))

    # 7. Runtime metadata
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    builder.add(
        "Runtime",
        f"- Date/time: {now}\n"
        f"- Working directory: {cwd}\n"
        f"- OS: {platform.system()} {platform.release()}",
    )

    return builder.build()


# ---------------------------------------------------------------------------
# Section builders
# ---------------------------------------------------------------------------

def _collect_tool_guidelines(registry: ToolRegistry) -> list[str]:
    """
    Read the GUIDELINES list from each registered tool's module.
    Falls back gracefully if a module doesn't export GUIDELINES.
    """
    import importlib
    lines: list[str] = []
    for schema in registry.get_schemas():
        name = schema["name"]
        try:
            mod = importlib.import_module(f"simple_agent.tools.{name}")
            for g in getattr(mod, "GUIDELINES", []):
                lines.append(f"- ({name}) {g}")
        except ModuleNotFoundError:
            pass
    return lines


def _workspace_snapshot(cwd: str, max_entries: int = 40) -> str:
    """
    Return a compact view of the top-level files and directories in cwd.
    Skips hidden entries (starting with '.') and __pycache__.
    """
    try:
        entries = sorted(os.listdir(cwd))
    except Exception:
        return ""

    SKIP = {"__pycache__", ".git", ".venv", "venv", "node_modules", ".mypy_cache"}
    lines: list[str] = [f"Working directory: {cwd}"]

    count = 0
    for name in entries:
        if name.startswith(".") or name in SKIP:
            continue
        full = os.path.join(cwd, name)
        if os.path.isdir(full):
            lines.append(f"  {name}/")
        else:
            size = os.path.getsize(full)
            lines.append(f"  {name}  ({_human_size(size)})")
        count += 1
        if count >= max_entries:
            lines.append(f"  ... (truncated after {max_entries} entries)")
            break

    return "\n".join(lines)


def _discover_project_context(cwd: str) -> list[str]:
    """
    Walk from filesystem root down to cwd, collecting any AGENTS.md files.
    Returns contents in order from root → cwd.
    """
    parts = os.path.abspath(cwd).split(os.sep)
    results: list[str] = []

    for i in range(1, len(parts) + 1):
        dir_path = os.sep + os.path.join(*parts[1:i]) if parts[1:i] else os.sep
        agents_path = os.path.join(dir_path, "AGENTS.md")
        if os.path.isfile(agents_path):
            try:
                with open(agents_path, "r", encoding="utf-8") as f:
                    content = f.read().strip()
                if content:
                    results.append(f"### {agents_path}\n{content}")
            except Exception:
                pass

    return results


def _discover_skills(cwd: str) -> list[str]:
    """
    Discover SKILLS.md files from:
      - ~/.simple_agent/skills/
      - <cwd>/.simple_agent/skills/

    Each SKILLS.md is included verbatim so the agent knows what skills
    are available and how to load them when needed.
    """
    search_dirs = [
        os.path.expanduser("~/.simple_agent/skills"),
        os.path.join(cwd, ".simple_agent", "skills"),
    ]
    results: list[str] = []
    seen: set[str] = set()

    for skills_dir in search_dirs:
        if not os.path.isdir(skills_dir):
            continue
        for fname in sorted(os.listdir(skills_dir)):
            if fname.upper() != "SKILLS.MD":
                continue
            fpath = os.path.realpath(os.path.join(skills_dir, fname))
            if fpath in seen:
                continue
            seen.add(fpath)
            try:
                with open(fpath, "r", encoding="utf-8") as f:
                    content = f.read().strip()
                if content:
                    results.append(f"### {fpath}\n{content}")
            except Exception:
                pass

    return results


def _human_size(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n}{unit}" if unit == "B" else f"{n:.1f}{unit}"
        n //= 1024
    return f"{n}TB"
