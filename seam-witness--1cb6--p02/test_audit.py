import json
import tempfile
import unittest
from pathlib import Path

from audit import replay
from experiment import run


class AuditTests(unittest.TestCase):
    def test_trace_and_tampering(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            run(out)
            self.assertEqual(len(replay(out)), 194)
            path = out / "seams.json"
            original = path.read_text()
            trace = json.loads(original)
            trace["tiles/2/forward"]["immediate_costs"][3] += 1
            path.write_text(json.dumps(trace))
            with self.assertRaisesRegex(ValueError, "objective mismatch"):
                replay(out)
            path.write_text(original)
            summary = out / "summary.json"
            data = json.loads(summary.read_text())
            data["threshold_met"] = False
            summary.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, "summary disagrees"):
                replay(out)
