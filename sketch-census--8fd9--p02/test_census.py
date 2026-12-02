import csv
import gzip
import io
import math
from pathlib import Path
import tempfile
import unittest

from census import read_keys, replay, run_study, summarize, trial_rows
from sketch import Sketch, digest_word


class ExperimentChecks(unittest.TestCase):
    def test_independent_register_bits(self):
        for width in (7, 10, 64):
            values = [f"{digest_word(14, key):064b}"[:width] for key in range(1000)]
            expected = [0] * 64
            for word in values:
                index = int(word[:6], 2)
                tail = word[6:]
                rank = len(tail) - len(tail.lstrip("0")) + 1
                expected[index] = max(expected[index], rank)
            row = next(trial_rows(14, (width,), (1000,)))
            self.assertEqual(list(bytes.fromhex(row["register_hex"])), expected)
            self.assertEqual(row["occupied_words"], len(set(values)))

    def test_replay_and_corruption(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)/"out"
            self.assertEqual(run_study(folder, 1)["rows"], 72)
            original = folder/"trials.csv.gz"
            self.assertTrue(replay(original, 0, 10, 16)["verified"])
            with self.assertRaisesRegex(ValueError, "found 0"):
                replay(original, 1, 10, 16)
            with gzip.open(original, "rt") as stream:
                rows = list(csv.DictReader(stream))
            rows[0]["occupied_words"] = "999"
            altered = Path(temp)/"broken.gz"
            with gzip.open(altered, "wt") as stream:
                writer = csv.DictWriter(stream, fieldnames=rows[0])
                writer.writeheader()
                writer.writerows(rows)
            with self.assertRaisesRegex(ValueError, "occupied_words"):
                replay(altered, 0, 10, 0)
            with self.assertRaisesRegex(ValueError, "exists"):
                run_study(folder, 1)

    def test_empty_stream_and_dominant_key(self):
        self.assertEqual(read_keys(io.StringIO(""), 10, 0)["small"], 0)
        many = read_keys(io.StringIO("9\n"*3000), 10, 0)
        once = read_keys(io.StringIO("9\n"), 10, 0)
        self.assertEqual(many["records"], 3000)
        self.assertEqual(many["register_hex"], once["register_hex"])
        for tokens in ("7\n-1\n", "7\n18446744073709551616\n", "7\n\n"):
            with self.assertRaisesRegex(ValueError, "line 2"):
                read_keys(io.StringIO(tokens), 10, 0)

    def test_decimal_leading_zeros_do_not_change_uint64(self):
        normal = read_keys(io.StringIO("0\n1\n"), 10, 0)
        padded = read_keys(io.StringIO("0" * 500 + "\n" + "0" * 22 + "1\n"), 10, 0)
        self.assertEqual(padded, normal)

    def test_projection_collision_for_distinct_inputs(self):
        seen = {}
        for key in range(1025):
            truncated = digest_word(0, key) >> 54
            if truncated in seen:
                break
            seen[truncated] = key
        a, b = Sketch(10), Sketch(10)
        a.add(seen[truncated])
        b.add(seen[truncated])
        b.add(key)
        self.assertNotEqual(key, seen[truncated])
        self.assertEqual(a.registers, b.registers)

    def test_summary_empty_and_numerical_definitions(self):
        rows = list(trial_rows(0, (10,), (0, 16))) + list(trial_rows(1, (10,), (0, 16)))
        empty, sixteen = summarize(rows)
        self.assertEqual(empty["raw_rrmse"], "")
        left, right = rows[1]["small"]/16-1, rows[3]["small"]/16-1
        self.assertAlmostEqual(sixteen["small_bias"], (left+right)/2)
        self.assertAlmostEqual(sixteen["small_rrmse"], math.hypot(left, right)/2**.5)
