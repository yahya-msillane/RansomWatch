from pathlib import Path
import time
from config import LAB_DIR, BACKUP_COUNT, MASS_CHANGE_COUNT

def run_scenario(name, collector, count=None):
    """Create harmless dummy files only inside the project's lab_data folder."""
    from tempfile import mkdtemp
    collector.clear_memory()
    start = time.monotonic()
    total = count or (BACKUP_COUNT if name == "Legitimate backup" else MASS_CHANGE_COUNT)
    folder = Path(mkdtemp(dir=LAB_DIR, prefix="run_"))
    time.sleep(0.1)

    if name == "Legitimate backup":
        # A backup-like workload: create and update a modest number of backup copies.
        for i in range(total):
            p = folder / f"backup_{i:03d}.txt"
            p.write_text(f"Harmless backup fixture {i}\n", encoding="utf-8")
            p.write_text(f"Updated backup fixture {i}\n", encoding="utf-8")
            time.sleep(0.30)
    else:
        # A suspicious-looking but benign mass-rename workload. No encryption occurs.
        for i in range(total):
            p = folder / f"document_{i:03d}.txt"
            p.write_text(f"Dummy document {i}; not sensitive.\n", encoding="utf-8")
        time.sleep(0.2)
        for i in range(total):
            p = folder / f"document_{i:03d}.txt"
            if p.exists():
                p.rename(folder / f"document_{i:03d}.simulated")
                time.sleep(0.012)

    time.sleep(0.4)  # allow watchdog's event queue to flush
    return [e for e in collector.snapshot() if Path(e["path"]).parent == folder], time.monotonic() - start
