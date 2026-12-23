from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
LAB_DIR = BASE_DIR / "lab_data"
LOG_DIR = BASE_DIR / "logs"
EVENT_LOG = LOG_DIR / "events.jsonl"
ALERT_LOG = LOG_DIR / "alerts.jsonl"

WINDOW_SECONDS = 5
BASELINE_EVENT_THRESHOLD = 18
MASS_CHANGE_COUNT = 45
BACKUP_COUNT = 30

LAB_DIR.mkdir(exist_ok=True)
LOG_DIR.mkdir(exist_ok=True)
