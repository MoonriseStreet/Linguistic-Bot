"""Bot config: BOT_TOKEN from env, DB_PATH. Run from project root or set DB_PATH."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env from project root (parent of python_bot)
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(_PROJECT_ROOT / ".env")

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN") or os.getenv("BOT_TOKEN")
DB_PATH = os.getenv("DB_PATH") or str(_PROJECT_ROOT / "sources" / "bible.db")
