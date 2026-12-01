import gzip
import csv
import random
import tempfile
import unittest
from fractions import Fraction as F
from pathlib import Path

from experiment import run
from renewal import Law, LAWS, exact, inspect_path


class RenewalTests(unittest.TestCase):
    def test_hand_law(self):
        result = exact(Law("control", (1, 3), (1, 1)), 1)
        self.assertEqual(result["ordinary_gap"], 2)
        self.assertEqual(result["inspected_gap"], F(5, 2))
        self.assertEqual(result["full_wait"], F(7, 4))
        self.assertEqual(result["recorded_wait"], 1)
        self.assertEqual(result["censored"], F(1, 2))

    def test_closed_horizon_equal_event(self):
        law = Law("one", (1,), (1,))
        self.assertEqual(exact(law, 1)["censored"], 0)
        row = inspect_path(law, 1, random.Random(4))
        self.assertEqual((row["full_wait"], row["censored"]), (1, 0))

    def test_analytic_window_by_exhaustive_enumeration(self):
        for window in (1, 3, 7):
            law = Law("control", (2, 5), (3, 2))
            positions = [(l, phase, t) for l, w in zip(law.lengths, law.weights)
                         for _ in range(w) for phase in range(l) for t in range(window)]
            total = sum(min(l - phase, window - t) for l, phase, t in positions)
            self.assertEqual(exact(law, window)["recorded_wait"], F(total, len(positions)))

    def test_path_invariants(self):
        for law in LAWS:
            rng = random.Random(99)
            for i in range(100):
                row = inspect_path(law, 8, rng)
                self.assertLessEqual(row["cycle_start"], row["tick"])
                self.assertEqual(row["cycle_start"] + row["inspected_gap"], row["tick"] + row["full_wait"])
                self.assertGreater(row["full_wait"], 0)
                self.assertEqual(row["censored"], row["recorded_wait"] < row["full_wait"])

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp, "a"), Path(tmp, "b")
            self.assertEqual(run(a, 20, 1, 3), run(b, 20, 1, 3))
            for path in a.iterdir():
                self.assertEqual(path.read_bytes(), (b / path.name).read_bytes())
            with gzip.open(a / "observations.csv.gz", "rt") as f:
                self.assertEqual(len(list(csv.DictReader(f))), 27)
