import bisect
import contextlib
import io
import random
import struct
import tempfile
import unittest
from pathlib import Path

from rows import main
from rowset import LIMIT, WIDTH, Array, Runs, RowSet, decode


class Portable(unittest.TestCase):
    def test_handwritten(self):
        fixtures = [
            ("3a30000000000000", []),
            ("3a300000010000000000000010000000ffff", [65535]),
            ("3b3000000100000700010000000700", list(range(8))),
            ("3b3003000100000700010000000200000003000000250000002b0000002d000000"
             "2f000000010000000700000000000000", [*range(8), WIDTH, 2*WIDTH, 3*WIDTH]),
        ]
        for hex_data, rows in fixtures:
            r = decode(bytes.fromhex(hex_data))
            self.assertEqual(list(r), rows)
            self.assertEqual(r.encode(), bytes.fromhex(hex_data))

    def test_run_sweep(self):
        # Force run input, including representations longer than an auto-encoder chooses.
        rng = random.Random(20261203)
        specimens = [[(0, WIDTH)], [(0, 1), (WIDTH-1, WIDTH)], [(2, 5), (9, 12)],
                     [(5, 9)], [(0, 5), (12, WIDTH)]]
        for _ in range(8):
            ends = sorted(rng.sample(range(256), 32))
            specimens.append(list(zip(ends[::2], ends[1::2])))
        for runs_a in specimens:
            for runs_b in specimens:
                a, b = Runs(runs_a), Runs(runs_b)
                values_a, values_b = set(a), set(b)
                for op, want in (("and", values_a & values_b), ("or", values_a | values_b),
                                 ("diff", values_a - values_b)):
                    result = RowSet({0:a}).operation(RowSet({0:b}), op)
                    self.assertEqual(list(decode(result.encode())), sorted(want))
                    if want:
                        self.assertEqual(result.rank(result.select(result.size//2)), result.size//2+1)
        full = RowSet({0: Runs([(0, WIDTH)])})
        fragment = RowSet({0: Runs((x, x+1) for x in range(0, WIDTH, 2))})
        self.assertEqual(full.operation(fragment, "and").entries[0].kind, "bitmap")

    def test_threshold(self):
        for n, kind in [(4095, "array"), (4096, "array"), (4097, "bitmap")]:
            r = RowSet.from_rows(range(0, 2*n, 2))
            self.assertEqual(r.entries[0].kind, kind)
            self.assertEqual(list(decode(r.encode())), list(r))

    def test_all_pairings(self):
        samples = [{2, 4, 5, 65535}, set(range(1, 6001)), set(range(0, WIDTH, 5))]
        for a in samples:
            for b in samples:
                left, right = RowSet.from_rows(a), RowSet.from_rows(b)
                for op, want in [("or", a | b), ("and", a & b), ("diff", a - b)]:
                    result = decode(left.operation(right, op).encode())
                    self.assertEqual(list(result), sorted(want))

    def test_random_partition_queries(self):
        rng = random.Random(261202)
        for _ in range(8):
            a = set(rng.sample(range(4*WIDTH), 280))
            start = rng.randrange(2*WIDTH)
            a.update(range(start, start+200))
            a.add(LIMIT-1)
            ordered = sorted(a)
            r = decode(RowSet.from_rows(a).encode())
            b = set(rng.sample(range(4*WIDTH), 130)) | {start, LIMIT-1}
            other = RowSet.from_rows(b)
            for op, want in [("or", a | b), ("and", a & b), ("diff", a-b)]:
                self.assertEqual(list(r.operation(other, op)), sorted(want))
            for i, row in enumerate(ordered):
                self.assertEqual(r.select(i), row)
                self.assertEqual(r.rank(row), i+1)
            for _ in range(64):
                lo, hi = sorted(rng.sample(range(4*WIDTH), 2))
                self.assertEqual(r.count(lo, hi),
                                 bisect.bisect_left(ordered, hi)-bisect.bisect_left(ordered, lo))

    def test_total_cardinality(self):
        full = Runs([(0, WIDTH)])
        r = decode(RowSet((i, full) for i in range(WIDTH)).encode())
        self.assertEqual(r.size, LIMIT)
        self.assertEqual(r.count(0, LIMIT), LIMIT)
        self.assertEqual(r.count(LIMIT, LIMIT), 0)
        for x in (0, WIDTH-1, WIDTH, LIMIT-1):
            self.assertEqual(r.select(x), x)
            self.assertEqual(r.rank(x), x+1)

    def test_malformed(self):
        good = RowSet.from_rows([4, 10]).encode()
        dense = bytearray(RowSet.from_rows(range(0, 9000, 2)).encode())
        dense[-1] = 1
        variants = [
            b"", b"xxxx", struct.pack("<II", 12346, 65537),
            good + b"x", good[:-1], good[:12] + bytes(4) + good[16:],
            good[:-2] + good[-4:-2], dense,
            bytes.fromhex("3b3000000100000700010000000800"),
            bytes.fromhex("3b30000001000001000100ffff0100"),
            bytes.fromhex("3b300000010000030002000000010001000100"),
        ]
        repeated = bytearray(RowSet({1: Array([1]), 2: Array([2])}).encode())
        repeated[12:14] = repeated[8:10]
        variants.append(repeated)
        for data in variants:
            with self.subTest(length=len(data)), self.assertRaises(ValueError):
                decode(data)
        for cut in range(len(good)):
            with self.assertRaises(ValueError):
                decode(good[:cut])

    def test_invalid_run_cannot_replace_published_output(self):
        malformed = bytes.fromhex("3b300000010000050002006400020067000200")
        legal = bytes.fromhex("3b30000001000005000200640002006a000200")
        with tempfile.TemporaryDirectory() as folder:
            bad, good, output = (Path(folder) / name for name in ("bad", "good", "output"))
            bad.write_bytes(malformed)
            good.write_bytes(legal)
            output.write_bytes(legal)
            for op in ("and", "or", "diff"):
                for left, right in ((bad, good), (good, bad)):
                    with self.assertRaisesRegex(ValueError, "overlap or touch"):
                        main([op, str(left), str(right), str(output)])
                    self.assertEqual(output.read_bytes(), legal)
            self.assertEqual(list(decode(legal)), [100, 101, 102, 106, 107, 108])

    def test_cli_and_errors(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            txt, out = p / "in", p / "out"
            txt.write_text("42\n0\n42\n")
            main(["encode", str(txt), str(out)])
            for args, expected in [(["decode"], "0\n42\n"), (["count", "0", "42"], "1\n"),
                                   (["rank", "42"], "2\n"), (["select", "1"], "42\n")]:
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    main([args[0], str(out), *args[1:]])
                self.assertEqual(buf.getvalue(), expected)
            old = out.read_bytes()
            for bad in ("-1", "1.1", str(LIMIT), "1,2", "１"):
                txt.write_text("1\n" + bad)
                with self.assertRaisesRegex(ValueError, ":2:"):
                    main(["encode", str(txt), str(out)])
                self.assertEqual(out.read_bytes(), old)
            for args in [["select", "2"], ["rank", "-1"], ["count", "2", "1"]]:
                with self.assertRaises(ValueError):
                    main([args[0], str(out), *args[1:]])
            with self.assertRaises(ValueError):
                RowSet.from_rows([]).select(0)


if __name__ == "__main__":
    unittest.main()
