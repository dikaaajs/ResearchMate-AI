"""Application configuration loaded from environment variables."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT_DIR = Path(__file__).resolve().parent.parent
DOCUMENTS_DIR = Path(os.getenv("DOCUMENTS_DIR", ROOT_DIR / "documents"))
CHECKPOINT_DB = Path(os.getenv("CHECKPOINT_DB", ROOT_DIR / "data" / "checkpoints.sqlite"))
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
GOOGLE_MODEL = os.getenv("GOOGLE_MODEL", "gemini-2.0-flash")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "")
MAX_RESEARCH_RETRIES = max(0, int(os.getenv("MAX_RESEARCH_RETRIES", "1")))
