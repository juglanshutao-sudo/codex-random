import json
from pathlib import Path
import unittest
from lantern import analyze
from partition import grouped

class PartitionTests(unittest.TestCase):
    def test_cross_session_ack_does_not_complete_another_request(self):
        rows = json.loads(Path("examples/interleaved.json").read_text())
        formula = "G (request -> F ack)"
        self.assertTrue(analyze(formula, [{k:v for k,v in r.items() if k!="key"} for r in rows])["value"])
        report = grouped(formula, rows, proof=True)
        self.assertFalse(report["passed"])
        a,b = report["partitions"]
        self.assertEqual((a["key"],a["value"],a["source_indices"]), ("a",False,[0,2]))
        self.assertEqual((b["key"],b["value"],b["source_indices"]), ("b",True,[1,3]))
        self.assertEqual({s["source_focus"] for s in a["explanation"]}, {0,2})

    def test_strong_next_uses_next_event_for_same_key(self):
        rows = [{"key":"a","holds":[]},{"key":"b","holds":["data"]},{"key":"a","holds":[]}]
        self.assertFalse(any(s["value"] for s in grouped("X data",rows)["partitions"]))
        with self.assertRaisesRegex(ValueError,"source event 1"):
            grouped("true",[rows[0], {"holds":[]}])
