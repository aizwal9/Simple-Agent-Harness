"""
bash tool.

Runs a shell command with a timeout and output size cap.
Spawns in a process group so we can cleanly kill child processes on timeout.
"""

import os
import signal
import subprocess

from simple_agent.config import BASH_TIMEOUT_SECONDS, BASH_MAX_OUTPUT_BYTES


# ---- Handler ---------------------------------------------------------------

def bash(command: str, timeout: int = 0) -> str:
    """
    Run a bash command and return its output (stdout + stderr combined).

    Args:
        command: The shell command to execute.
        timeout: Seconds before the command is killed. 0 uses the default from config.
    """
    effective_timeout = timeout if timeout > 0 else BASH_TIMEOUT_SECONDS

    try:
        # start_new_session=True puts the process in its own session/group,
        # allowing us to kill the entire process tree on timeout.
        proc = subprocess.Popen(
            command,
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,  # merge stderr into stdout
            text=True,
            encoding="utf-8",
            errors="replace",
            start_new_session=True,
        )

        try:
            stdout, _ = proc.communicate(timeout=effective_timeout)
        except subprocess.TimeoutExpired:
            # Kill the entire process group
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
            return f"Error: command timed out after {effective_timeout}s.\nPartial output:\n{proc.stdout.read(1000) if proc.stdout else ''}"

        output = stdout or ""
        truncated = len(output.encode()) > BASH_MAX_OUTPUT_BYTES
        if truncated:
            output = output.encode()[:BASH_MAX_OUTPUT_BYTES].decode(errors="replace")
            output += f"\n\n[...output truncated at {BASH_MAX_OUTPUT_BYTES} bytes]"

        exit_note = "" if proc.returncode == 0 else f"\n[exit code: {proc.returncode}]"
        return (output + exit_note).strip() or "Command completed with no output."

    except Exception as e:
        return f"Error running command: {e}"


# ---- Schema ----------------------------------------------------------------

SCHEMA = {
    "name": "bash",
    "description": (
        "Run a bash shell command and return the combined stdout/stderr output. "
        "Use for running scripts, installing packages, compiling code, "
        "listing directories, checking system info, etc."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "command": {
                "type": "string",
                "description": "The bash command to execute.",
            },
            "timeout": {
                "type": "integer",
                "description": f"Seconds to wait before killing the command. Defaults to {BASH_TIMEOUT_SECONDS}.",
            },
        },
        "required": ["command"],
    },
}

HANDLER = bash

GUIDELINES = [
    "Prefer non-interactive commands; avoid commands that wait for user input.",
    "Use flags like -y, --yes, --non-interactive to suppress prompts.",
]
