import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

from tools import AGENT_TOOLS

load_dotenv()

class Agent:
    def __init__(self, system_instruction: str = "You are a helpful AI assistant."):
        # Initialize the Gemini Client for Vertex AI.
        self.client = genai.Client(
            vertexai=True, 
            project=os.getenv("GCP_PROJECT_ID"), 
            location=os.getenv("GCP_LOCATION", "us-central1")
        )
        self.model_name = 'gemini-2.5-flash'
        
        # Upgrade: Instead of managing history manually, we use the SDK's Chat feature.
        # This automatically keeps track of conversation history, including tool calls!
        self.chat = self.client.chats.create(
            model=self.model_name,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.7,
                tools=AGENT_TOOLS,
            )
        )
        
    def send_message(self, user_text: str) -> str:
        """Sends a message to the agent and returns its text response."""
        response = self.chat.send_message(user_text)
        return response.text

if __name__ == "__main__":
    print("Initializing Agent...")
    agent = Agent(system_instruction="You are a friendly coding assistant. You can read files and check the time.")
    
    print("\n=======================================================")
    print("🤖 Agent is ready! Type 'exit' or 'quit' to stop.")
    print("Try asking for the time, or tell it to read a file.")
    print("=======================================================\n")
    
    # Step 4: The REPL (Read-Eval-Print Loop)
    while True:
        try:
            # 1. Read user input
            user_input = input("You: ")
            
            # Allow the user to gracefully exit
            if user_input.lower() in ['exit', 'quit']:
                print("Goodbye!")
                break
                
            if not user_input.strip():
                continue
                
            # 2. Eval (Send to Agent) & 3. Print (Display response)
            reply = agent.send_message(user_input)
            print(f"Agent: {reply}\n")
            
        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except Exception as e:
            print(f"Error: {e}\n")
