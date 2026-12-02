"""Known-answer checks for the V3 explanation feature, written before it exists."""
from pathlib import Path
import unittest

from borrow_lens.model import parse
from borrow_lens.report import check


ROOT = Path(__file__).resolve().parents[1]


class WhyLiveKnownAnswers(unittest.TestCase):
    def test_loop_conflict_explains_the_shortest_path_to_next_use(self):
        source = (ROOT / "examples" / "loop_conflict.own").read_text()
        report = check(parse(source, "examples/loop_conflict.own"))
        explanation = report["static"]["diagnostics"][0].get("why_live")
        self.assertIsInstance(explanation, dict, "BL004 needs a separate why-live explanation")
        self.assertEqual(explanation["node_path"], [5, 6, 3])
        self.assertEqual(explanation["edge_count"], 2)
        self.assertEqual(explanation["target_use"]["span"]["line"], 12)
        self.assertEqual(explanation["kind"], "syntactic_cfg_future_use")
        self.assertFalse(explanation["execution_witness"])
        self.assertEqual(explanation["branch_feasibility"], "not_checked")


if __name__ == "__main__":
    unittest.main()
