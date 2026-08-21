# Simple Agent Harness

A Python coding agent harness built from scratch using the Google Gemini API via Vertex AI. Built step-by-step as a learning project to understand how agent harnesses work under the hood.

## What It Does

The agent holds multi-turn conversations and uses tools to interact with your system. It streams responses token-by-token and shows every tool call and result in the terminal.

## Tools

| Tool | Description |
|------|-------------|
| `read_file` | Read a file with optional line ranges. Detects binary files, caps at 200KB. |
| `write_file` | Create or overwrite a file atomically. Creates parent directories automatically. |
| `edit_file` | Apply targeted search-and-replace edits. Validates uniqueness and non-overlap, outputs a unified diff. |
| `bash` | Run a shell command with a timeout and 50KB output cap. Cleans up child processes on timeout. |
| `list_dir` | List directory contents with file sizes and modification times. Supports recursive mode. |
| `grep` | Search files for text or regex patterns. Supports file glob filtering and case-insensitive mode. |

## How It Works

```
You type a message
        │
        ▼
Agent appends it to history
        │
        ▼
agent_loop streams a request to Gemini
        │
        ├── Model returns text only?
        │       └─► Print text, done.
        │
        └── Model returns tool call(s)?
                │
                ▼
        ToolRegistry dispatches to the Python handler
        Print [tool] name + args, then [result] preview
                │
                ▼
        Append tool results to history, loop back
```

The key design decision: **we own the loop**. Rather than using the SDK's automatic function calling (a black box), we pass raw JSON schemas to Gemini and manually intercept tool call requests. This lets us log, intercept, or modify every step.

The system prompt is built **dynamically at startup** from:
- Agent persona
- Auto-generated tool list from the registry
- Per-tool usage guidelines
- Any `AGENTS.md` files found by walking from the filesystem root to the working directory
- Runtime metadata (date, OS, cwd)

## Project Structure

```
Simple Agent Harness/
├── main.py                        # Entry point — run this
├── simple_agent/                  # Core package
│   ├── config.py                  # All settings and limits
│   ├── agent.py                   # Agent class
│   ├── agent_loop.py              # Manual streaming loop
│   ├── tool_registry.py           # Tool registration and dispatch
│   ├── system_prompt.py           # Dynamic system prompt builder (PromptBuilder)
│   └── tools/
│       ├── read_file.py
│       ├── write_file.py
│       ├── edit_file.py
│       ├── bash.py
│       ├── list_dir.py
│       └── grep.py
├── .env                           # Your local config (not committed)
├── .env.example                   # Template
├── README.md
└── IMPLEMENTATION_PLAN.md         # Roadmap for future phases
```

## Setup

### Prerequisites
- Python 3.10+
- A Google Cloud project with the Vertex AI API enabled
- `gcloud` CLI installed and authenticated

### Installation

1. Create and activate the virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. Install dependencies:
   ```bash
   pip install google-genai python-dotenv
   ```

3. Authenticate with Google Cloud:
   ```bash
   gcloud auth application-default login
   ```

4. Create a `.env` file:
   ```bash
   cp .env.example .env
   ```
   Fill in your GCP Project ID.

### Environment Variables

```env
GCP_PROJECT_ID=your_gcp_project_id_here
GCP_LOCATION=us-central1   # optional, defaults to us-central1
```

## Running

```bash
source .venv/bin/activate
python main.py
```

Example session:
```
Initializing agent...
Tools loaded: read_file, write_file, edit_file, bash, list_dir, grep

=======================================================
Agent ready. Type 'exit' or 'quit' to stop.
=======================================================

You: What Python files are in this directory?
Agent:   [tool] list_dir(path=".")
  [result] Simple Agent Harness/  (9 items)...

There are the following Python files: main.py, and the simple_agent package
containing agent.py, agent_loop.py ...

You: Search for all uses of ToolRegistry in the codebase
Agent:   [tool] grep(pattern="ToolRegistry", file_glob="*.py")
  [result] 4 matches...
```

## Example Prompts

- `"What files are in this directory?"`
- `"Read simple_agent/agent_loop.py and explain how the loop works"`
- `"Search for all TODO comments in the Python files"`
- `"Create a new file called hello.py that prints Hello World"`
- `"Edit main.py to change the welcome message"`
- `"What Python version am I running?"`
- `"Run the tests and show me the output"`

## Configuration

All limits are in [`simple_agent/config.py`](./simple_agent/config.py):

| Setting | Default | Description |
|---------|---------|-------------|
| `MODEL_NAME` | `gemini-2.5-flash` | Gemini model to use |
| `READ_FILE_MAX_BYTES` | 200,000 | Max bytes read_file returns before truncating |
| `BASH_TIMEOUT_SECONDS` | 30 | Seconds before a bash command is killed |
| `BASH_MAX_OUTPUT_BYTES` | 50,000 | Max bash output bytes before truncating |
| `GREP_MAX_LINES` | 200 | Max matching lines grep returns |
| `LIST_DIR_MAX_ENTRIES` | 500 | Max entries list_dir returns |

## Project Context Files

If you create an `AGENTS.md` file in your project directory (or any parent directory), the agent will automatically load it into the system prompt at startup. Use this to give the agent project-specific context: coding conventions, test commands, architecture notes, etc.

```markdown
# My Project

## Test Command
Run tests with: `pytest tests/ -v`

## Coding Standards
- Use type hints on all functions
- Keep functions under 50 lines
```

## Skills

Place a `SKILLS.md` file in `~/.simple_agent/skills/` or `.simple_agent/skills/` inside your project. The agent discovers these at startup and includes them in the system prompt so it knows what skills are available.

Example `~/.simple_agent/skills/SKILLS.md`:
```markdown
# Python Debugging
When debugging Python exceptions, always check the full traceback before suggesting fixes.

# Git Workflow
Before committing, run git status to confirm only the intended files are staged.
```

## Slash Commands & Context Management

The interactive REPL supports special slash commands:

- `/tokens` or `/status`: View current active message turns and estimated token count.
- `/compact`: Trigger manual conversation compaction. Older turns are summarized into structured markdown while preserving critical technical context.
- `/help`: Display available commands.

When estimated tokens exceed `AUTO_COMPACT_THRESHOLD` (default: 50,000 tokens), the agent automatically compacts older turns without breaking tool execution boundaries.

## Roadmap

See [IMPLEMENTATION_PLAN.md](./IMPLEMENTATION_PLAN.md) for the full 6-phase plan.

| Phase | Status | Description |
|-------|--------|-------------|
| 1 | Done | Manual agent loop with streaming |
| 2 | Done | Modular package structure + robust tools |
| 3 | Done | Dynamic system prompt (PromptBuilder, workspace snapshot, skills discovery) |
| 4 | Done | Session persistence (JSONL, resume on restart) |
| 5 | Done | Context window compaction (LLM-based summarization) |
| 6 | Planned | Rich terminal UI (streaming, colors, diffs, spinners) |