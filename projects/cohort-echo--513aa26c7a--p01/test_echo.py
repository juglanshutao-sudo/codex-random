import csv
from fractions import Fraction
import gzip
from itertools import groupby
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from demography import AGES, compare, reported, simulate, whipple
from echo import read_table
from grid import outcome_rows

HERE = Path(__file__).resolve().parent


class PopulationTest(unittest.TestCase):
    def test_whipple_landmarks(self):
        self.assertEqual(whipple({a: 10 for a in AGES})["index"], 100)
        self.assertEqual(whipple({a: 10 * (a % 5 == 0) for a in AGES})["index"], 500)
        self.assertIsNone(whipple({a: 0 for a in AGES})["index"])

    def test_integer_moves(self):
        self.assertEqual(reported({28: 3, 29: 0, 30: 0}, Fraction(1, 2)),
                         {28: 1, 29: 0, 30: 2})

    def test_counterexample(self):
        for gap in [1, 5]:
            truths, obs = zip(*(simulate(2010, gap, 100, Fraction(2, 5), None, 0, mode)
                                for mode in [False, True]))
            self.assertEqual(obs[0][2010], obs[1][2010])
            self.assertNotEqual(truths[0][2010], truths[1][2010])
            for t in truths:
                self.assertEqual(sum(t[2010].values()), sum(t[2010 + gap].values()))
            predictions = [compare(d)[0]["diagnosis"] for d in obs]
            if gap == 1:
                self.assertNotEqual(obs[0][2011], obs[1][2011])
                self.assertEqual(predictions, ["age_locked", "cohort_locked"])
            else:
                self.assertEqual(predictions, ["ambiguous"] * 2)

    def test_single_birth_and_boundaries(self):
        _, data = simulate(2010, 5, 100, Fraction(0), 1965, 900)
        s, _, cohorts = compare(data)
        self.assertEqual(s["diagnosis"], "cohort_locked")
        self.assertEqual(s["edges"]["exiting_population_first"], 500)
        self.assertEqual(s["edges"]["entering_population_second"], 500)
        self.assertEqual(len(s["score_first_ages"]), 35)
        peak = next(row for row in cohorts if row[0] == 1965)
        self.assertEqual((peak[2], peak[3], peak[4], peak[7]), (45, 50, 1000, 1000))

    def test_only_second_wave_edge_feature(self):
        for spike_age in (23, 62):
            data = {y: {a: 100 + 900 * (y == 2020 and a == spike_age)
                        for a in range(21, 65)} for y in (2010, 2020)}
            s = compare(data)[0]
            self.assertEqual((s["diagnosis"], s["reason"]), ("ambiguous", "weak_first_wave_signal"))
            self.assertEqual(s["signal_rms"]["first"], 0)
            second = [s["signal_rms"]["second_at_same_age"], s["signal_rms"]["second_at_same_cohort"]]
            self.assertEqual(min(second), 0)
            self.assertGreater(max(second), 0.49)
            self.assertEqual(s["edges"]["entering_population_second"], 1900 if spike_age == 23 else 1000)

    def test_short_support_and_missing_neighbors(self):
        sparse = {year: {a: 10 for a in AGES} for year in [2010, 2050]}
        s = compare(sparse)[0]
        self.assertEqual(s["reason"], "insufficient_pairs")
        sparse[2011] = sparse.pop(2050)
        self.assertEqual(compare(sparse)[0]["score_first_ages"], list(range(25, 60)))

    def test_cli_roundtrip_and_duplicate(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            def cli(*args):
                return subprocess.run([sys.executable, "-B", str(HERE / "echo.py"), *args],
                                      capture_output=True, text=True)
            self.assertEqual(cli("simulate", "--out", root / "a").returncode, 0)
            src = root / "a/observed.csv"
            self.assertEqual(cli("analyze", src, "--out", root / "b").returncode, 0)
            for output in ["summary.json", "age.csv", "birth.csv", "observed.csv"]:
                self.assertEqual((root / "a" / output).read_bytes(), (root / "b" / output).read_bytes())
            self.assertEqual(cli("simulate", "--out", root / "b").returncode, 2)
            with src.open("a") as f:
                f.write("2010,23,100\n")
            bad = cli("analyze", src, "--out", root / "bad")
            self.assertEqual(bad.returncode, 2)
            self.assertIn("重复", bad.stderr)
            self.assertFalse((root / "bad").exists())

    def test_tail_digit_evidence_separate_from_alignment(self):
        table = read_table(HERE / "evidence/v3/non05.csv")
        s = compare(table)[0]
        self.assertEqual(s["diagnosis"], "age_locked")
        self.assertEqual(s["whipple"]["2000"]["index"], 100)
        digits = s["digit_profile"]["2000"]
        self.assertEqual([digits[k]["count"] for k in [0, 2, 3, 5]], [412, 572, 252, 412])
        self.assertAlmostEqual(sum(r["share"] for r in digits), 1)

    def test_grid_raw_and_conditional_denominators(self):
        dest = HERE / "evidence/v3/grid"
        with (dest / "cases.csv").open() as f:
            cases = {r["case"]: r for r in csv.DictReader(f)}
        recomputed = set()
        with gzip.open(dest / "raw.csv.gz", "rt") as f:
            for case, rows in groupby(csv.DictReader(f), key=lambda r: r["case"]):
                tables = {}
                for row in rows:
                    tables.setdefault(int(row["year"]), {})[int(row["age"])] = int(row["observed_count"])
                result = compare(tables)[0]
                self.assertEqual(result["diagnosis"], cases[case]["residual"])
                recomputed.add(case)
        self.assertEqual(recomputed, set(cases))
        self.assertEqual(len(cases), 792)
        with (dest / "rates.csv").open() as f:
            summary = [r for r in csv.DictReader(f) if r["dimension"] == "all" and r["method"] == "residual"]
        for row in summary:
            unique = row["truth_scope"] == "unique"
            group = [c for c in cases.values() if bool(c["truth"]) == unique]
            called = [c for c in group if c["residual"] != "ambiguous"]
            self.assertAlmostEqual(float(row["coverage"]), len(called) / len(group))
            if unique:
                wrong = sum(c["residual"] != c["truth"] for c in called)
                self.assertAlmostEqual(float(row["error_given_classified"]), wrong / len(called))
            else:
                self.assertEqual(row["error_given_classified"], "")
        abstain = dict(next(iter(cases.values())), truth="age_locked", residual="ambiguous")
        rate = next(r for r in outcome_rows([abstain]) if r["method"] == "residual")
        self.assertEqual(rate["coverage"], 0)
        self.assertIsNone(rate["error_given_classified"])

    def test_saved_experiments_recompute(self):
        folder = HERE / "evidence/v1/experiment"
        by_case = {}
        with (folder / "raw.csv").open() as f:
            for row in csv.DictReader(f):
                case = by_case.setdefault(row["case"], {})
                table = case.setdefault(int(row["year"]), {})
                table[int(row["age"])] = int(row["observed_count"])
        self.assertEqual(len(by_case), 24)
        with (folder / "cases.csv").open() as f:
            for row in csv.DictReader(f):
                if row["method"] == "residual":
                    s = compare(by_case[row["case"]])[0]
                    self.assertEqual(s["diagnosis"], row["prediction"])
                    self.assertAlmostEqual(s["scores"]["age_distance"], float(row["age_distance"]))

if __name__ == "__main__":
    unittest.main()
