import csv
import random
import tempfile
import unittest
from pathlib import Path

from desk import load_series
from forecast import daily_rates, score


class Checks(unittest.TestCase):
    def test_prefix_refit(self):
        rng = random.Random(82)
        series = [rng.choice([0, 0, 0, 0, 1, 5]) for _ in range(90)]
        for t, online in enumerate(daily_rates(series)):
            prefix = series[:t]
            events = [(day, count) for day, count in enumerate(prefix, 1) if count]
            if events:
                previous, quantity = events[0]
                gap = previous
                for day, count in events[1:]:
                    gap = .8 * gap + .2 * (day - previous)
                    quantity = .8 * quantity + .2 * count
                    previous = day
                ratio = quantity / gap
            else:
                ratio = 0.
            expected = (ratio, .9 * ratio, sum(prefix) / t if t else 0., 0.)
            for result, wanted in zip(online, expected):
                self.assertAlmostEqual(result, wanted)

    def test_csv_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / 'series.csv'
            for invalid in ['demand\n\n', 'demand\n-2\n', 'demand\n1.5\n',
                            'demand\nNA\n', 'demand,x\n1,0\n', 'demand\n1,2\n']:
                file.write_text(invalid)
                with self.subTest(invalid=invalid), self.assertRaises((ValueError, csv.Error)):
                    load_series(file)
            file.write_text('demand\n0\n1\n10\n', encoding='utf-8-sig')
            self.assertEqual(load_series(file), [0, 1, 10])

    def test_small_windows(self):
        for data, warmup in [([0] * 6, 0), ([0] * 7, -1), ([1] * 8, 2), ([1.5] * 9, 0)]:
            with self.subTest(data=data, warmup=warmup), self.assertRaises(ValueError):
                score(data, warmup)
