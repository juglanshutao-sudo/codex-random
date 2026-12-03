"""Recreate three independent reviewers' inputs and the brief's raw audit trail."""
import contextlib
import csv
import io
import json
import random
import tempfile
import unittest
from pathlib import Path

from sightline import ROOT, experiment, load_route, run


class ReviewInputs(unittest.TestCase):
    def test_review_profiles(self):
        cfg = load_route(ROOT / "data/route.json")
        cases = json.loads((ROOT / "data/review-cases.json").read_text())
        for case in cases:
            with self.subTest(case=case["name"]):
                cfg["slope_mm_per_m"] = case["slope"]
                cfg["direction_gap_mm_per_m"] = [case["gap"]] * 6
                rows, _, _ = experiment(cfg, random.Random(33), 0)
                got = {r["layout"]:r["end_error_mm"] for r in rows if r["mode"]=="interpolated"}
                for name, expected in zip(("station","route","offset"),case["interpolated_mm"]):
                    self.assertAlmostEqual(got[name], expected, places=7)

    def test_weak_peg_report(self):
        cfg = load_route(ROOT / "data/route.json")
        cfg["peg"]["distance_pairs_m"] = [[20,20],[20.005,19.995]]
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            dest = Path(d)
            run(cfg, dest, 2, 41, .12)
            with (dest / "pegs.csv").open() as fp:
                row = next(csv.DictReader(fp))
            self.assertAlmostEqual(float(row["abs_delta_q_m"]), .01, places=9)
            self.assertAlmostEqual(float(row["slope_sd_mm_per_m"]), 24., places=7)
            svg = (dest / "figure.svg").read_text()
            self.assertIn("+0.100",svg)
            self.assertIn("1、6",svg)
