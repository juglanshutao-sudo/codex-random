import itertools
import json
import random
import tempfile
import unittest
from pathlib import Path

import side_index as si
from test_side_index import ROOT, cli


def feasible(sides, cards):
    for path in itertools.combinations_with_replacement(range(len(sides)), len(cards)):
        if all(c.local < sides[s].duration and c.anchor in ("", sides[s].id)
               and (i == 0 or path[i - 1] < s or cards[i - 1].local <= c.local)
               for i, (c, s) in enumerate(zip(cards, path))):
            return True
    return False


class IntervalTests(unittest.TestCase):
    def test_every_shortest_window_against_exhaustive_oracle(self):
        for seed in (92, 1007, 4602):
            rng = random.Random(seed)
            for _ in range(200):
                k, n = rng.randrange(1, 4), rng.randrange(1, 7)
                sides = [si.Side(str(s), rng.randrange(2, 7), 0, "log") for s in range(k)]
                cards = [si.Entry(str(i), rng.randrange(6), rng.choice(["", "", *[s.id for s in sides]]),
                                  "t", "", "card") for i in range(n)]
                raw = [(a, b) for b in range(n) for a in range(b + 1) if not feasible(sides, cards[a:b + 1])]
                result = si.conflict_intervals(sides, cards)
                if not raw:
                    self.assertIsNone(result)
                    continue
                first_end = raw[0][1]
                first_start = max(a for a, b in raw if b == first_end)
                first = result["first_prefix_core"]
                self.assertEqual((int(first["from_id"]), int(first["to_id"])), (first_start, first_end))
                width = min(b - a + 1 for a, b in raw)
                expected = [(a, b) for a, b in raw if b - a + 1 == width]
                actual = [(int(w["from_id"]), int(w["to_id"])) for w in result["shortest_windows"]]
                self.assertEqual((result["minimum_card_count"], actual), (width, expected))

    def test_published_lengths_with_synthetic_cards(self):
        manifest = ROOT / "examples/loc-ryj4339.json"
        index = ROOT / "examples/loc-synthetic-cards.csv"
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "review"
            res = cli("check", manifest, index, "--out", out)
            self.assertEqual(res.returncode, 1)
            data = json.loads((out / "review.json").read_text())
            findings = data["conflict"]["intervals"]
            self.assertEqual(findings["first_prefix_core"]["from_id"], "C09")
            self.assertEqual(findings["first_prefix_core"]["to_id"], "C11")
            self.assertEqual(findings["first_failed_prefix_count"], 11)
            self.assertEqual([w["from_id"] for w in findings["shortest_windows"]], ["C13", "C15"])
            self.assertIn("C09", res.stdout)
            self.assertIn("C15", res.stdout)
