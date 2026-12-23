from collections import Counter
from datetime import datetime
import pandas as pd

FEATURE_COLUMNS = [
    "created", "modified", "renamed", "total_events", "unique_paths",
    "rename_ratio", "distinct_extensions", "extension_changes"
]

def _parse_time(value):
    return datetime.fromisoformat(value)

def extract_window_features(events):
    if not events:
        return {key: 0 for key in FEATURE_COLUMNS}
    counts = Counter(e.get("event_type", "other") for e in events)
    paths = {e.get("path", "") for e in events}
    extensions = set()
    changed = 0
    for event in events:
        path = event.get("destination") or event.get("path", "")
        suffix = __import__("pathlib").Path(path).suffix.lower()
        if suffix:
            extensions.add(suffix)
        source = __import__("pathlib").Path(event.get("path", "")).suffix.lower()
        dest = __import__("pathlib").Path(event.get("destination") or "").suffix.lower()
        if event["event_type"] == "renamed" and source != dest:
            changed += 1
    total = len(events)
    return {
        "created": counts["created"],
        "modified": counts["modified"],
        "renamed": counts["renamed"],
        "total_events": total,
        "unique_paths": len(paths),
        "rename_ratio": counts["renamed"] / max(total, 1),
        "distinct_extensions": len(extensions),
        "extension_changes": changed,
    }

def group_into_windows(events, window_seconds=5):
    if not events:
        return []
    ordered = sorted(events, key=lambda e: e["timestamp"])
    groups, current, start = [], [], None
    for event in ordered:
        stamp = _parse_time(event["timestamp"])
        if start is None:
            start = stamp
        if (stamp - start).total_seconds() >= window_seconds and current:
            groups.append(current)
            current, start = [], stamp
        current.append(event)
    if current:
        groups.append(current)
    return groups

def feature_frame(events, window_seconds=5):
    rows = [extract_window_features(group) for group in group_into_windows(events, window_seconds)]
    return pd.DataFrame(rows, columns=FEATURE_COLUMNS)
