"""Reads settings from the .env file so the rest of the code can use them."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

POLICY_DIR = ROOT / "data" / "policies"

# The agent always connects with the limited login, never the admin one.
APP_DB = {
    "host": os.getenv("DB_HOST", "127.0.0.1"),
    "port": int(os.getenv("DB_PORT", "5433")),
    "dbname": os.getenv("POSTGRES_DB", "helpdesk"),
    "user": "helpdesk_app",
    "password": os.getenv("APP_DB_PASSWORD", ""),
    "sslmode": os.getenv("DB_SSLMODE", "prefer"),  # hosted databases need "require"
}


def employee_code(employee_id: int) -> str:
    """The ID people see and say: employee 2 is E102."""
    return f"E{100 + employee_id}"


# Limits for the website, so visitors can't use up the free Groq quota. 0 means no limit.
VISITOR_LIMIT = int(os.getenv("VISITOR_LIMIT", "10"))
DAILY_LIMIT = int(os.getenv("DAILY_LIMIT", "60"))

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
SARVAM_API_KEY = os.getenv("SARVAM_API_KEY", "")

# Folders the code creates by itself (git ignores them)
CHROMA_DIR = ROOT / ".chroma"
MODEL_DIR = ROOT / ".models"
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

# LLMs: the big one writes answers, the small one does quick checks
ANSWER_MODEL = os.getenv("ANSWER_MODEL", "openai/gpt-oss-120b")
FAST_MODEL = os.getenv("FAST_MODEL", "openai/gpt-oss-20b")
# Groq's free plan has a daily limit per model. When one runs out, the next is tried.
BACKUP_MODELS = ["qwen/qwen3.8-27b", "openai/gpt-oss-20b", "openai/gpt-oss-120b"]

# Spots prompt injection. Gives a score from 0 (normal) to 1 (attack).
GUARD_MODEL = "meta-llama/llama-prompt-guard-2-86m"
GUARD_THRESHOLD = 0.5

# Voice
SPEECH_MODELS = ["whisper-large-v3-turbo", "whisper-large-v3"]  # the second is the backup
VOICE_NAME = os.getenv("VOICE_NAME", "en-IN-NeerjaNeural")

# Search settings
USE_RERANKER = os.getenv("USE_RERANKER", "true").lower() == "true"
MIN_RERANK_SCORE = float(os.getenv("MIN_RERANK_SCORE", "-8"))
