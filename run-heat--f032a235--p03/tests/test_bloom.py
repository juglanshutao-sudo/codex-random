import unittest

from bloom import Bloom
from engine import Store
from replay import generate, replay


class FilterTests(unittest.TestCase):
    def test_no_member_rejected_in_partially_full_files(self):
        for size in (1, 7, 63, 64):
            keys = [2**32 - 1 - 31 * i for i in range(size)]
            for budget in (1, 4, 10, 32):
                bitmap = Bloom(keys, budget)
                self.assertEqual(len(bitmap.bitmap), (size * budget + 7) // 8)
                self.assertTrue(all(bitmap.maybe_contains(k) for k in keys))

    def test_tombstone_is_present_and_every_get_matches_unfiltered(self):
        plain, filtered = Store(rows=2), Store(rows=2, bloom_bits=4)
        for db in (plain, filtered):
            for i, (key, val) in enumerate([(0, 5), (100, 6), (0, None), (99, 1)], 1):
                db.write(key, i, val)
            db.merge(0, db.levels[0][1], "manual")
            db.merge(1, db.levels[1][0], "manual")
        self.assertEqual(filtered.lookup(0)[0], (3, None))
        for key in range(101):
            baseline, count = plain.lookup(key)
            actual, probes = filtered.lookup(key)
            self.assertEqual(actual, baseline)
            self.assertLessEqual(probes, count)
        self.assertGreater(filtered.stats["bloom_false_positives"], 0)
        self.assertGreater(filtered.stats["bloom_negatives"], 0)

    def test_replay_output_and_accounting(self):
        trace = list(generate("drift", 114, 2000))
        plain = replay(trace, "heat", rows=8)
        self.assertEqual(plain, replay(trace, "heat", rows=8, bloom_bits=0))
        data = replay(trace, "heat", rows=8, bloom_bits=10)
        for key in ("hits", "misses", "wa", "final_sha256"):
            self.assertEqual(plain[key], data[key])
        self.assertEqual(data["bloom_checks"], sum(data[k] for k in
                         ("bloom_false_positives", "bloom_true_positives", "bloom_negatives")))
        self.assertGreater(data["bloom_bytes_built"], 0)
        for invalid in (-1, 33):
            with self.assertRaises(ValueError):
                Store(bloom_bits=invalid)
