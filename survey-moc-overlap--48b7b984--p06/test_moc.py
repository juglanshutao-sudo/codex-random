import random
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import moc


def decode(s):
    return moc.normalize(sorted(moc.parse_ascii(s.encode())[0]))


class SpaceAlgebra(unittest.TestCase):
    def test_maximum_order(self):
        last = moc.SKY - 1
        one = decode(f"29/{last}")
        full = decode("0/0-11 29/")
        almost = moc.difference(full, one)
        self.assertEqual(one, [(last, moc.SKY)])
        self.assertEqual(moc.measure(almost), last)
        self.assertEqual(sum(map(len, moc.cells(almost).values())), 98)
        self.assertEqual(decode(moc.ascii_output(moc.cells(almost), 29)), almost)

    def test_redundant_parent_and_siblings(self):
        spans = decode("s0/1 1/0-7 2/0-31 29/")
        self.assertEqual(moc.ascii_output(moc.cells(spans), 29), "0/0-1\n29/\n")
        self.assertEqual(decode("29/"), [])
        self.assertEqual(moc.ascii_output({}, 29), "29/\n")

    def test_exhaustive_tiny_sets(self):
        for mask_a in range(16):
            for mask_b in range(16):
                a, b = ({i for i in range(4) if n & (1 << i)} for n in (mask_a, mask_b))
                aa, bb = (moc.normalize((i, i+1) for i in sorted(x)) for x in (a, b))
                for op, wanted in zip(moc.OPS, (a & b, a | b, a - b)):
                    actual = moc.calculate(op, aa, bb)
                    self.assertEqual({i for lo, hi in actual for i in range(lo, hi)}, wanted)

    def test_mixed_orders_against_flat_cells(self):
        rng = random.Random(899100)
        for _ in range(48):
            a, b = [{(d, rng.randrange(12 * 4**d)) for d in rng.choices(range(4), k=60)}
                    for _ in range(2)]
            flat_a, flat_b = ({j for d, i in x for j in range(i * 4**(3-d), (i+1) * 4**(3-d))}
                              for x in (a, b))
            aa, bb = (decode(" ".join(f"{d}/{i}" for d, i in x)) for x in (a, b))
            for op, expected in zip(moc.OPS, (flat_a & flat_b, flat_a | flat_b, flat_a-flat_b)):
                spans = moc.calculate(op, aa, bb)
                cells = moc.cells(spans)
                self.assertEqual(decode(moc.ascii_output(cells, 3)), spans)
                actual = {j for d in cells for i in cells[d]
                          for j in range(i * 4**(3-d), (i+1) * 4**(3-d))}
                self.assertEqual(actual, expected)

    def test_cli_error(self):
        import subprocess
        import sys
        with TemporaryDirectory() as tmp:
            bad = Path(tmp)/"bad"
            bad.write_text("0/12")
            out = Path(tmp)/"new"
            cp = subprocess.run([sys.executable, Path(moc.__file__), "union", bad, bad,
                                 "--out", out], capture_output=True)
            self.assertEqual(cp.returncode, 2)
            self.assertIn(b"outside order", cp.stderr)
            self.assertFalse(out.exists())

    def test_output_reserved_during_export(self):
        from unittest.mock import patch
        with TemporaryDirectory() as td:
            folder = Path(td)
            out, source = folder/"reserved", folder/"input"
            source.write_text("0/1")
            original = moc.ascii_output
            reserved = []

            def reserve_then_encode(*args):
                out.mkdir()
                reserved.append(out.stat().st_ino)
                return original(*args)

            with patch.object(moc, "ascii_output", reserve_then_encode):
                with self.assertRaises(FileExistsError):
                    moc.deliver(source, source, "union", out, "ascii")
            self.assertEqual(out.stat().st_ino, reserved[0])
            self.assertEqual(list(out.iterdir()), [])
            self.assertEqual(list(folder.glob(".moc-*")), [])

    def test_rejections(self):
        for s in ("", "0/12", "30/0", "t0/0", "2/7-4", "2/3,4", "2/-1", "1"):
            with self.subTest(s=s), self.assertRaises(ValueError):
                decode(s)

    def test_fits_headers_and_roundtrip(self):
        try:
            fits = moc.fits_module()
        except ValueError:
            self.skipTest("optional FITS dependency unavailable")
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"tiny.fits"
            for s in ("29/", "0/0-11 29/", f"29/{moc.SKY-1}"):
                spans = decode(s)
                moc.fits_output(path, moc.cells(spans), 29)
                self.assertEqual(moc.load(path)[0], spans)
                path.unlink()
            for key, value in (("MOCDIM","TIME"), ("COORDSYS","G"), ("ORDERING","RING"),
                               ("ORDERING","RANGE"), ("MOCORD_S",0), ("TNULL1",16)):
                moc.fits_output(path, {1:[0]}, 1)
                with fits.open(path, mode="update") as h:
                    h[1].header[key] = value
                with self.assertRaises(ValueError):
                    moc.load(path)
                path.unlink()


if __name__ == "__main__":
    unittest.main()
