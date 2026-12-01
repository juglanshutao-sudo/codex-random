import unittest
from pathlib import Path
from statistics import mean

from reservoir import Config, Day, read_cases, replay, summarize
from research import signal_days, v2_experiments


class Controls(unittest.TestCase):
    def test_signal_change_keeps_actuals_contracts_and_phase_distribution(self):
        days = [Day(t, 4-t, t % 3) for t in range(5)]
        for kind in ("published", "constant1", "phase-late3"):
            changed = signal_days(days, kind)
            self.assertEqual([(d.inflow, d.demand) for d in changed], [(d.inflow, d.demand) for d in days])
            if kind == "phase-late3":
                self.assertEqual([d.prior for d in changed], [2, 0, 1, 0, 1])
                self.assertEqual(sorted(d.prior for d in days), sorted(d.prior for d in changed))

    def test_review_horizon_reversal(self):
        cfg = Config(3, 2, 2, 2)
        days = [Day(2, 1, 0), Day(2, 2, 0)]
        for h, moves, expected in [(1, [2, 1], 1.084625), (2, [0, 2], .889750)]:
            rows = replay(days, cfg, "rolling", horizon=h)
            self.assertEqual([r["turbine_units"] for r in rows], moves)
            self.assertEqual(summarize(rows, cfg)["score_mwh_eq"], expected)

    def test_all_reserve_levels_and_pairing(self):
        cases = read_cases(Path(__file__).resolve().parents[1]/"data/seasons.csv")
        out = v2_experiments(cases)
        self.assertEqual(len(out["signals.csv"]), 72)
        self.assertEqual(len(out["reserves.csv"]), 216)
        late = [r for r in out["reserves.csv"] if r["scenario"].startswith("late-pulse/")]
        scores = {v: mean(r["score_mwh_eq"] for r in late if r["reserve_units"] == v) for v in range(9)}
        self.assertEqual(max(scores, key=scores.get), 6)
        for scenario in cases:
            rows = [r for r in out["signals.csv"] if r["scenario"] == scenario]
            published = rows[0]["score_mwh_eq"]
            for r in rows:
                self.assertAlmostEqual(r["delta_score_vs_published"], r["score_mwh_eq"]-published)


class Generalization(unittest.TestCase):
    def test_window_cost_only_changes_truncated_planning(self):
        cfg = Config(3, 2, 2, 2)
        days = [Day(2, 1, 0), Day(2, 2, 0)]
        for window_cost in (0, 500_000, 1_000_000):
            rows = replay(days, cfg, "rolling", horizon=4, window_cost=window_cost)
            self.assertEqual(summarize(rows, cfg)["score_mwh_eq"], .889750)
        with self.assertRaises(ValueError):
            replay(days, cfg, "rolling", window_cost=-1)

    def test_blind_holdout_by_family_and_noise_seed(self):
        from research import split_fold, select_setting
        train = {f"{regime}/{seed}": [] for regime in ("announced", "false-alarm", "late-pulse")
                 for seed in range(8)}
        new = {f"{regime}/{seed}": [] for regime in ("announced", "false-alarm", "late-pulse")
               for seed in range(8, 16)}
        for held in ("announced", "false-alarm", "late-pulse"):
            learn, evaluate = split_fold(train, new, held)
            self.assertEqual((len(learn), len(evaluate)), (16, 8))
            self.assertTrue(all(n.split("/")[0] != held for n in learn))
            self.assertTrue(all(n.split("/")[0] == held for n in evaluate))
            self.assertFalse({n.split("/")[1] for n in learn} & {n.split("/")[1] for n in evaluate})
        self.assertEqual(select_setting({3: [1.0, 2.0], 4: [1.5, 1.5], 2: [0.1, 0.0]}), 3)
