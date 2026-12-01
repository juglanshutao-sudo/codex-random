"""V3 serialization, sparse ranks and independent answer oracles."""
from hashlib import sha256
import json
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
import struct
import unittest

from weft import Matrix


class TestAdaptiveStorage(unittest.TestCase):
    def test_storage_comparison(self):
        rng = random.Random(751)
        for n, dominant, cardinality in [(255, -7, 2), (257, 9, 2), (65537, 0, 16),
                                         (4097, -1, 128), (4097, 999, 128)]:
            seq = [dominant] * n
            for i in range(0, n, 83):
                seq[i] = rng.randrange(cardinality)
            packed = Matrix.build(seq, storage="packed").encode()
            adaptive = Matrix.build(seq).encode()
            self.assertEqual(packed[:4], b"QWF1")
            self.assertEqual(adaptive[:4], b"QWF2")
            self.assertLess(len(adaptive), len(packed))
            for blob in (packed, adaptive):
                idx = Matrix.decode(blob)
                self.assertEqual(idx.encode(), blob)
                for r in [0, 1, min(n, 255), n - 1, n]:
                    self.assertEqual(idx.rank(r, dominant), seq[:r].count(dominant))
                for _ in range(25):
                    left = rng.randrange(n)
                    right = rng.randint(left + 1, n)
                    k = rng.randrange(right - left)
                    sl = seq[left:right]
                    self.assertEqual(idx.kth(left, right, k), sorted(sl)[k])
                    self.assertEqual(idx.count(left, right, -3, 14), sum(-3 <= x < 14 for x in sl))
                    self.assertEqual(idx.lt(left, right, 0), sum(x < 0 for x in sl))

    def test_legacy_and_adaptive_cli(self):
        here = Path(__file__).resolve().parent
        queries = (here / "sample-skew.queries").read_text()
        def run(*args, stdin=None):
            return subprocess.check_output([sys.executable, "-B", str(here / "weft.py"), *args],
                                           input=stdin, text=True)
        with TemporaryDirectory() as temp:
            for mode in ("packed", "auto"):
                path = Path(temp) / mode
                report = json.loads(run("build", str(here / "sample-skew.txt"), path,
                                        "--storage", mode))
                self.assertEqual(report, json.loads(run("info", path)))
                trace = run("batch", path, "--explain", stdin=queries)
                self.assertEqual(trace, (here / "evidence/skew.jsonl").read_text())
                self.assertEqual([json.loads(line)["answer"] for line in trace.splitlines()],
                                 [-9, 511, 2, 3])
                if mode == "auto":
                    self.assertEqual(path.read_bytes(), (here / "evidence/skew.qwf").read_bytes())
        self.assertEqual(json.loads(run("kth", str(here / "evidence/sample.qwf"), "1", "9", "3"))
                         ["answer"], 7)

    def test_mixed_dense_sparse(self):
        seq = [i % 2 for i in range(4096)]
        seq[2000] = 2
        dense = Matrix.build(seq, storage="packed")
        auto = Matrix.decode(Matrix.build(seq).encode())
        self.assertEqual(auto.stats()["sparse_levels"], 1)
        for r in range(4097):
            for a, b in zip(auto.planes, dense.planes):
                self.assertEqual(a.rank1(r), b.rank1(r))
        for value in (0, 1, 2):
            self.assertEqual(auto.rank(len(seq), value), seq.count(value))

    def test_tampered_sparse_directory(self):
        seq = [0] * 129
        seq[5] = seq[128] = 1
        data = Matrix.build(seq).encode()
        self.assertEqual(data[:4], b"QWF2")
        pos = struct.calcsize('<4sQQ') + 2 * 8
        for offset, value, expected in [(pos, 3, 'tag'), (pos + 1, 250, 'length'),
                                        (pos + 10, 5, 'increasing'), (pos + 10, 129, 'range')]:
            body = bytearray(data[:-32])
            body[offset] = value
            with self.assertRaisesRegex(ValueError, expected):
                Matrix.decode(body + sha256(body).digest())
        for body in (data[:-33], data[:-32] + b'\0'):
            with self.assertRaises(ValueError):
                Matrix.decode(body + sha256(body).digest())
