import os
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")
FRONTEND_DIR = PROJECT_ROOT / "frontend"
DATABASE_PATH = Path(os.getenv("MEDISCOPE_DATABASE_PATH", str(PROJECT_ROOT / "backend" / "research_history.db")))
PUBMED_EMAIL = os.getenv("PUBMED_EMAIL", "")
PUBMED_API_KEY = os.getenv("PUBMED_API_KEY", "")
NLI_MODEL = os.getenv("MEDISCOPE_NLI_MODEL", "")
MAX_SEARCH_RESULTS = int(os.getenv("MEDISCOPE_MAX_SEARCH_RESULTS", "30"))
