import csv
from fractions import Fraction as F
import json
from math import gcd
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from cases import mechanism_controls, study_cases
from forest_check import audit
from network import parse_circuit, measure
from weave import compare_deletions, fraction_text, run_mechanism


class MechanismTests(unittest.TestCase):
    def test_reroute_controls_and_zero_denominator(self):
        cases = dict(mechanism_controls())
        cases.update({n: c for n, _, _, c in study_cases()})
        expected = [
            ("equal-current-short", "test", F(1,2), F(1,2), F(1,2), "finite_reroute"),
            ("equal-current-long", "test", F(1,2), F(5,6), F(3,2), "finite_reroute"),
            ("current-rank-reversal", "high-r60", F(1,3), F(1,3), 10, "finite_reroute"),
            ("balanced", "cross", 0, F(1,2), 0, "finite_reroute"),
            ("pendant-loop", "spur", 0, 1, 0, "unloaded_bridge"),
            ("floating", "float", 0, 1, 0, "unloaded_bridge"),
            ("series", "left", 1, 1, None, "terminal_bridge"),
            ("open", "isolated", None, None, None, "already_open"),
        ]
        for name, edge, current, leverage, delta, kind in expected:
            with self.subTest(case=name, edge=edge):
                c = parse_circuit(cases[name])
                rows = compare_deletions(c, measure(c))
                row = next(row for row in rows if row["edge"] == edge)
                self.assertEqual((row["current_A"], row["leverage"], row["predicted_delta_ohm"],
                                  row["prediction_kind"]), (current, leverage, delta, kind))
                self.assertTrue(row["prediction_exact"])

    def test_mechanism_with_distinct_forest_oracle(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            summary = run_mechanism(folder)
            self.assertEqual(summary["outcomes"], {"already_open": 1, "new_open": 28,
                                                  "unchanged": 6, "increased": 233})
            self.assertTrue(summary["H3_exact"])
            self.assertEqual(len(audit(folder)), 15)
            with (folder/"predictions.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 268)

    def test_large_rational_round_trip_through_cli(self):
        # Reproduction from the independent reviewer, using the normal JSON interface.
        resistors = []
        n, product = 2**97+1, 1
        while len(resistors) < 96:
            if gcd(n, product) == 1:
                resistors.append(n)
                product *= n
            n += 2
        edges = [[str(i), "s", "t", str(r)] for i, r in enumerate(resistors)]
        network = {"nodes":["s","t"], "source":"s", "sink":"t", "edges":edges}
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "range96.json"
            path.write_text(json.dumps(network))
            run = subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("weave.py")),
                                  "measure", str(path)], capture_output=True, text=True, check=True)
        baseline = 1 / sum(F(1,r) for r in resistors)
        after = 1 / sum(F(1,r) for r in resistors[1:])
        report = json.loads(run.stdout)
        self.assertEqual(report["measurement"]["effective_ohm"], fraction_text(baseline))
        self.assertEqual(len(report["deletions"]), 96)
        first = report["deletions"][0]
        self.assertTrue(first["prediction_exact"])
        self.assertEqual(first["after_ohm"], fraction_text(after))
        self.assertEqual(first["delta_ohm"], fraction_text(after-baseline))
        self.assertGreater(len(first["delta_ohm"].split("/")[1]), 4300)


if __name__ == "__main__":
    unittest.main()
