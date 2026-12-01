import csv
import gzip
import json
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

from diagnose import OUTCOMES, decompose, diagnostics
from experiment import study
from reduction import FAMILIES, SPANS, base_arrays, innovation_shift


class ExtensionTests(unittest.TestCase):
    def test_interpretations_change_only_sixteen_innovations(self):
        for span in SPANS:
            a = base_arrays(span, 7, "below-floor")
            b = base_arrays(span, 7, "relative-20")
            for family in FAMILIES:
                changed = [(x, y) for x, y in zip(a[family], b[family]) if x != y]
                self.assertEqual(len(changed), 16)
                for x, y in changed:
                    self.assertEqual(Fraction(y), Fraction(x)*2**span)
            self.assertEqual(a, base_arrays(span, 7))
        with self.assertRaises(ValueError):
            innovation_shift(64, "unknown")

    def test_hand_derived_four_outcomes_and_level_residuals(self):
        big = 2.0**54
        block_values = [big, 1., -big, 0.]
        for true, expected in [(1, "merge_lost_hit"), (0, "merge_recovered_hit"),
                               (2, "both_miss")]:
            actual, oracle_merge, local, merge, levels, outcome = decompose(
                block_values, Fraction(true), float(true))
            self.assertEqual((actual, oracle_merge, local, merge, levels, outcome),
                             (0., 1., 1-true, -1, [-1, 0], expected))
        self.assertEqual(decompose([1., 2.], Fraction(3), 3.)[-1], "both_hit")

    def test_fraction_audit_checks_source_and_covers_all_primary_rows(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            dataset = root / "study"
            study(dataset, 1, 3, "relative-20")
            self.assertEqual(json.loads((dataset/"protocol.json").read_text())["tiny_rule"], "relative-20")
            output = root / "audit"
            output.mkdir()
            diagnostics(dataset, "relative-20", output)
            summary = json.loads((output/"summary.json").read_text())
            self.assertEqual(summary["primary_cases"], 24)
            for stats in summary["policies"].values():
                self.assertEqual(sum(stats[k] for k in OUTCOMES), 24)
                self.assertEqual(stats["actual_hits"], stats["both_hit"] + stats["merge_recovered_hit"])
            with gzip.open(output/"cases.csv.gz", "rt") as stream:
                self.assertEqual(len(list(csv.DictReader(stream))), 120)
            bad = root / "bad"
            bad.mkdir()
            with self.assertRaisesRegex(ValueError, "生成规则|选块|分数树"):
                diagnostics(dataset, "below-floor", bad)


if __name__ == "__main__":
    unittest.main()
