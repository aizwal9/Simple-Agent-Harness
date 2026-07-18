"""
The manual agent loop.

This is the core of the harness. Instead of letting the SDK call tools
automatically, we control the full cycle:

  1. Stream a request to Gemini.
  2. Collect the response (text + any tool call requests).
  3. If the model requested tool calls, execute them via the ToolRegistry.
  4. Append the results to history as tool_response messages.
  5. Loop back to step 1 until the model emits a final text response with no tool calls.
"""

import json
import sys
from google import genai
from google.genai import types

from tool_registry import ToolRegistry


def run_agent_loop(
    client: genai.Client,
    model_name: str,
    history: list[types.Content],
    system_instruction: str,
    registry: ToolRegistry,
) -> str:
    """
    Run the agent loop until the model produces a final text response.

    Mutates `history` in place to append new messages.
    Returns the final text from the model.
    """
    # Build the tool config from our registry's JSON schemas.
    # Using a dict here (not a Python callable) tells the SDK NOT to auto-execute.
    tool_config = types.Tool(
        function_declarations=registry.get_schemas()
    )

    while True:
        # --- Step 1: Stream the request ---
        full_text = ""
        function_calls: list[types.FunctionCall] = []

        stream = client.models.generate_content_stream(
            model=model_name,
            contents=history,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                tools=[tool_config],
                # Disable automatic function calling explicitly
                automatic_function_calling=types.AutomaticFunctionCallingConfig(
                    disable=True
                ),
            ),
        )

        # --- Step 2: Consume the stream, printing text as it arrives ---
        print("Agent: ", end="", flush=True)
        for chunk in stream:
            candidate = chunk.candidates[0] if chunk.candidates else None
            if not candidate:
                continue

            for part in candidate.content.parts:
                if part.text:
                    print(part.text, end="", flush=True)
                    full_text += part.text
                elif part.function_call:
                    function_calls.append(part.function_call)

        print()  # newline after streamed response

        # --- Step 3: Append the model's turn to history ---
        # Build parts list: text + any function calls
        model_parts = []
        if full_text:
            model_parts.append(types.Part.from_text(text=full_text))
        for fc in function_calls:
            model_parts.append(types.Part.from_function_call(name=fc.name, args=fc.args))

        history.append(types.Content(role="model", parts=model_parts))

        # --- Step 4: If no tool calls, we're done ---
        if not function_calls:
            return full_text

        # --- Step 5: Execute each tool call and collect results ---
        print()  # blank line before tool output
        tool_response_parts = []

        for fc in function_calls:
            # Args come in as a dict-like MapComposite; convert to plain dict
            args = dict(fc.args) if fc.args else {}
            print(f"  [tool] {fc.name}({_fmt_args(args)})", flush=True)

            result = registry.dispatch(fc.name, args)

            # Print a short preview of the result
            preview = result[:200].replace("\n", " ") + ("..." if len(result) > 200 else "")
            print(f"  [result] {preview}\n", flush=True)

            tool_response_parts.append(
                types.Part.from_function_response(
                    name=fc.name,
                    response={"result": result},
                )
            )

        # --- Step 6: Append tool results to history and loop again ---
        history.append(types.Content(role="user", parts=tool_response_parts))


def _fmt_args(args: dict) -> str:
    """Format tool call arguments for display, truncating long values."""
    parts = []
    for k, v in args.items():
        v_str = str(v)
        if len(v_str) > 60:
            v_str = v_str[:60] + "..."
        parts.append(f"{k}={json.dumps(v_str)}")
    return ", ".join(parts)
