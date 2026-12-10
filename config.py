from pathlib import Path

APP_NAME = "CodeMind AI"
APP_VERSION = "0.1.0"
API_VERSION = "v1"

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
REPORTS_DIR = DATA_DIR / "reports"
DATABASE_PATH = DATA_DIR / "codemind.sqlite3"

def ensure_app_directories() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
