import csv
import itertools
import json
import random
import subprocess
import sys
import tempfile
import unittest
from io import StringIO
from pathlib import Path

import side_index as si


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "examples/river.json"
INDEX = ROOT / "examples/river.csv"


def cli(*args):
    return subprocess.run([sys.executable, str(ROOT / "side_index.py"), *map(str, args)],
                          capture_output=True, text=True)


class OracleTests(unittest.TestCase):
    def test_candidates_and_every_complete_witness(self):
        for seed in (13, 29, 47):
            rng = random.Random(seed)
            for _ in range(250):
                k, n = rng.randint(1, 4), rng.randint(1, 5)
                sides = [si.Side(str(s), rng.randrange(1, 6), 0, "t") for s in range(k)]
                rows = [si.Entry(str(i), rng.randrange(5), rng.choice(["", "", *[s.id for s in sides]]),
                                 "T", "", "p") for i in range(n)]
                def valid(path):
                    for i, s in enumerate(path):
                        if rows[i].local >= sides[s].duration or rows[i].anchor not in ("", sides[s].id):
                            return False
                        if i and (s < path[i - 1] or (s == path[i - 1] and rows[i].local < rows[i - 1].local)):
                            return False
                    return True
                paths = {p for p in itertools.product(range(k), repeat=n) if valid(p)}
                got, conflict = si.solve(sides, rows)
                self.assertEqual(bool(conflict), not paths)
                if not paths:
                    first = int(conflict["entry"])
                    self.assertTrue(any(valid(p) for p in itertools.product(range(k), repeat=first)))
                    self.assertFalse(any(valid(p) for p in itertools.product(range(k), repeat=first + 1)))
                    continue
                for i, candidates in enumerate(got):
                    self.assertEqual(candidates, sorted({p[i] for p in paths}))
                    for s in candidates:
                        witness = tuple(si.witness(rows, got, i, s))
                        self.assertIn(witness, paths)
                        self.assertEqual(witness[i], s)

    def test_clock(self):
        for spelling, expected in [("61:02.5", 3662500), ("1:01:02.035", 3662035), ("0:00", 0)]:
            self.assertEqual(si.millis(spelling), expected)
            self.assertEqual(si.millis(si.clock(expected)), expected)
        for value in ["0:60", "1:60:01", "-1:01", "1", "0:01.0005", "00:１1", 10, True]:
            with self.assertRaises(si.InputError):
                si.millis(value)

    def test_empty_side_equal_marks_and_cut(self):
        sides = [si.Side("A", 6, 0, "a"), si.Side("B", 2, 6, "b"), si.Side("C", 6, 8, "c")]
        rows = [si.Entry(str(i), t, a, "t", "", "p") for i, (t, a) in enumerate([(4, "A"), (4, "A"), (3, "")])]
        self.assertEqual(si.solve(sides, rows), ([[0], [0], [2]], None))
        self.assertEqual(si.solve(sides, [si.Entry("x", 6, "", "t", "", "p")])[1]["entry"], "x")


class InterfaceTests(unittest.TestCase):
    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "memo"
            result = cli("check", MANIFEST, INDEX, "--out", out)
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads((out / "review.json").read_text())
            self.assertEqual((data["resolved"], data["ambiguous"]), (5, 2))
            with (out / "resolved.csv").open(newline="") as f:
                saved = list(csv.DictReader(f))
            self.assertEqual([r["access"] for r in saved], ["00:03:00", "00:08:00", "00:11:00", "00:12:00", "00:31:00"])
            for side in ("2A", "2B"):
                result = cli("witness", MANIFEST, INDEX, "R05", side)
                self.assertEqual(result.returncode, 0, result.stderr)
                trace = list(csv.DictReader(StringIO(result.stdout)))
                self.assertEqual(len(trace), 7)
                self.assertEqual(trace[4]["side"], side)
            before = (out / "review.json").read_bytes()
            self.assertEqual(cli("check", MANIFEST, INDEX, "--out", out).returncode, 2)
            self.assertEqual(before, (out / "review.json").read_bytes())

    def test_contradiction_and_infeasible_witness(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "conflict"
            res = cli("check", MANIFEST, ROOT / "examples/conflict.csv", "--out", out)
            self.assertEqual(res.returncode, 1)
            data = json.loads((out / "review.json").read_text())
            self.assertEqual(data["conflict"]["entry"], "R06")
            self.assertEqual(data["resolved"], 0)
            self.assertEqual(len((out / "resolved.csv").read_text().splitlines()), 1)
        self.assertEqual(cli("witness", MANIFEST, INDEX, "R05", "1A").returncode, 2)

    def test_invalid_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            for old, new in [('R02,', 'R01,'), ('3:00,1A,', '3:00,Z,'),
                             ('id,local,', 'id,id,'), ('R02,8:00,,', 'R02,-8:00,,'),
                             ('R02,8:00,,', 'R02,8:00,,extra,')]:
                index = p / "bad.csv"
                index.write_text(INDEX.read_text().replace(old, new))
                self.assertEqual(cli("check", MANIFEST, index).returncode, 2)
            for old, new in [('"1B"', '"1A"'), ('"9:00"', '"0:00"'), ('"ordered-concatenation"', '"crossfade"'),
                             ('"access_id":', '"access_id":"old", "access_id":')]:
                manifest = p / "bad.json"
                manifest.write_text(MANIFEST.read_text().replace(old, new))
                self.assertEqual(cli("check", manifest, INDEX).returncode, 2)


if __name__ == "__main__":
    unittest.main()
