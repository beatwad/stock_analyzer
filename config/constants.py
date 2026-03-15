from pathlib import Path

ROOT_DIR = Path(__file__).parent.parent

LOG_DIR = ROOT_DIR / "logs"
REPORTS_DIR = ROOT_DIR / "reports"
DATA_CACHE_DIR = ROOT_DIR / "data_cache"
BROWSER_SESSION_DIR = ROOT_DIR / "browser_session"

BROWSER_STORAGE_STATE = BROWSER_SESSION_DIR / "state.json"

for _dir in (LOG_DIR, REPORTS_DIR, DATA_CACHE_DIR, BROWSER_SESSION_DIR):
    _dir.mkdir(parents=True, exist_ok=True)
