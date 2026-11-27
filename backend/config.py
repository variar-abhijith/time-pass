
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Procurement rules
AUTO_APPROVAL_LIMIT = float(
    os.getenv("AUTO_APPROVAL_LIMIT", "50000")
)

# Gemini AI configuration
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-2.5-flash"
)

# SQLite database configuration
BASE_DIR = Path(__file__).resolve().parent

DATABASE_DIR = BASE_DIR / "database"
DATABASE_PATH = DATABASE_DIR / "procureflow.db"
