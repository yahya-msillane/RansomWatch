from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer
from utils import append_jsonl

class LabEventHandler(FileSystemEventHandler):
    def __init__(self, event_log, memory_events, lock):
        self.event_log = event_log
        self.memory_events = memory_events
        self.lock = lock

    def _record(self, kind, path, destination=None):
        row = {
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "event_type": kind,
            "path": str(path),
            "destination": str(destination) if destination else None,
            "is_directory": False,
        }
        append_jsonl(self.event_log, row)
        with self.lock:
            self.memory_events.append(row)

    def on_created(self, event):
        if not event.is_directory:
            self._record("created", event.src_path)

    def on_modified(self, event):
        if not event.is_directory:
            self._record("modified", event.src_path)

    def on_moved(self, event):
        if not event.is_directory:
            self._record("renamed", event.src_path, event.dest_path)

class EventCollector:
    def __init__(self, lab_dir, event_log):
        self.lab_dir = Path(lab_dir)
        self.event_log = Path(event_log)
        self.events = []
        self.lock = Lock()
        self.observer = None

    def start(self):
        if self.observer and self.observer.is_alive():
            return
        self.lab_dir.mkdir(parents=True, exist_ok=True)
        handler = LabEventHandler(self.event_log, self.events, self.lock)
        self.observer = Observer()
        self.observer.schedule(handler, str(self.lab_dir), recursive=True)
        self.observer.start()

    def stop(self):
        if self.observer:
            self.observer.stop()
            self.observer.join(timeout=3)
            self.observer = None

    def snapshot(self):
        with self.lock:
            return list(self.events)

    def clear_memory(self):
        with self.lock:
            self.events.clear()
