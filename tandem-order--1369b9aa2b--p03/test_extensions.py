import csv
import gzip
import json
import math
import unittest
from pathlib import Path
from unittest.mock import patch

from construction import compare_three, construct, finish
from experiment import instance
from sensitivity import endpoint
from tandem import Shop, improve, starts


ROOT = Path(__file__).parent


class Extensions(unittest.TestCase):
    def test_primary_bytes_and_move_seed_agree(self):
        with (ROOT / "evidence/v1/paired.csv").open() as f:
            frozen = {(r["shop_seed"], r["scale"]): r for r in csv.DictReader(f)}
        with gzip.open(ROOT / "evidence/v2/raw.csv.gz", "rt") as f:
            rows = [r for r in csv.DictReader(f) if r["move_seed"] == "47" and r["calls_per_arm"] == "24"]
        self.assertEqual(len(rows), 80)
        for r in rows:
            primary = frozen[r["shop_seed"], r["scale"]]
            for a, arm in [("j", "johnson"), ("f", "family")]:
                for stage in ["start", "end"]:
                    self.assertEqual(r[a + "_" + stage], primary[f"{arm}_{stage}_makespan"])
        summary = json.loads((ROOT / "evidence/v1/summary.json").read_text())
        self.assertFalse(summary["weak_prediction_supported"])
        self.assertFalse(summary["strong_prediction_supported"])

    def test_budget_prefix_is_standalone_search(self):
        shop = Shop(instance(3102), 8)
        for seed in (0, 47, 82, 95):
            for seq in starts(shop).values():
                run = improve(shop, seq, 72, seed)
                for budget in (8, 24, 72):
                    self.assertEqual(endpoint(run, budget),
                                     improve(shop, seq, budget, seed)["end_makespan"])

    def test_paired_enumeration_and_decomposition(self):
        with gzip.open(ROOT / "evidence/v2/raw.csv.gz", "rt") as f:
            rows = list(csv.DictReader(f))
        keys = {(r["shop_seed"], r["scale"], r["move_seed"], r["calls_per_arm"]) for r in rows}
        self.assertEqual(len(rows), 23040)
        self.assertEqual(len(keys), 23040)
        summaries = json.loads((ROOT / "evidence/v2/summary.json").read_text())
        for r in summaries:
            self.assertTrue(math.isclose(r["delta_start_pp"] - r["delta_gain_pp"], r["delta_end_pp"],
                                         rel_tol=1e-10, abs_tol=1e-10))
            self.assertEqual(sum(r["shop_wins_after_averaging_streams"].values()), 16)
            self.assertEqual(sum(r["stream_wins_after_averaging_shops"].values()), 96)

    def test_construct_charged_against_observed_lengths(self):
        shop = Shop(instance(3106), 4)
        with patch.object(shop, "evaluate", wraps=shop.evaluate) as evaluate:
            built = construct(shop)
            result = finish(shop, built, 24, 47)
        observed = [len(call.args[0]) for call in evaluate.call_args_list]
        self.assertEqual(observed, [k for k in range(1, 7) for _ in range(k)] + [6, 6, 6])
        self.assertEqual((len(observed), sum(observed), observed.count(6)),
                         (result["calls"], result["job_visits"], result["full_length_calls"]))
        self.assertEqual(shop.evaluate(result["end"]), result["end_makespan"])
        with self.assertRaises(ValueError):
            finish(shop, built, 20, 47)
        self.assertEqual(finish(shop, built, 21, 47)["end"], built["order"])

    def test_insertion_candidates_and_tie_choice(self):
        shop = Shop(instance(3100), 2)
        built = construct(shop)
        prefix = []
        for step in built["steps"]:
            self.assertEqual(step["objective_calls"], len(prefix) + 1)
            choices = []
            for i in range(len(prefix) + 1):
                candidate = prefix[:i] + [step["inserted"]] + prefix[i:]
                choices.append((shop.evaluate(candidate), candidate))
            self.assertEqual((step["makespan"], step["order"]), min(choices))
            prefix = step["order"]
        for result in compare_three(shop, built, 72, 17).values():
            self.assertEqual(result["calls"], 72)
            self.assertEqual(result["end_makespan"], shop.evaluate(result["end"]))


if __name__ == "__main__":
    unittest.main()
