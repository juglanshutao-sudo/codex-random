import csv
from io import StringIO
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

import stableford as s
from evidence.v0 import distribute

BASE = Path(__file__).resolve().parent
COURSE = (BASE/"samples/course.csv").read_bytes()
CARDS = (BASE/"samples/cards.csv").read_bytes()


class Scoring(unittest.TestCase):
    def test_published_card_every_column(self):
        details, summary = s.reconcile(COURSE, CARDS)
        rows = [r for r in details if r["player"] == "Table1"]
        with (BASE/"samples/table1.csv").open() as src:
            for row, witness in zip(rows, csv.DictReader(src), strict=True):
                self.assertEqual([row["hole"], row["par"], row["si"], row["allowance"],
                                  row["target"] + row["allowance"], row["gross"] or 0, row["points"]],
                                 list(map(int, witness.values())))
        self.assertEqual([r["return_points"] for r in summary], [None, 32, 35])

    def test_cyclic_distribution_against_stroke_by_stroke(self):
        for handicap in range(-145, 146):
            self.assertEqual([s.allocation(handicap, i) for i in range(1, 19)], distribute(handicap))

    def test_cards_and_course_can_be_unordered(self):
        def reversed_rows(data):
            head, *rows = data.splitlines()
            return b"\n".join([head, *reversed(rows)])
        a, b = s.reconcile(COURSE, CARDS)
        c, d = s.reconcile(reversed_rows(COURSE), reversed_rows(CARDS))
        self.assertEqual(b, d)
        for r, t in zip(a, c, strict=True):
            self.assertEqual({k:v for k,v in r.items() if not k.endswith("_line")},
                             {k:v for k,v in t.items() if not k.endswith("_line")})

    def test_open_and_returned_holes(self):
        for raw, claimed, phase, points, flag in [
            ("", None, "open", None, "await-score"), ("PU", None, "open", 0, ""),
            ("", None, "returned", 0, ""), ("", 0, "returned", 0, ""),
            ("", 1, "returned", None, "points-without-gross"), ("9", None, "returned", 0, "")]:
            with self.subTest(raw=raw, claimed=claimed, phase=phase):
                self.assertEqual(s.assess(s.Entry(raw, claimed, 2), phase, 0, 4)[3:], (points, flag))
        self.assertEqual(s.assess(None, "returned", 0, 4)[3:], (None, "missing-row"))

    def test_alternative_target_and_table_range(self):
        altered = COURSE.replace(b"1,5,11,\n", b"1,5,11,6\n", 1)
        rows, _ = s.reconcile(altered, CARDS)
        r = next(r for r in rows if r["player"] == "Table1" and r["hole"] == 1)
        self.assertEqual((r["par"],r["target"],r["points"],r["delta"]), (5,6,2,1))
        for gross, expected in [(1,6),(2,5),(3,4),(4,3),(5,2),(6,1),(7,0),(20,0)]:
            self.assertEqual(s.assess(s.Entry(str(gross),None,2), "returned", 0,5)[3], expected)
        self.assertEqual(s.assess(s.Entry("1",None,2),"returned",1,5)[3:],
                         (None,"outside-published-table"))

    def test_bad_inputs_do_not_collapse_to_zero(self):
        for data in [CARDS.replace(b"Table1,9,",b"Table1,8,",1),
                     CARDS.replace(b"PU,0", b"0,0",1), CARDS.replace(b"+2,",b"-2,",1),
                     CARDS + CARDS.splitlines()[1] + b"\n", CARDS.replace(b"open,",b"closed,",1),
                     CARDS.replace(b",6,1\n", b",6,-1\n",1), b"", CARDS+b"x,x"]:
            with self.assertRaises(s.DataError):
                s.reconcile(COURSE,data)
        for data in [COURSE.replace(b",11,", b",1,",1), COURSE.split(b"\n18,")[0]]:
            with self.assertRaises(s.DataError):
                s.reconcile(data, CARDS)

    def test_zip_roundtrip_and_tamper_detection(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            def cli(*args):
                return subprocess.run([sys.executable, str(BASE/"stableford.py"), *map(str,args)],
                                      cwd=tmp, text=True, capture_output=True)
            packet = base/"Review.zip"
            self.assertEqual(cli("build", BASE/"samples/course.csv", BASE/"samples/cards.csv",packet).returncode,0)
            original = packet.read_bytes()
            self.assertNotEqual(cli("build", BASE/"samples/course.csv", BASE/"samples/cards.csv",packet).returncode,0)
            self.assertEqual(packet.read_bytes(),original)
            out = base/"r.csv"
            self.assertEqual(cli("export",packet,"cards.csv",out).returncode,0)
            self.assertEqual(out.read_bytes(),CARDS)
            selected = cli("show",packet,"--player","Club-Plus","--table","issues")
            self.assertEqual(selected.returncode,0)
            self.assertEqual(list(csv.DictReader(StringIO(selected.stdout)))[0]["delta"],"-1")
            self.assertNotEqual(cli("show",packet,"--player","Absent").returncode,0)
            broken = base/"broken.zip"
            with ZipFile(packet) as old, ZipFile(broken,"w") as new:
                for name in old.namelist():
                    data = old.read(name)
                    new.writestr(name, data + b"edited" if name=="summary.csv" else data)
            result = cli("export",broken,"summary.csv",base/"never.csv")
            self.assertIn("failed recomputation",result.stderr)
            self.assertFalse((base/"never.csv").exists())


if __name__ == "__main__":
    unittest.main()
