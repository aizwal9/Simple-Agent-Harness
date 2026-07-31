"""
Central configuration for the agent harness.
All tunable knobs live here so nothing is hardcoded in business logic.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# --- Model ---
MODEL_NAME = "gemini-2.5-flash"

# --- Vertex AI ---
GCP_PROJECT_ID = os.getenv("GCP_PROJECT_ID")
GCP_LOCATION = os.getenv("GCP_LOCATION", "us-central1")

# --- Tool limits ---
# Maximum bytes read_file will return before truncating
READ_FILE_MAX_BYTES = 200_000
# Maximum lines list_dir will return
LIST_DIR_MAX_ENTRIES = 500
# bash command timeout in seconds
BASH_TIMEOUT_SECONDS = 30
# Maximum bytes of bash output before truncating
BASH_MAX_OUTPUT_BYTES = 50_000
# Maximum grep result lines
GREP_MAX_LINES = 200
