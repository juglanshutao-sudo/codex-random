import itertools
import math
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

from reed import Decoder, train
from review import review_queue

ROOT = Path(__file__).resolve().parents[1]


class BoundaryReviewTests(unittest.TestCase):
    def test_all_marginals_match_independent_rational_sum(self):
        model = train(ROOT / "data/workshop.txt")
        decoder = Decoder(model)
        text = "sealamp"
        counts = {"sea":3, "lamp":2, "seal":2, "amp":4, "spare":1, "tube":1, "shanty":1}
        visited = [Fraction(0) for _ in text]
        total = Fraction(0)
        for bits in itertools.product((0, 1), repeat=len(text)-1):
            cuts = [0, *[i for i, bit in enumerate(bits, 1) if bit], len(text)]
            path = [text[a:b] for a, b in zip(cuts, cuts[1:])]
            if any(w not in counts and len(w)>1 for w in path):
                continue
            weight = math.prod(Fraction(counts.get(w, 1), 15) for w in path)
            total += weight
            for cut in cuts[1:-1]:
                visited[cut] += weight
        for k in (1, 3, 100):
            report = decoder.inspect(text, k, include_boundaries=True)
            self.assertEqual([c["offset"] for c in report["boundaries"]], list(range(1, len(text))))
            for cut in report["boundaries"]:
                self.assertAlmostEqual(cut["cut_share"], float(visited[cut["offset"]]/total))
                self.assertTrue(0. <= cut["entropy_bits"] <= 1.)
        self.assertEqual(decoder.inspect("🍋", 1, include_boundaries=True)["boundaries"], [])
        self.assertAlmostEqual(decoder.inspect("🍋🫐", 1, include_boundaries=True)["boundaries"][0]["cut_share"], 1)

    def test_queue_priority_and_empty(self):
        d = Decoder(train(ROOT / "data/workshop.txt"))
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp)/"list"
            p.write_text("🍋\n\nsealamp\nx\nsealamp\n")
            data = review_queue(d, p, 3)
            self.assertEqual(data["lines_scored"], 4)
            self.assertEqual([r["line"] for r in data["queue"]], [3,5,1])
            self.assertGreater(data["queue"][0]["focus"]["entropy_bits"], 0.95)
            self.assertEqual(data["queue"][2]["unknown_chars"], 1)
            self.assertIsNone(data["queue"][2]["focus"])
            p.write_text("lamp\nsea lamp\n")
            with self.assertRaisesRegex(ValueError, "line 2"):
                review_queue(d, p, 3)
            p.write_text("")
            with self.assertRaises(ValueError):
                review_queue(d, p, 3)
            with self.assertRaises(ValueError):
                review_queue(d, p, 0)
