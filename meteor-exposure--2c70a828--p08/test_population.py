import csv
import io
import math
from pathlib import Path
import unittest

from meteor import analyze, render
from test_meteor import dataset


class PopulationSensitivity(unittest.TestCase):
    def test_real_closed_form(self):
        raw = Path("examples/leonids-1999.csv").read_bytes()
        nominal = analyze(raw)
        report = analyze(raw, r_relative=.1)
        exported = list(csv.DictReader(io.StringIO(render(report, "groups"))))
        for group, base, entry in zip(report["groups"], nominal["groups"], exported, strict=True):
            row = next(row for row in report["segments"]
                       if row["observer"] == group["observer"] and row["period"] == group["period"])
            rates = sorted(group["zhr"] * k ** (6.5-row["lm"]) for k in (.9, 1.1))
            self.assertAlmostEqual(float(entry["r_min_zhr"]), rates[0])
            self.assertAlmostEqual(float(entry["r_max_zhr"]), rates[1])
            self.assertEqual([group[k] for k in ("ci_low","ci_high")], [base[k] for k in ("ci_low","ci_high")])
            self.assertEqual(row["r_low"], row["r"]*.9)
            self.assertEqual(row["r_high"], row["r"]*1.1)

    def test_interior_extremum(self):
        g = analyze(Path("examples/mixed-lm.csv").read_bytes(), r_relative=.2)["groups"][0]
        # Exposure is 1.125/q + q. Direct differentiation gives q = sqrt(1.125).
        x = math.sqrt(1.125)
        self.assertAlmostEqual(g["r_scale_for_min_exposure"], x)
        self.assertAlmostEqual(g["r_max_zhr"], 12/(2*x))
        self.assertAlmostEqual(g["r_min_zhr"], 12/(.8+1.125/.8))
        for q in (.8, 1, 1.2):
            self.assertGreater(g["r_max_zhr"], 12/(q+1.125/q))

    def test_zero_and_flat(self):
        for n in (0, 17):
            g = analyze(dataset(dict(count=n)), r_relative=.25)["groups"][0]
            self.assertEqual((g["r_min_zhr"], g["r_max_zhr"]), (n,n))
            self.assertEqual(g["r_scale_for_min_exposure"], 1)
            self.assertEqual(g["r_scale_for_max_exposure"], 1)
            self.assertGreater(g["ci_high"], n)

    def test_reject_invalid_range(self):
        for fraction in (-.1, 0, 1e-22, .51, 1, 2, float("nan")):
            with self.subTest(fraction=fraction), self.assertRaises(ValueError):
                analyze(dataset({}), r_relative=fraction)
