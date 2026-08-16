"""
Session persistence — Phase 4.

Saves conversation history to append-only JSONL files so sessions survive
restarts. Each session is one file:

    ~/.simple_agent/sessions/<session_id>.jsonl

File format (one JSON object per line):
    {"type": "session", "id": "...", "ts": "...", "cwd": "..."}
    {"type": "message", "id": "...", "parent_id": "...", "ts": "...",
     "role": "user"|"model", "parts": [...]}

Parts schema:
    {"type": "text",              "text": "..."}
    {"type": "function_call",     "name": "...", "args": {...}}
    {"type": "function_response", "name": "...", "response": {...}}

Usage:
    sm = SessionManager()
    session_id = sm.new_session(cwd)     # start fresh
    # -- or --
    sm.load_session(session_id)          # resume: populates sm.history

    sm.append(content)                   # call after every history.append()
"""

import json
import os
import uuid
from datetime import datetime, timezone

from google.genai import types


_SESSIONS_DIR = os.path.expanduser("~/.simple_agent/sessions")


class SessionManager:
    def __init__(self) -> None:
        os.makedirs(_SESSIONS_DIR, exist_ok=True)
        self.session_id: str = ""
        self._session_file: str = ""
        self._last_id: str = ""          # id of the last written entry (parent chain)
        self.history: list[types.Content] = []

    # -----------------------------------------------------------------------
    # Session lifecycle
    # -----------------------------------------------------------------------

    def new_session(self, cwd: str) -> str:
        """Create a new session file and write the header entry."""
        self.session_id = _new_id()
        self._session_file = os.path.join(_SESSIONS_DIR, f"{self.session_id}.jsonl")
        self.history = []
        header: dict = {
            "type": "session",
            "id": self.session_id,
            "parent_id": None,
            "ts": _now(),
            "cwd": cwd,
        }
        self._write(header)
        self._last_id = self.session_id
        return self.session_id

    def load_session(self, session_id: str) -> list[types.Content]:
        """
        Load an existing session from disk.
        Populates self.history with deserialized Content objects.
        Returns the history list.
        """
        self.session_id = session_id
        self._session_file = os.path.join(_SESSIONS_DIR, f"{session_id}.jsonl")
        self.history = []

        if not os.path.isfile(self._session_file):
            raise FileNotFoundError(f"Session not found: {session_id}")

        with open(self._session_file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    continue
                self._last_id = entry.get("id", self._last_id)
                if entry.get("type") == "message":
                    content = _deserialize_content(entry)
                    if content is not None:
                        self.history.append(content)

        return self.history

    # -----------------------------------------------------------------------
    # Appending messages
    # -----------------------------------------------------------------------

    def append(self, content: types.Content) -> None:
        """Serialize a Content object and append it to the session file."""
        if not self._session_file:
            return
        entry_id = _new_id()
        entry: dict = {
            "type": "message",
            "id": entry_id,
            "parent_id": self._last_id,
            "ts": _now(),
            "role": content.role,
            "parts": _serialize_parts(content.parts),
        }
        self._write(entry)
        self._last_id = entry_id

    # -----------------------------------------------------------------------
    # Session listing
    # -----------------------------------------------------------------------

    @staticmethod
    def list_sessions(limit: int = 10) -> list[dict]:
        """
        Return recent sessions sorted by modification time (newest first).
        Each dict has: session_id, ts, cwd, message_count.
        """
        if not os.path.isdir(_SESSIONS_DIR):
            return []

        sessions: list[dict] = []
        for fname in os.listdir(_SESSIONS_DIR):
            if not fname.endswith(".jsonl"):
                continue
            fpath = os.path.join(_SESSIONS_DIR, fname)
            try:
                header, msg_count = _read_session_meta(fpath)
                if header:
                    sessions.append({
                        "session_id": fname[:-6],  # strip .jsonl
                        "ts": header.get("ts", ""),
                        "cwd": header.get("cwd", ""),
                        "message_count": msg_count,
                        "mtime": os.path.getmtime(fpath),
                    })
            except Exception:
                continue

        sessions.sort(key=lambda s: s["mtime"], reverse=True)
        return sessions[:limit]

    # -----------------------------------------------------------------------
    # Internal helpers
    # -----------------------------------------------------------------------

    def _write(self, obj: dict) -> None:
        with open(self._session_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(obj, ensure_ascii=False) + "\n")


# ---------------------------------------------------------------------------
# Serialization
# ---------------------------------------------------------------------------

def _serialize_parts(parts: list) -> list[dict]:
    result: list[dict] = []
    for part in parts:
        if part.text is not None:
            result.append({"type": "text", "text": part.text})
        elif part.function_call is not None:
            result.append({
                "type": "function_call",
                "name": part.function_call.name,
                "args": dict(part.function_call.args or {}),
            })
        elif part.function_response is not None:
            result.append({
                "type": "function_response",
                "name": part.function_response.name,
                "response": dict(part.function_response.response or {}),
            })
    return result


def _deserialize_content(entry: dict) -> types.Content | None:
    role = entry.get("role")
    raw_parts = entry.get("parts", [])
    if not role or not raw_parts:
        return None

    parts: list[types.Part] = []
    for p in raw_parts:
        kind = p.get("type")
        if kind == "text":
            parts.append(types.Part.from_text(text=p["text"]))
        elif kind == "function_call":
            parts.append(types.Part.from_function_call(
                name=p["name"],
                args=p.get("args", {}),
            ))
        elif kind == "function_response":
            parts.append(types.Part.from_function_response(
                name=p["name"],
                response=p.get("response", {}),
            ))

    if not parts:
        return None
    return types.Content(role=role, parts=parts)


# ---------------------------------------------------------------------------
# File helpers
# ---------------------------------------------------------------------------

def _read_session_meta(fpath: str) -> tuple[dict | None, int]:
    """Read just the header and count messages without loading all content."""
    header: dict | None = None
    msg_count = 0
    with open(fpath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if obj.get("type") == "session" and header is None:
                header = obj
            elif obj.get("type") == "message":
                msg_count += 1
    return header, msg_count


def _new_id() -> str:
    return uuid.uuid4().hex


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()
