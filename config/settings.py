"""Central configuration. Secrets stay in the project's local .env file."""

import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env", override=False)

# Local inference: Ollama runs Qwen on the user's Mac or a private company machine.
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3.5:4b")
OLLAMA_TIMEOUT_SECONDS = int(os.getenv("OLLAMA_TIMEOUT_SECONDS", "180"))
OLLAMA_FALLBACK_TIMEOUT_SECONDS = int(
    os.getenv("OLLAMA_FALLBACK_TIMEOUT_SECONDS", "90")
)

# Cloud inference: model IDs can be changed without editing application code.
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_FAST_MODEL = os.getenv("GEMINI_FAST_MODEL", "gemini-3.5-flash-lite")
GEMINI_ADVANCED_MODEL = os.getenv("GEMINI_ADVANCED_MODEL", "gemini-3.8-flash")
GEMINI_TIMEOUT_SECONDS = int(os.getenv("GEMINI_TIMEOUT_SECONDS", "30"))


# MySQL database configuration. Credentials are loaded from the local .env file.
DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "neuroroute_app")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "neuroroute")
