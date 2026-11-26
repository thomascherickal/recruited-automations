"""Central settings. Everything is overridable with environment variables."""
import os

try:  # optional: load .env if python-dotenv is installed
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")

# Model IDs change often. Override these in .env instead of editing code.
MODELS = {
    "openrouter": os.getenv("OPENROUTER_MODEL", "openrouter/free"),
    "gemini": os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
    "ollama": os.getenv("OLLAMA_MODEL", "llama3.2"),
    "claude": os.getenv("CLAUDE_MODEL", ""),  # empty = Claude Code default
}


def default_provider() -> str:
    return os.getenv("RECRUITED_PROVIDER", "openrouter")
