import csv
from fractions import Fraction as F
from io import StringIO
from pathlib import Path
import unittest

from audit import clocks, errors, full_word_reference
from bitbank import Model, POLICIES, propagate, read_input


HERE = Path(__file__).resolve().parent


class AuditChecks(unittest.TestCase):
    def test_exact_full_words(self):
        model, traces = read_input(HERE / "examples/pulses.json")
        for name, pulses in traces.items():
            with self.subTest(name=name):
                ref = full_word_reference(model, pulses)
                self.assertEqual(ref["clock_bits"], [4] * 8)
                self.assertEqual(ref["words"], 2**32)
                self.assertEqual(ref["pmf"], propagate(model, pulses, "ideal")["pmf"])
        thirds = Model(3, F(1), 3, 0, 1)
        self.assertEqual(full_word_reference(thirds, [0, 1])["non_dyadic"], (2, 0, F(1, 3)))
        self.assertEqual(full_word_reference(thirds, [0, 3])["clock_bits"], [0, 0])

    def test_matched_radius_threshold_and_recross(self):
        model, traces = read_input(HERE / "examples/boundaries.json")
        for name, bits in [("radius-below", 1), ("radius-equal", 3), ("radius-above", 3)]:
            got = propagate(model, traces[name], "adaptive")["ledger"][0]
            self.assertEqual(got["bits_probability"], {bits: F(1)})
        for name, ideal, adaptive in [("threshold-below", F(15, 16), F(7, 8)),
                                      ("threshold-equal", 1, 1), ("threshold-above", 1, 1)]:
            self.assertEqual(propagate(model, traces[name], "ideal")["pmf"][1], ideal)
            self.assertEqual(propagate(model, traces[name], "adaptive")["pmf"][1], adaptive)
        for p in POLICIES:
            run = propagate(model, traces["saturated-recross"], p, diagnose=True)
            self.assertEqual(run["pmf"][2], 1)
            if p != "ideal":
                self.assertEqual(run["ledger"][7]["expected_spent"], 16)
                self.assertEqual(run["ledger"][2]["expected_before_or_at_hit"], 0)

    def test_clock_csv_consistency(self):
        model, traces = read_input(HERE / "examples/pulses.json")
        buf = StringIO()
        clocks(model, {"steady": traces["steady"]}, csv.writer(buf))
        rows = list(csv.DictReader(StringIO(buf.getvalue())))
        for p in POLICIES[1:]:
            cells = [r for r in rows if r["policy"] == p]
            cdf_delta, cumulative = F(0), F(0)
            for row in cells[:-1]:
                cdf_delta += F(row["pmf_minus_ideal"])
                cumulative += F(row["expected_clock_bits"])
                self.assertEqual(cdf_delta, F(row["cdf_minus_ideal"]))
                self.assertEqual(cumulative, F(row["expected_cumulative_bits"]))
                self.assertLessEqual(F(row["expected_bits_through_hit_this_clock"]),
                                     F(row["expected_clock_bits"]))
            self.assertEqual(cdf_delta + F(cells[-1]["pmf_minus_ideal"]), 0)
            self.assertEqual(cumulative, 16)

    def test_phase_control(self):
        model = Model(3, F(1), 8, 0, 1)
        early = errors(model, {"early": [3] + [0] * 7})["early"]
        late = errors(model, {"late": [0] * 7 + [3]})["late"]
        self.assertEqual(early["reverse"], 0)
        self.assertEqual(late["alternating"], 0)
        self.assertEqual(early["alternating"], late["reverse"])


if __name__ == "__main__":
    unittest.main()
