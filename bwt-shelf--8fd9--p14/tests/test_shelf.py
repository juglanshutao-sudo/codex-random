import hashlib
import json
from pathlib import Path
import random
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import zlib

from fmindex import FMIndex, HEADER, InvalidIndex, suffix_array


ROOT = Path(__file__).resolve().parents[1]


def naive(data, pattern):
    return [i for i in range(len(data) + 1) if data.startswith(pattern, i)]


class IndexTests(unittest.TestCase):
    def test_banana_oracle(self):
        index = FMIndex.build(b"banana", 3, 2)
        self.assertEqual([6, 5, 3, 1, 0, 4, 2], suffix_array(b"banana"))
        self.assertEqual(b"annb\x00aa", index.last)
        self.assertEqual([4, 6, 5, 0], list(index.sample_rows))
        self.assertEqual([1, 3], index.locate(b"ana"))
        self.assertEqual([3, 2], [index.lf(6), index.lf(5)])

    def test_reference_edge_inputs(self):
        texts = [b"", b"\0", b"aaaaa", b"aaaa\n\n\na", bytes(range(256)) * 2,
                 b"\0\0\xff\x00", "书架📚书架\ne\u0301é\n".encode()]
        for data in texts:
            for k, s in ((1, 1), (2, 3), (7, 511)):
                with self.subTest(data=data[:12], k=k, s=s):
                    index = FMIndex.build(data, k, s)
                    index.validate()
                    for pattern in [b"", b"aa", b"\n\n", b"\0", b"\xff\0", data,
                                    data + b"x", "架".encode(), "é".encode(), "📚".encode()]:
                        expected = naive(data, pattern)
                        self.assertEqual(expected, index.locate(pattern))
                        self.assertEqual(len(expected), index.count(pattern))

    def test_all_rows_rank_and_lf_bound(self):
        rng = random.Random(8173)
        for length in (0, 1, 5, 41, 200):
            data = bytes(rng.randrange(6) for _ in range(length))
            index = FMIndex.build(data, 4, 7)
            expected_sa = sorted(range(length + 1), key=lambda i: data[i:])
            self.assertEqual(expected_sa, [index.offset(row) for row in range(length + 1)])
            for row in range(length + 1):
                for symbol in range(7):
                    prefix = index.last[:row]
                    expected = prefix.count(symbol) - (symbol == 0 and index.primary < row)
                    self.assertEqual(expected, index.rank(symbol, row))
                cursor, steps = row, 0
                while cursor not in index.samples:
                    cursor = index.lf(cursor)
                    steps += 1
                    self.assertLess(steps, index.sample_stride)

    def test_seeded_random_round_trips(self):
        rng = random.Random(379420)
        queries = 0
        with TemporaryDirectory() as folder:
            path = Path(folder) / "index"
            for trial in range(150):
                alphabet = rng.choice([1, 3, 9, 256])
                n = rng.randrange(100)
                data = bytes(rng.randrange(alphabet) for _ in range(n))
                FMIndex.build(data, rng.randint(1, 22), rng.randint(1, 30)).save(path)
                index = FMIndex.load(path)
                for i in range(24):
                    start = rng.randint(0, n)
                    pattern = data[start:start + rng.randrange(12)] if i % 2 else bytes(
                        rng.randrange(alphabet) for _ in range(rng.randrange(12)))
                    expected = naive(data, pattern)
                    self.assertEqual(expected, index.locate(pattern), (trial, i))
                    self.assertEqual(len(expected), index.count(pattern))
                    queries += 1
        self.assertEqual(3600, queries)

    def test_corrupt_records_and_semantic_forgery(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "bad"
            index = FMIndex.build(b"banana", 3, 2)
            index.save(path)
            original = path.read_bytes()
            header = original[:HEADER.size]
            compressed = original[HEADER.size:-32]
            decoded = zlib.decompress(compressed)

            def pack(payload, header=header):
                record = header + zlib.compress(payload)
                return record + hashlib.sha256(record).digest()

            def change_at(pos):
                value = bytearray(decoded)
                value[pos] ^= 1
                return pack(value)

            FMIndex.build(b"ab", 10, 10).save(path)
            ab_record = path.read_bytes()
            ab_payload = zlib.decompress(ab_record[HEADER.size:-32])
            # This BWT is a permutation with multiple LF cycles and valid small tables.
            wrong_cycle = pack(b"a\0b" + ab_payload[3:], ab_record[:HEADER.size])
            spoofed_header = bytearray(header)
            struct.pack_into("<I", spoofed_header, 8, 0xfffffff0)
            cases = [b"", original[:-1], original + b"x", original[:-32] + bytes(32),
                     pack(decoded + b"x"), change_at(7), change_at(len(decoded)-4),
                     wrong_cycle, pack(decoded, bytes(spoofed_header))]
            for i, payload in enumerate(cases):
                with self.subTest(i=i):
                    path.write_bytes(payload)
                    with self.assertRaises(InvalidIndex):
                        FMIndex.load(path)

    def test_cli_real_files_and_failures(self):
        def run(*args):
            return subprocess.run([sys.executable, str(ROOT / "shelf.py"), *args],
                                  capture_output=True, text=True)
        with TemporaryDirectory() as folder:
            data, path = Path(folder) / "source", Path(folder) / "shelf"
            data.write_bytes("哈哈哈📚".encode() + b"\xff\x00")
            self.assertEqual(0, run("build", data, path).returncode)
            data.unlink()
            self.assertEqual([0, 3], json.loads(run("locate", path, "哈哈").stdout)["offsets"])
            self.assertEqual([13], json.loads(run("locate", path, "--hex", "ff00").stdout)["offsets"])
            self.assertEqual(16, json.loads(run("count", path, "").stdout)["count"])
            for args in [("count", path), ("count", path, "--hex", "x"),
                         ("count", path, "a", "--hex", "61"), ("build", path, path),
                         ("build", path, data, "--sample-stride", "0")]:
                result = run(*args)
                self.assertEqual(2, result.returncode)
                self.assertFalse(result.stdout)
                self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
