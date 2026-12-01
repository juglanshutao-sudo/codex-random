import csv
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from fringe import case_at, study
from optics import Film, incoherent, phase_powers, spectrum, summarize


class FilmTests(unittest.TestCase):
    def test_quarter_wave_admittance(self):
        for n in (1.0, math.sqrt(1.5), 1.38, 2.4):
            f = case_at(n, 1, 0)
            expected = ((f.n0 * f.ns - n ** 2) / (f.n0 * f.ns + n ** 2)) ** 2
            self.assertAlmostEqual(summarize(f, 7)["R"], expected, places=14)

    def test_absent_film_and_identical_media(self):
        for n in (0.7, 1.2, 2.4, 3.5):
            f = case_at(n, 0, 0.8)
            self.assertAlmostEqual(summarize(f, 15)["R"], 0.04, places=14)
        for film_index in (1.0, 1.5):
            for m in (5, 12):
                f = case_at(film_index, m, 0.4)
                self.assertAlmostEqual(summarize(f, 15)["R"], 0.04, places=14)

    def test_transmission_energy_and_reciprocity(self):
        f = Film(1.3, 2.1, 1.7, 233.5, 601, 0.2)
        reverse = Film(f.ns, f.n1, f.n0, f.thickness_nm, f.lambda0_nm, f.bandwidth)
        for sigma, _, r, t in spectrum(f, 33):
            self.assertAlmostEqual(r + t, 1, places=14)
            self.assertAlmostEqual(t, phase_powers(reverse, sigma)[1], places=14)

    def test_incoherent_agrees_with_ray_series(self):
        f = case_at(2.4, 8, 0.25)
        left = ((f.n0 - f.n1) / (f.n1 + f.n0)) ** 2
        right = ((f.n1 - f.ns) / (f.n1 + f.ns)) ** 2
        term = (1 - left) ** 2 * right
        total = left
        for _ in range(35):
            total += term
            term *= left * right
        r, t = incoherent(f)
        self.assertAlmostEqual(r, total, places=14)
        self.assertAlmostEqual(r + t, 1, places=14)

    def test_complete_phase_cycle(self):
        f = case_at(2.4, 8, 0.25)
        self.assertAlmostEqual(summarize(f, 37)["delta_R"], 0, places=13)

    def test_wavenumber_midpoints_and_monochromatic_limit(self):
        f = case_at(2.4, 8, 0.25)
        points = list(spectrum(f, 2))
        self.assertEqual(len(points), 2)
        self.assertAlmostEqual(points[0][0] * 550, 1 - 0.25 / 4)
        self.assertAlmostEqual(points[1][0] * 550, 1 + 0.25 / 4)
        self.assertEqual(len(list(spectrum(case_at(2.4, 8, 0), 21))), 1)

    def test_invalid_inputs(self):
        for bad in (0, -2, float("nan"), float("inf"), True):
            with self.assertRaises(ValueError):
                Film(bad, 1.3, 1.5, 100, 550, 0.2)
        with self.assertRaises(ValueError):
            case_at(2.4, 8, 2)
        with self.assertRaises(ValueError):
            list(spectrum(case_at(2.4, 8, 0), 0))

    def test_matrix_coverage(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = study(Path(tmp))
            self.assertTrue(all(value["pass"] for value in result["checks"].values()))
            with (Path(tmp) / "grid.csv").open() as stream:
                grid = list(csv.DictReader(stream))
            self.assertEqual(len(grid), 315)
            keys = {(r["index_case"], r["quarter_wave_multiple"], r["bandwidth"],
                     r["samples_requested"]) for r in grid}
            self.assertEqual(len(keys), len(grid))

    def test_case_cli_saves_profile(self):
        root = Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "profile.csv"
            run = subprocess.run([sys.executable, str(root / "fringe.py"), "case",
                                  str(root / "examples/one-cycle.json"), "--samples", "16",
                                  "--spectrum", str(path)], capture_output=True, text=True, check=True)
            data = json.loads(run.stdout)
            with path.open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 16)
            self.assertAlmostEqual(data["R"], sum(float(r["R"]) for r in rows) / 16)
