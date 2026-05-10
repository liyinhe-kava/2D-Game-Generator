"""Bigmake configuration."""
import os

# LLM API settings
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai")  # openai | anthropic | template
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_API_BASE = os.getenv("LLM_API_BASE", "")  # for custom endpoints (Ollama, etc.)
LLM_TEMPERATURE = 0.7
LLM_MAX_TOKENS = 8192

# Agent settings
AGENT_TIMEOUT = 60  # seconds per agent step
MAX_RETRIES = 2

# Server
HOST = "127.0.0.1"
PORT = 5520
DEBUG = True

# Output
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
MAX_HISTORY = 50

# User data
USER_DATA_DIR = os.path.join(OUTPUT_DIR, "users")
USERS_FILE = os.path.join(USER_DATA_DIR, "users.json")
