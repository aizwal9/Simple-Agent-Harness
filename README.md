# Simple Agent Harness

A minimal Python coding agent harness built from scratch using the Google Gemini API via Vertex AI. Built step-by-step as a learning project to understand how agent harnesses work under the hood.

## What It Does

The agent can hold a multi-turn conversation and use tools to interact with the system:

| Tool | Description |
|------|-------------|
| `read_file` | Reads the contents of any file |
| `get_current_time` | Returns the current local time |
| `run_terminal_command` | Executes a bash command and returns its output |

## How It Works

```
User Input
    │
    ▼
Agent (client.chats)
    │  Sends conversation history + tool schemas
    ▼
Gemini (via Vertex AI)
    │  Responds with text OR a tool call
    ▼
SDK Auto Function Calling
    │  If tool call: executes the Python function, feeds result back
    ▼
Final Text Response
    │
    ▼
REPL prints response, waits for next input
```

The SDK's **automatic function calling** handles the entire tool execution loop. When Gemini decides to use a tool, the SDK:
1. Intercepts the tool call request from the model.
2. Executes the corresponding Python function locally.
3. Appends the result to the conversation history.
4. Sends the updated history back to Gemini.
5. Returns the final text response.

## Project Structure

```
Simple Agent Harness/
├── agent.py              # Agent class + interactive REPL
├── tools.py              # Tool function definitions (read_file, get_current_time, run_terminal_command)
├── .env                  # Your local environment variables (not committed)
├── .env.example          # Template for required environment variables
├── IMPLEMENTATION_PLAN.md # Roadmap for future upgrades
└── .venv/                # Python virtual environment
```

## Setup

### Prerequisites
- Python 3.10+
- A Google Cloud project with the Vertex AI API enabled
- `gcloud` CLI installed and authenticated

### Installation

1. Clone or download this project.

2. Create and activate the virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. Install dependencies:
   ```bash
   pip install google-genai python-dotenv
   ```

4. Authenticate with Google Cloud:
   ```bash
   gcloud auth application-default login
   ```

5. Create a `.env` file from the example:
   ```bash
   cp .env.example .env
   ```
   Then fill in your GCP Project ID in `.env`.

### Environment Variables

```env
GCP_PROJECT_ID=your_gcp_project_id_here
GCP_LOCATION=us-central1   # optional, defaults to us-central1
```

## Running the Agent

```bash
source .venv/bin/activate
python agent.py
```

You will see an interactive prompt:
```
Initializing Agent...

=======================================================
Agent is ready! Type 'exit' or 'quit' to stop.
Try asking for the time, or tell it to read a file or list the directory.
=======================================================

You: What is the current time?
Agent: The current local time is 2026-08-14 17:07:24.

You: Can you list the files in this directory?
Agent: Here are the files in the current directory: ...

You: exit
Goodbye!
```

## Example Prompts

- `"What time is it?"`
- `"Read the file tools.py and explain what it does"`
- `"List all Python files in this directory"`
- `"What Python version am I running?"`
- `"Show me the contents of .env.example"`

## Key Design Decisions

**Why Vertex AI instead of the Gemini API key?**
Vertex AI uses Google Cloud's Application Default Credentials (ADC) instead of an API key. This is more secure for production use and integrates with GCP IAM for access control.

**Why `client.chats` for history?**
The `chats` object on the Gemini client automatically manages conversation history across multiple turns, including storing the intermediate tool call/response pairs. This lets us focus on the core logic without manually assembling `Content` arrays.

**Why automatic function calling?**
For simplicity in the initial version. The SDK handles the loop of (request tool -> execute -> feed result back -> re-query) automatically. See `IMPLEMENTATION_PLAN.md` for the roadmap to replace this with a manual loop that gives us full control.

## Roadmap

See [IMPLEMENTATION_PLAN.md](./IMPLEMENTATION_PLAN.md) for the full 6-phase upgrade plan to turn this into a production-grade agent harness (manual loop, streaming, session persistence, context compaction, rich TUI).

## Model

Uses `gemini-2.5-flash` by default. Change `self.model_name` in `agent.py` to use a different Gemini model available on Vertex AI.
