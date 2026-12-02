import csv
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from census import ENTRY, HEADER, Index, WIDTH, encode, intersection

ROOT = Path(__file__).resolve().parent


def built(ids, universe, layout="hybrid", threshold=4096):
    index = Index(encode(ids, universe, layout, threshold))
    index.validate()
    return index


class PostingTests(unittest.TestCase):
    def test_uint32_max_empty_keys_and_duplicates(self):
        top = 2**32 - 1
        a = built([top, 65535, 65535, 65536, 1], top+1)
        b = built([65536, top], top+1)
        self.assertEqual(intersection(a, b)[0], 2)
        for key, count in [(65535, 1), (1, 1), (0, 0), (2, 0)]:
            self.assertEqual(intersection(a, b, key)[0], count)

    def test_oracle_all_dispatch_and_skew(self):
        rng = random.Random(991)
        for layout in ("hybrid", "array", "bitset"):
            for n, m in [(0, 9), (35, 0), (112, 251), (4, 4000), (4000, 4), (1300, 1300)]:
                a = set(rng.sample(range(10001), n))
                b = set(rng.sample(range(10001), m))
                for t in (0, 100, 65536):
                    x, y = built(a, 10001, layout, t), built(b, 10001, layout, t)
                    self.assertEqual(intersection(x, y)[0], len(a & b))
                    self.assertEqual(intersection(y, x)[0], len(a & b))

    def test_exact_work(self):
        a = built([1, 3, 5, 8], WIDTH, threshold=3)
        b = built([3, 4], WIDTH, threshold=3)
        n, w = intersection(a, b)
        self.assertEqual((n, w.payload_bytes, w.array16_reads, w.probe_bytes), (1, 6, 2, 2))
        self.assertEqual(intersection(a, a)[1].scan_bytes, 16384)
        n, w = intersection(b, b)
        self.assertEqual((n, w.payload_bytes), (2, 8))

    def test_equal_size_boundary(self):
        for n in (4095, 4096, 4097, 65536):
            a = built(range(n), WIDTH)
            self.assertEqual(a.chunk(0)[0], n > 4096)
            self.assertEqual(len(a.chunk(0)[1]), min(2*n, 8192))
            self.assertEqual(intersection(a, a)[0], n)

    def test_empty_universe_and_incompatible_layouts(self):
        for layout in ("hybrid", "array", "bitset"):
            a = built([], 0, layout)
            self.assertEqual(intersection(a, a)[0], 0)
        with self.assertRaises(ValueError):
            intersection(built([], 10), built([], 11))
        with self.assertRaises(ValueError):
            intersection(built([], 10), built([], 10, "array"))
        for bad in (-1, 1, 2**32):
            with self.assertRaises(ValueError):
                encode([bad], 1)

    def test_equal_numeric_values_do_not_hide_invalid_types(self):
        for values in ([1, True], [True, 1], [1, 1.0], [1.0, 1]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                encode(iter(values), 2)

    def test_directory_corruption_and_content(self):
        valid = encode([2, 4], WIDTH)
        h = HEADER.size
        for raw in (b"", valid[:-1], valid+b"!", valid[:h]+ENTRY.pack(0, 0, 2, h)+valid[h+ENTRY.size:]):
            with self.assertRaises(ValueError):
                Index(raw)
        corrupt = bytearray(valid)
        corrupt[-2:] = corrupt[-4:-2]
        with self.assertRaises(ValueError):
            Index(corrupt).validate()
        bad_bits = bytearray(encode([1], 9, "hybrid", 0))
        bad_bits[-1] = 0x80
        with self.assertRaises(ValueError):
            Index(bad_bits).validate()
        padding = bytearray(encode([3], 9, "bitset"))
        padding[-1] = 128
        with self.assertRaises(ValueError):
            Index(padding).validate()

    def test_cli_from_fresh_directory(self):
        def cmd(*args):
            return subprocess.run([sys.executable, str(ROOT/"cli.py"), *args], cwd=tmp, capture_output=True, text=True)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path/"ids.txt").write_text("8\n3\n3\n65536\n")
            self.assertEqual(cmd("build", "ids.txt", "a.idx", "--universe", "65537").returncode, 0)
            self.assertIn('"cardinality": 3', cmd("query", "a.idx", "a.idx").stdout)
            self.assertIn('"cardinality": 1', cmd("query", "a.idx", "a.idx", "--chunk", "1").stdout)
            self.assertIn('"valid": true', cmd("check", "a.idx").stdout)
            (path/"bad").write_bytes(b"BC")
            result = cmd("query", "bad", "a.idx")
            self.assertEqual(result.returncode, 2)
            self.assertNotIn("Traceback", result.stderr)

    def test_saved_primary_recompute(self):
        with (ROOT/"evidence/primary.csv").open() as src:
            for r in csv.DictReader(src):
                reduction = 1 - int(r["work_1024"])/int(r["work_4096"])
                self.assertAlmostEqual(reduction, float(r["reduction"]), places=6)


if __name__ == "__main__":
    unittest.main(verbosity=2)
