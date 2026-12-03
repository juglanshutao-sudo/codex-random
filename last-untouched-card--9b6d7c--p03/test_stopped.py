import csv
import io
import tempfile
import unittest
from collections import Counter
from contextlib import redirect_stdout
from fractions import Fraction
from itertools import product
from pathlib import Path

from shuffle import Shuffle
from stopped import analyze, first_hits, summarize


class StoppingTests(unittest.TestCase):
    def test_first_hit_joint_by_literal_draw_history(self):
        chain = Shuffle(('下', 'Q', '三', 'A'))
        for r in range(5):
            for stage in first_hits(chain, r, 6):
                literal = Counter()
                alive = 0
                for word in product(chain.deck, repeat=stage.step):
                    seen = set(word)
                    alive += len(seen) < r
                    hit_now = len(seen) == r and (not word or len(set(word[:-1])) < r)
                    if hit_now:
                        top = tuple(dict.fromkeys(reversed(word)))
                        bottom = tuple(card for card in chain.deck if card not in seen)
                        literal[top + bottom] += 1
                with self.subTest(target=r, step=stage.step):
                    self.assertEqual(stage.surviving, alive)
                    self.assertEqual(stage.counts, tuple(literal[order] for order in chain.orders))

    def test_first_hit_probability_sums_with_survival(self):
        chain = Shuffle(('B', 'A', 'C'))
        for r in range(4):
            cumulative = Fraction(0)
            for hit, fixed in zip(first_hits(chain, r, 8), chain.stages(8)):
                row = summarize(chain, r, hit, fixed)
                cumulative += row['hit_probability']
                self.assertEqual(cumulative + row['survival'], 1)
                if row['hit_words']:
                    target_tv = Fraction(1,2) if r == 1 else (Fraction(5,6) if r == 0 else 0)
                    self.assertEqual(row['conditional_tv'], target_tv)
                else:
                    self.assertIsNone(row['conditional_tv'])

    def test_invalid_target(self):
        for target in (-1, 4):
            with self.assertRaises(ValueError):
                list(first_hits(Shuffle('ABC'), target, 3))

    def test_export_has_true_joint_and_undefined_conditions(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            out = Path(tmp)
            analyze(['甲','乙','丙','丁'], 3, 3, out)
            with (out/'stopped-orders.csv').open(encoding='utf-8') as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 4 * 24)
            for row in rows:
                if row['step'] == '3':
                    self.assertEqual(Fraction(row['joint_probability']), Fraction(1, 64))
                    self.assertEqual(Fraction(row['conditional_probability']), Fraction(1, 24))
                else:
                    self.assertEqual(row['conditional_probability'], '')
                    self.assertEqual(Fraction(row['joint_probability']), 0)


if __name__ == '__main__':
    unittest.main()
