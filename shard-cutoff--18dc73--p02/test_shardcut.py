import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


def cli(*args):
    return subprocess.run([sys.executable, "-B", str(HERE / "shardcut.py"), *map(str, args)],
                          capture_output=True, text=True, check=False)


class InputBoundaryTests(unittest.TestCase):
    def test_ambiguous_columns_do_not_publish(self):
        for header in ("shard,score,id,score", "shard,score,id,id", "shard,score,id,shard"):
            with self.subTest(header=header), tempfile.TemporaryDirectory() as tmp:
                src, dst = Path(tmp, "bad.csv"), Path(tmp, "bad.bin")
                src.write_text(header + "\neast,99,1,0\nwest,1,2,98\n")
                result = cli("pack", src, dst)
                self.assertEqual(result.returncode, 2)
                self.assertIn("duplicate CSV column", result.stderr)
                self.assertFalse(dst.exists())

    def test_row_width_must_match_header(self):
        for row in ("east,99", "east,99,1,90"):
            with self.subTest(row=row), tempfile.TemporaryDirectory() as tmp:
                src, dst = Path(tmp, "bad.csv"), Path(tmp, "bad.bin")
                src.write_text("shard,score,id\n" + row + "\n")
                self.assertEqual(cli("pack", src, dst).returncode, 2)
                self.assertFalse(dst.exists())


class HybridLogicTests(unittest.TestCase):
    def test_all_methods_against_independent_full_sort(self):
        from itertools import product
        from shardcut import ALL_METHODS, Archive, query, write_archive
        small, large = -(1 << 63), (1 << 63) - 1
        cases = [{}, {"e": [(large, -2), (-1, 3), (small, large)],
                      "w": [(large, small), (-2, 4)]},
                 {"a": [(2, 0), (2, 3)], "b": [(2, 1), (2, 2), (-1, 4)]}]
        count = 0
        with tempfile.TemporaryDirectory() as tmp:
            for i, case in enumerate(cases):
                oracle = sorted((r for rows in case.values() for r in rows),
                                key=lambda row: (-row[0], row[1]))
                for size in (1, 2, 8):
                    path = Path(tmp, f"{i}-{size}")
                    write_archive(path, case, size)
                    for k, q, method in product((1, 3, 9), (1, 9, 1 << 64), ALL_METHODS):
                        with path.open("rb", buffering=0) as source:
                            got = query(Archive(source), k, q, method, True)
                        self.assertEqual(got["top"], oracle[:k])
                        self.assertEqual(got["pages"], len(got["trace"]))
                        self.assertEqual(got["rows"], sum(p["rows"] for p in got["trace"]))
                        count += 1
        self.assertEqual(count, 324)


if __name__ == "__main__":
    unittest.main()
