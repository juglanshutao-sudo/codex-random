import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from transport import Case, exact, solve, step, variation
from wind import comparison, pair, verdict


class TransportTests(unittest.TestCase):
    def test_wrapped_hat_partial_cells(self):
        q = exact(Case("hat", 8, .5, 1), .6875)
        np.testing.assert_allclose(q, [1, .5, 0, 0, 0, 0, 0, .5])

    def test_cell_integrated_cosine(self):
        case = Case("sine", 63, .8, -1, .25)
        q = exact(case, .397)
        for i in (0, 15, 62):
            start = i / 63 - .25 / 63 + .397
            expected = .5 + .45 * 63 * (np.sin(2 * np.pi * (start + 1 / 63))
                                        - np.sin(2 * np.pi * start)) / (2 * np.pi)
            self.assertAlmostEqual(q[i], expected, places=13)

    def test_unit_cfl_signed_translation(self):
        q = np.array([1., 4., 3., 2., .25])
        for method in ("upwind", "minmod"):
            for sign in (-1, 1):
                np.testing.assert_array_equal(step(q, sign, method), np.roll(q, sign))

    def test_upwind_fourier_mode(self):
        case = Case("sine", 64, .4, -1, .5, .317)
        q, row = solve(case, "upwind")
        c = row["actual_cfl"]
        theta = 2 * np.pi / 64
        amps = .45 * np.sinc(1 / 64) * np.exp(1j * theta * np.arange(64))
        expected = .5 + np.real(amps * (1 - c + c * np.exp(1j * theta))**row["steps"])
        np.testing.assert_allclose(q, expected, rtol=0, atol=8e-15)
        self.assertLessEqual(c, case.cfl)
        self.assertAlmostEqual(c * row["steps"], case.time * case.cells)

    def test_tvd_and_mass_for_ragged_data(self):
        rng = np.random.default_rng(3901)
        q = rng.uniform(-.8, 1.5, 79)
        for c in (-.99, -.37, .02, .51, .95):
            u = step(q, c, "minmod")
            self.assertLessEqual(variation(u), variation(q) + 1e-13)
            self.assertAlmostEqual(q.sum(), u.sum(), places=13)
            self.assertTrue(u.min() >= q.min() and u.max() <= q.max())

    def test_integer_period_phase_is_equivalent(self):
        for shape in ("sine", "hat"):
            for speed in (-1, 1):
                ref = Case(shape, 64, 1, speed)
                for phase in (float(2**59), -float(2**59)):
                    shifted = Case(shape, 64, 1, speed, phase)
                    for time in (0, ref.time):
                        np.testing.assert_array_equal(exact(shifted, time), exact(ref, time))
                    for method in ("minmod", "upwind"):
                        q, metrics = solve(shifted, method)
                        target, truth = solve(ref, method)
                        np.testing.assert_array_equal(q, target)
                        self.assertEqual(metrics["l1"], truth["l1"])
                        self.assertEqual(metrics["linf"], truth["linf"])

    def test_zero_denominator_and_coarse_grid_ties(self):
        rows, comparisons = [], []
        for shape in ("sine", "hat"):
            case = Case(shape, 64, .5, 1, 0, 0)
            _, metrics = pair(case)
            comparisons.append(comparison(case, metrics))
            rows.extend(metrics)
        _, controls = pair(Case("hat", 64, 1, 1))
        summary = verdict(rows + controls, comparisons)
        for shape in ("sine", "hat"):
            self.assertIsNone(summary[shape]["median_ratio"])
            self.assertIsNone(summary[shape]["worst_ratio"])
            self.assertFalse(summary[shape]["passes"])
        for speed in (-1, 1):
            hat = Case("hat", 64, .5, speed, 0, 1/128)
            zero = comparison(hat, pair(hat)[1])
            self.assertEqual((zero["upwind_l1"], zero["minmod_l1"]), (0, 0))
            self.assertIsNone(zero["ratio"])
            self.assertFalse(zero["win"])
        sine = Case("sine", 4, .5, 1, 0, .125)
        tie = comparison(sine, pair(sine)[1])
        self.assertEqual(tie["ratio"], 1)
        self.assertGreater(tie["upwind_l1"], 0)
        self.assertFalse(tie["win"])

    def test_case_validation(self):
        for kwargs in ({"cells": 0}, {"cfl": 0}, {"cfl": 1.01}, {"time": -1},
                       {"time": float("inf")}, {"speed": float("nan")}):
            inputs = dict(shape="sine", cells=64, cfl=.5, speed=1)
            with self.assertRaises(ValueError):
                Case(**(inputs | kwargs))

    def test_cli_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            run = subprocess.run([sys.executable, "wind.py", "run", "--out", directory,
                                  "--time", "0", "--cells", "41"],
                                 capture_output=True, text=True, check=True)
            self.assertEqual([row["l1"] for row in json.loads(run.stdout)], [0, 0])
            with (Path(directory) / "profile.csv").open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 41)
            self.assertEqual(rows[20]["upwind"], rows[20]["exact"])
