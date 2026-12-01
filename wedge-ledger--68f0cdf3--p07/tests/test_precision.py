import copy
import json
from pathlib import Path
import tempfile
import unittest
from decimal import Decimal as D

from core import analyze, InputError
from wedge import reopen

FOLDED = "step,logH,density\nA,0,0\nB,0.000000000001,2\nC,0.000000000002,0\n"


class PrecisionTests(unittest.TestCase):
    def test_reviewers_close_roots(self):
        a = analyze(FOLDED, "0", ["1.9"], ["1", "1.9"])
        self.assertEqual(a["targets"][0]["status"], "multiple")
        self.assertEqual(a["targets"][0]["logH_ranges"],
                         [["0.00000000000095"] * 2, ["0.00000000000105"] * 2])

    def test_single_intersections_of_different_targets_and_boundaries_separated(self):
        csv = "step,logH,density\na,999,0\nb,999.000000000001,999"
        r = analyze(csv, "0", ["0.000000000001", "0.000000000002"],
                    ["0.000000000003", "0.000000000004"])
        queries = [*r["targets"], r["gradient"]["low"], r["gradient"]["high"]]
        xs = [D(q["logH_ranges"][0][0]) for q in queries]
        ordered = [D("999"), *xs, D("999.000000000001")]
        self.assertTrue(all(l < h for l, h in zip(ordered, ordered[1:])))

    def test_legacy_colliding_archive_validated_then_recomputed(self):
        root = Path(__file__).resolve().parents[1]
        legacy = root / "evidence" / "precision-v1.json"
        old = json.loads(legacy.read_text())
        q = old["result"]["targets"][0]["logH_ranges"]
        self.assertEqual(q[0], q[1])
        fixed = reopen(legacy)
        self.assertEqual(fixed["schema"], "wedge-ledger/2")
        q = fixed["result"]["targets"][0]["logH_ranges"]
        self.assertLess(D(q[0][0]), D(q[1][0]))
        with tempfile.TemporaryDirectory() as tmp:
            corrupt = copy.deepcopy(old)
            corrupt["result"]["targets"] = []
            path = Path(tmp) / "invalid.json"
            path.write_text(json.dumps(corrupt))
            with self.assertRaises(InputError):
                reopen(path)
