import datetime
import os

def read_file(filepath: str) -> str:
    """Reads the contents of a file and returns it as a string.
    
    Args:
        filepath: The absolute or relative path to the file.
    """
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        return f"Error reading file: {e}"

def get_current_time() -> str:
    """Returns the current local time."""
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

AGENT_TOOLS = [read_file, get_current_time]
