"""
Context Window Management & Compaction — Phase 5.

Provides:
  1. Token estimation for Content objects and history.
  2. Safe cut-point discovery (never breaks tool_call / tool_response pairs).
  3. LLM-based summarization with structured sections.
  4. History compaction and compaction record serialization.
"""

import json
from google import genai
from google.genai import types

from simple_agent.config import (
    MODEL_NAME,
    KEEP_RECENT_TOKENS,
    AUTO_COMPACT_THRESHOLD,
)


SUMMARIZE_PROMPT = """\
You are an expert conversation summarizer. Summarize the following conversation history between a User and a Coding Assistant into a concise, structured markdown summary.

Preserve all critical technical details including:
- Primary user goals and requirements
- Files created, modified, or examined (with exact paths)
- Key decisions made, commands executed, and tools used
- Errors encountered and how they were resolved
- Current state of the work and immediate next steps

Format the summary with the following markdown headers:
## Primary Goals
## Work Completed & Key Decisions
## Files & Code Context
## Current State & Next Steps

Be factual, direct, and concise. Do not include fluff.
"""


def estimate_text_tokens(text: str) -> int:
    """Rough estimation of tokens for a string (~4 chars per token)."""
    if not text:
        return 0
    return max(1, len(text) // 4)


def estimate_content_tokens(content: types.Content) -> int:
    """Estimate total tokens in a Content object."""
    tokens = 4  # overhead per message
    for part in content.parts:
        if part.text:
            tokens += estimate_text_tokens(part.text)
        elif part.function_call:
            tokens += estimate_text_tokens(part.function_call.name)
            if part.function_call.args:
                tokens += estimate_text_tokens(json.dumps(dict(part.function_call.args)))
        elif part.function_response:
            tokens += estimate_text_tokens(part.function_response.name)
            if part.function_response.response:
                tokens += estimate_text_tokens(json.dumps(dict(part.function_response.response)))
    return tokens


def estimate_history_tokens(history: list[types.Content]) -> int:
    """Estimate total tokens across an entire list of Content objects."""
    return sum(estimate_content_tokens(c) for c in history)


def find_cut_point(history: list[types.Content], keep_recent_tokens: int = KEEP_RECENT_TOKENS) -> int:
    """
    Find an index `i` in `history` to split into:
      messages_to_summarize = history[:i]
      messages_to_keep = history[i:]

    Rules for a safe cut point:
      - Traverses backwards from end of history until `keep_recent_tokens` is accumulated.
      - Never cuts between a function_call (model) and function_response (user).
      - Cuts only at a user turn that starts a new conversational step (i.e. contains text).
      - Returns 0 if history is too short to cut.
    """
    if len(history) <= 2:
        return 0

    accumulated_tokens = 0
    cut_candidate = 0

    # Walk backwards
    for idx in range(len(history) - 1, -1, -1):
        content = history[idx]
        accumulated_tokens += estimate_content_tokens(content)

        if accumulated_tokens >= keep_recent_tokens:
            # Check if this index is a valid boundary
            # A valid boundary is a user message that has regular text (a new turn)
            # and is not purely a tool response.
            if content.role == "user":
                has_text = any(p.text is not None for p in content.parts)
                has_fn_response = any(p.function_response is not None for p in content.parts)
                if has_text and not has_fn_response:
                    cut_candidate = idx
                    break

    # If we found a candidate and it leaves at least 2 messages to summarize
    if cut_candidate >= 2:
        return cut_candidate

    return 0


def format_messages_for_summary(messages: list[types.Content]) -> str:
    """Format a list of Content messages into readable text for the summarizer prompt."""
    lines: list[str] = []
    for c in messages:
        role = "User" if c.role == "user" else "Assistant"
        for p in c.parts:
            if p.text:
                lines.append(f"{role}: {p.text}")
            elif p.function_call:
                args_str = json.dumps(dict(p.function_call.args or {}))
                lines.append(f"Assistant [called tool {p.function_call.name} with {args_str}]")
            elif p.function_response:
                resp_preview = json.dumps(dict(p.function_response.response or {}))
                if len(resp_preview) > 300:
                    resp_preview = resp_preview[:300] + "..."
                lines.append(f"Tool [{p.function_response.name} returned {resp_preview}]")
    return "\n".join(lines)


def summarize_messages(
    client: genai.Client,
    model_name: str,
    messages: list[types.Content],
    previous_summary: str | None = None,
) -> str:
    """Use Gemini to summarize older conversation turns."""
    formatted_convo = format_messages_for_summary(messages)
    
    prompt_text = SUMMARIZE_PROMPT + "\n\n"
    if previous_summary:
        prompt_text += f"### Previous Context Summary\n{previous_summary}\n\n"
    prompt_text += f"### Conversation History to Summarize\n{formatted_convo}\n"

    response = client.models.generate_content(
        model=model_name,
        contents=[
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=prompt_text)],
            )
        ],
        config=types.GenerateContentConfig(
            temperature=0.2,
        ),
    )
    return response.text or "Summary generation failed."


def create_summary_turn(summary_text: str) -> tuple[types.Content, types.Content]:
    """
    Create a pair of (user, model) Content turns that inject the summary
    cleanly into conversation history.
    """
    user_turn = types.Content(
        role="user",
        parts=[
            types.Part.from_text(
                text=f"[Conversation History Summary]\nBelow is a summary of previous work in this session:\n\n{summary_text}"
            )
        ],
    )
    model_turn = types.Content(
        role="model",
        parts=[
            types.Part.from_text(
                text="I have reviewed the summary of our prior work and context. I am ready to continue."
            )
        ],
    )
    return user_turn, model_turn
