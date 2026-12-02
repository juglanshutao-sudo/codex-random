import csv
import itertools
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from reservoir import Config, Day, replay, summarize, read_cases

ROOT = Path(__file__).resolve().parents[1]


def brute(days, cfg):
    best = -float("inf")
    for moves in itertools.product(range(cfg.turbine + 1), repeat=len(days)):
        s = cfg.initial
        score = 0
        for day, move in zip(days, moves):
            water = s + day.inflow - day.demand
            if move > max(water, 0):
                break
            surplus = max(0, water) - move
            lost = max(0, surplus - cfg.capacity)
            s = surplus - lost
            score += 0.694875 * move - 3 * max(0, -water) - 0.25 * lost
        else:
            best = max(best, score - 0.5 * max(0, cfg.target - s))
    return best


class Physics(unittest.TestCase):
    def test_short_horizons_agree_with_independent_enumeration(self):
        rng = random.Random(20261201)
        for trial in range(80):
            c = rng.randrange(4)
            cfg = Config(c, rng.randint(0, c), rng.randint(0, 2), rng.randint(0, c))
            days = [Day(rng.randrange(6), rng.randrange(4), 1) for _ in range(rng.randint(1, 4))]
            with self.subTest(trial=trial):
                rows = replay(days, cfg, "oracle")
                self.assertAlmostEqual(summarize(rows, cfg)["score_mwh_eq"], brute(days, cfg))

    def test_fork_and_nonanticipation(self):
        cfg = Config(3, 3, 2, 1)
        dry = [Day(0, 1, 0), Day(0, 2, 3)]
        wet = [Day(0, 1, 0), Day(6, 2, 3)]
        for strategy, pair in (("oracle", [0, 2]), ("reserve", [0, 0])):
            self.assertEqual([replay(ds, cfg, strategy, reserve=2)[0]["turbine_units"]
                              for ds in (dry, wet)], pair)
        self.assertEqual(replay(dry, cfg, "rolling")[0], replay(wet, cfg, "rolling")[0])

    def test_each_row_balances_and_converts_to_mwh(self):
        cfg = Config(3, 1, 2, 1)
        for strategy in ("oracle", "rolling", "reserve"):
            rows = replay([Day(9, 2, 1), Day(0, 4, 2), Day(0, 2, 2)], cfg, strategy, reserve=1)
            for row in rows:
                self.assertEqual(row["start_units"] + row["inflow_units"], sum(
                    row[k] for k in ("end_units", "supplied_units", "spill_units", "turbine_units")))
                self.assertAlmostEqual(row["energy_mwh"], row["turbine_units"] * 0.694875)
                self.assertEqual(row["supplied_units"] + row["shortage_units"], row["demand_units"])
        stats = summarize(replay([Day(9, 2, 1)], Config(0, 0, 0, 0), "oracle"), Config(0, 0, 0, 0))
        self.assertEqual((stats["spill_m3"], stats["energy_mwh"]), (70_000, 0))

    def test_limits_and_terminal(self):
        cfg = Config(3, 0, 0, 3)
        stats = summarize(replay([Day(0, 1, 2)], cfg, "oracle"), cfg)
        self.assertEqual(stats["score_mwh_eq"], -4.5)
        with self.assertRaises(ValueError):
            Config(1, 2, 1, 1)


class Interface(unittest.TestCase):
    def test_reject_gap_and_negative(self):
        for badrow in ("a,2,1,0,0", "a,1,-1,0,0", "a,1,0,0,1.2"):
            with tempfile.TemporaryDirectory() as tmp:
                fp = Path(tmp) / "bad.csv"
                fp.write_text("scenario,day,inflow_units,demand_units,prior_units\n" + badrow + "\n")
                with self.assertRaises(ValueError):
                    read_cases(fp)

    def test_cli_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            subprocess.run([sys.executable, str(ROOT / "study.py"), "--input", str(ROOT / "data/fork.csv"),
                            "--capacity", "3", "--initial", "3", "--target", "1", "--turbine", "2",
                            "--reserve", "2", "--output", str(out)], check=True, capture_output=True)
            with (out / "summary.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 6)
            with (out / "ledger.csv").open() as f:
                self.assertEqual(len(list(csv.DictReader(f))), 12)

    def test_new_run_preserves_existing_results(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)
            old = dest/"summary.csv"
            old.write_text("old-run")
            run = subprocess.run([sys.executable, str(ROOT/"study.py"), "--input", str(ROOT/"data/fork.csv"),
                                  "--output", str(dest)], capture_output=True)
            self.assertNotEqual(run.returncode, 0)
            self.assertEqual(old.read_text(), "old-run")
            self.assertFalse((dest/"ledger.csv").exists())
