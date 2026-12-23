import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
from event_collector import EventCollector
from simulator import run_scenario
from detector import RansomDetector
from features import extract_window_features, group_into_windows

class LabTest(unittest.TestCase):
    def test_watchdog(self):
        model = RansomDetector()
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "lab"
            collector = EventCollector(root, Path(tmp) / "events.jsonl")
            collector.start()
            self.addCleanup(collector.stop)
            with patch("simulator.LAB_DIR", root):
                for suspicious, n in [(False,30),(True,45),(False,10),(True,10),(True,100)]:
                    name = "Mass-change simulation" if suspicious else "Legitimate backup"
                    events, elapsed = run_scenario(name, collector, n)
                    self.assertTrue(events)
                    results = [model.score(extract_window_features(g)) for g in group_into_windows(events)]
                    print(name, n, len(events), [r['alert'] for r in results], flush=True)
                    self.assertEqual(any(r['alert'] for r in results), suspicious)
            collector.stop()

if __name__ == "__main__":
    unittest.main()
