import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

class Agent:
    def __init__(self, system_instruction: str = "You are a helpful AI assistant."):
        self.client = genai.Client()
        self.model_name = 'gemini-2.5-flash'
        
        self.history = []
        self.system_instruction = system_instruction
        
    def send_message(self, user_text: str) -> str:
        """
        Sends a message to the model, appends the response to history, and returns the text.
        """
        self.history.append(
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=user_text)]
            )
        )
        
        response = self.client.models.generate_content(
            model=self.model_name,
            contents=self.history,
            config=types.GenerateContentConfig(
                system_instruction=self.system_instruction,
                temperature=0.7,
            )
        )
        
        if response.candidates and response.candidates[0].content:
            model_content = response.candidates[0].content
            self.history.append(model_content)
            
            return response.text
        
        return "No response generated."

if __name__ == "__main__":
    print("Initializing Agent...")
    agent = Agent(system_instruction="You are a friendly coding assistant. Keep answers brief.")
    
    msg1 = "Hello! Who are you?"
    print(f"\nUser: {msg1}")
    reply1 = agent.send_message(msg1)
    print(f"Agent: {reply1}")
    
    msg2 = "What did I just ask you?"
    print(f"\nUser: {msg2}")
    reply2 = agent.send_message(msg2)
    print(f"Agent: {reply2}")
