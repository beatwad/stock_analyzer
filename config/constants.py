from pathlib import Path

ROOT_DIR = Path(__file__).parent.parent

LOG_DIR = ROOT_DIR / "logs"
REPORTS_DIR = ROOT_DIR / "reports"
BROWSER_SESSION_DIR = ROOT_DIR / "browser_session"

BROWSER_STORAGE_STATE = BROWSER_SESSION_DIR / "state.json"
SA_BROWSER_STORAGE_STATE = BROWSER_SESSION_DIR / "sa_state.json"
MT_BROWSER_STORAGE_STATE = BROWSER_SESSION_DIR / "mt_state.json"

for _dir in (LOG_DIR, REPORTS_DIR, BROWSER_SESSION_DIR):
    _dir.mkdir(parents=True, exist_ok=True)
