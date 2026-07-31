"""
main.py — entry point for the Simple Agent Harness.

Run:
    python main.py
"""

import sys
from simple_agent.agent import Agent


def main() -> None:
    print("Initializing agent...")
    agent = Agent()

    tool_names = list(agent.registry._handlers.keys())
    print(f"Tools loaded: {', '.join(tool_names)}")
    print("\n=======================================================")
    print("Agent ready. Type 'exit' or 'quit' to stop.")
    print("=======================================================\n")

    while True:
        try:
            user_input = input("You: ").strip()

            if user_input.lower() in {"exit", "quit"}:
                print("Goodbye!")
                break

            if not user_input:
                continue

            agent.send_message(user_input)
            print()

        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except Exception as e:
            print(f"\033[31mError: {e}\033[0m\n")


if __name__ == "__main__":
    main()
