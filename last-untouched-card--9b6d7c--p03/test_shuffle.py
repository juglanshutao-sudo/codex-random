import csv
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from fractions import Fraction
from pathlib import Path

from checks.v0_words import enumerate_words
from experiment import partitions_of_word, required_prefix
from shuffle import Shuffle, analyze, read_request


class ShuffleTests(unittest.TestCase):
    def test_all_draw_words(self):
        for n in range(1, 5):
            deck = ('Z', '三', 'Y', 'Q')[:n]
            chain = Shuffle(deck)
            for stage in chain.stages(5):
                orders, touches = enumerate_words(deck, stage.step)
                with self.subTest(n=n, step=stage.step):
                    self.assertEqual([orders[p] for p in chain.orders], list(stage.order_counts))
                    self.assertEqual([touches[k] for k in range(n + 1)], list(stage.touch_counts))

    def test_direction_and_no_op(self):
        chain = Shuffle(('Z', 'Y', 'X'))
        stage = list(chain.stages(1))[1]
        self.assertEqual({p for p, count in zip(chain.orders, stage.order_counts) if count},
                         {('Z','Y','X'), ('Y','Z','X'), ('X','Z','Y')})

    def test_minimum_and_oracle_under_relabeling(self):
        chain = Shuffle(('四', '2', '3', '甲'))
        rank = {name: k for k, name in enumerate(chain.deck)}
        for stage in chain.stages(7):
            parts = [partitions_of_word(stage.step, k) for k in range(chain.n + 1)]
            for order, count in zip(chain.orders, stage.order_counts):
                self.assertEqual(count, sum(parts[required_prefix(order, rank):]))
            self.assertEqual(min(stage.order_counts), stage.order_counts[chain.reverse_index])

    def test_uniform_stationarity(self):
        for n in range(1, 8):
            chain = Shuffle(tuple(range(n)))
            self.assertEqual(chain.advance_orders([1] * len(chain.orders)), [n] * len(chain.orders))

    def test_single_card_and_three_card_counterexample(self):
        one = Shuffle(('A',))
        rows = [one.metrics(s) for s in one.stages(1)]
        self.assertEqual([(r['tv'], r['separation'], r['tail_n_minus_1'], r['tail_n']) for r in rows],
                         [(0, 0, 0, 1), (0, 0, 0, 0)])
        three = Shuffle(('A','B','C'))
        row = three.metrics(list(three.stages(2))[2])
        self.assertEqual((row['tv'], row['separation'], row['tail_n_minus_1'], row['tail_n']),
                         (Fraction(1,6), Fraction(1,3), Fraction(1,3), 1))

    def test_reopen_csv(self):
        deck = ['甲,一', '"B"', 'C']
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            out = Path(tmp)
            analyze(deck, 3, out)
            with (out/'final-orders.csv').open(encoding='utf-8') as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 6)
            self.assertTrue(all(set(json.loads(row['order'])) == set(deck) for row in rows))
            self.assertEqual(sum(Fraction(row['probability']) for row in rows), 1)

    def test_bad_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'cards.json'
            for deck, steps in [([], 0), (['A','A'], 2), ([' '], 1), (['A'], True),
                                (['A'], -1), (['A'], 101), (list('ABCDEFGH'), 2)]:
                path.write_text(json.dumps(dict(deck=deck, steps=steps)))
                with self.subTest(deck=deck, steps=steps), self.assertRaises(ValueError):
                    read_request(path)


if __name__ == '__main__':
    unittest.main()
