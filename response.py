from datetime import datetime, timezone
from utils import append_jsonl
from config import ALERT_LOG

def simulate_response(detection, evidence_count):
    """Record a simulated response recommendation; never modifies or blocks files."""
    action = {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
        "status": "SIMULATED_ONLY",
        "recommendation": "Review the alert and isolate the lab VM manually if required.",
        "would_do": ["notify analyst", "preserve event evidence", "request human review"],
        "automatic_process_termination": False,
        "automatic_file_changes": False,
        "detection": detection,
        "evidence_events": evidence_count,
    }
    append_jsonl(ALERT_LOG, action)
    return action
