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
}

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
SARVAM_API_KEY = os.getenv("SARVAM_API_KEY", "")
