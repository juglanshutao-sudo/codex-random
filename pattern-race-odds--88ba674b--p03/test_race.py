import csv
import gzip
import json
import subprocess
import sys
import unittest
from fractions import Fraction as F
from itertools import permutations, product
from pathlib import Path

from race import finite_horizon, analyze, chain, compare, conway, single, summarize, trials, validate
from v0 import enumerate_paths

HERE = Path(__file__).resolve().parent


class RaceTests(unittest.TestCase):
    def test_v0_finite_paths(self):
        self.assertEqual(enumerate_paths(4), {"THH": 4, "HHH": 2, "open": 10})

    def test_hand_derivation(self):
        for p in [F(1, 1000), F(1, 3), F(1, 2), F(2, 3), F(999, 1000)]:
            self.assertEqual(analyze("THH", "HHH", p)["win_A"], 1 - p**3)
        fair = analyze("THH", "HHH", F(1, 2))
        self.assertEqual((fair["wait_A_alone"], fair["wait_B_alone"], fair["mean_race_tosses"]), (8, 14, 7))

    def test_fair_lengths_two_to_five(self):
        for n in range(2, 6):
            for a, b in permutations(("".join(v) for v in product("HT", repeat=n)), 2):
                self.assertEqual(chain((a, b), F(1, 2))[""]["win_a"], conway(a, b))

    def test_biased_single_wait(self):
        # Each matching proper border plus the full pattern contributes inverse word probability.
        p = F(7, 13)
        for n in range(2, 6):
            for seq in product("HT", repeat=n):
                a = "".join(seq)
                expect = sum(1 / (p**a[:k].count("H") * (1-p)**a[:k].count("T"))
                             for k in range(1, n+1) if a.endswith(a[:k]))
                self.assertEqual(single(a, p), expect)

    def test_errors_and_censoring(self):
        for a, b, p in [("H", "T", F(1, 2)), ("HH", "HH", F(1, 3)), ("HH", "HX", F(1, 2)),
                        ("HHT", "HH", F(1, 2)), ("HH", "HT", F(1)), ("HH", "TT", F(-1))]:
            with self.assertRaises(ValueError):
                validate(a, b, p)
        outcomes = list(trials("HHHHH", "HHHHT", F(1, 10000), 50, 10, 3))
        s = summarize("HHHHH", "HHHHT", outcomes)
        self.assertEqual(s["open_fraction"], 1)
        self.assertEqual(s["empirical_win_bounds"], [0, 1])
        self.assertEqual(s["wilson95_envelope"], [0, 1])

    def test_exact_horizon_against_ordered_weighted_coin_paths(self):
        p = F(1, 3)
        a, b = "HTT", "THT"
        states = chain((a, b), p)
        for k in range(8):
            expect = {a: F(0), b: F(0), "open": F(0)}
            mean = F(0)
            for flips in product("HT", repeat=k):
                word = "".join(flips)
                mass = p**word.count("H") * (1-p)**word.count("T")
                hits = [(word.index(t)+len(t), t) for t in (a, b) if t in word]
                steps, outcome = min(hits) if hits else (k, "open")
                expect[outcome] += mass
                mean += mass * steps
            got = finite_horizon(a, b, p, states, k)
            self.assertEqual((got["A_by_limit"], got["B_by_limit"], got["still_open"],
                              got["mean_capped_tosses"]), (expect[a], expect[b], expect["open"], mean))

    def test_cli_and_classes(self):
        out = subprocess.check_output([sys.executable, str(HERE/"race.py"), "THT", "HTT",
                                       "--heads", "1/3", "--trace", "TTHHHTTT"], text=True)
        obs = json.loads(out)
        self.assertEqual((obs["baseline"], obs["trace"]["outcome"], len(obs["trace"]["steps"])),
                         ("reversed", "HTT", 7))
        self.assertEqual(compare(8, 8, F(2, 3)), "waiting_tied")
        self.assertEqual(compare(8, 14, F(1, 2)), "race_tied")
        self.assertEqual(compare(8, 8, F(1, 2)), "both_tied")
        bad = subprocess.run([sys.executable, str(HERE/"race.py"), "HHT", "THH", "--heads", "1/0"],
                             capture_output=True, text=True)
        self.assertEqual(bad.returncode, 2)
        self.assertNotIn("Traceback", bad.stderr)

    def test_raw_data(self):
        summary = json.loads((HERE/"data/summary.json").read_text())
        for p, data in summary.items():
            with gzip.open(HERE / ("data/trials-" + p.replace("/", "-") + ".csv.gz"), "rt") as f:
                outcomes = [(r["winner_or_open"], int(r["tosses"])) for r in csv.DictReader(f)]
            self.assertEqual(len(outcomes), 20000)
            stats = summarize(*data["pair"], outcomes)
            for k, v in stats.items():
                self.assertEqual(data[k], v)


if __name__ == "__main__":
    unittest.main()
