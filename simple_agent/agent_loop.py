"""
The manual agent loop.

Cycle:
  1. Stream a request to Gemini.
  2. Collect streamed text + any tool call requests.
  3. If tool calls present: execute via ToolRegistry, append results, loop.
  4. If no tool calls: return the final text response.
"""

import json
from typing import Callable
from google import genai
from google.genai import types

from simple_agent.tool_registry import ToolRegistry


def run_agent_loop(
    client: genai.Client,
    model_name: str,
    history: list[types.Content],
    system_instruction: str,
    registry: ToolRegistry,
    on_message: Callable[[types.Content], None] | None = None,
) -> str:
    """
    Run the agent loop until the model produces a final text response.

    Mutates history in place. Returns the final text from the model.
    on_message is called with each Content object as it is appended to history.
    """
    tool_config = types.Tool(function_declarations=registry.get_schemas())

    while True:
        full_text = ""
        function_calls: list[types.FunctionCall] = []

        # --- Stream the request ---
        stream = client.models.generate_content_stream(
            model=model_name,
            contents=history,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                tools=[tool_config],
                automatic_function_calling=types.AutomaticFunctionCallingConfig(
                    disable=True
                ),
            ),
        )

        # --- Consume stream, print text tokens as they arrive ---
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

        # --- Append model turn to history ---
        model_parts = []
        if full_text:
            model_parts.append(types.Part.from_text(text=full_text))
        for fc in function_calls:
            model_parts.append(types.Part.from_function_call(name=fc.name, args=fc.args))
        model_content = types.Content(role="model", parts=model_parts)
        history.append(model_content)
        if on_message:
            on_message(model_content)

        # --- Done if no tool calls ---
        if not function_calls:
            return full_text

        # --- Execute tool calls ---
        print()
        tool_response_parts = []
        for fc in function_calls:
            args = dict(fc.args) if fc.args else {}
            print(f"  \033[33m[tool]\033[0m {fc.name}({_fmt_args(args)})", flush=True)

            result = registry.dispatch(fc.name, args)

            preview = result[:300].replace("\n", " ")
            if len(result) > 300:
                preview += "..."
            print(f"  \033[32m[result]\033[0m {preview}\n", flush=True)

            tool_response_parts.append(
                types.Part.from_function_response(
                    name=fc.name,
                    response={"result": result},
                )
            )

        tool_content = types.Content(role="user", parts=tool_response_parts)
        history.append(tool_content)
        if on_message:
            on_message(tool_content)


def _fmt_args(args: dict) -> str:
    parts = []
    for k, v in args.items():
        v_str = str(v)
        if len(v_str) > 60:
            v_str = v_str[:60] + "..."
        parts.append(f"{k}={json.dumps(v_str)}")
    return ", ".join(parts)
