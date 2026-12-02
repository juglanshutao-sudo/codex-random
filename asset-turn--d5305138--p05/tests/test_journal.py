import sqlite3
import tempfile
import unittest
from pathlib import Path
from journal import Journal

class HistoryRisk(unittest.TestCase):
    def test_failed_adjustment_keeps_original_after_reopen(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "counter.db"
            with Journal(path) as ledger:
                ledger.append({"operation":"reserve","window":[10,20]})
            with self.assertRaisesRegex(ValueError, "kit conflict"):
                with Journal(path) as ledger:
                    ledger.append({"operation":"adjust","window":[20,30]})
                    raise ValueError("kit conflict")
            with Journal(path) as ledger:
                self.assertEqual(ledger.records(), [{"operation":"reserve","window":[10,20]}])
