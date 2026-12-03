import csv
import io
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"


class TrajectoryCLI(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.work = Path(self.tmp.name)
        self.csv = self.work / "survey.csv"
        self.frame = self.work / "frame.json"
        self.frame.write_bytes((EX / "volve-frame.json").read_bytes())
        self.frame_set(tie_north=0, tie_east=0, tie_tvd=0)

    def frame_set(self, **changes):
        f = json.loads(self.frame.read_text())
        f.update(changes)
        self.frame.write_text(json.dumps(f))

    def stations(self, *rows):
        with self.csv.open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["md", "inc_deg", "azi_deg"])
            w.writerows(rows)

    def invoke(self, *args, good=True):
        p = subprocess.run([sys.executable, "-B", str(ROOT / "dogleg.py"), *map(str, args)],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0 if good else 2, p.stderr)
        self.assertNotIn("Traceback", p.stderr)
        return p

    def query(self, *depths):
        return self.table(self.invoke("query", self.csv, *depths, "--frame", self.frame))

    @staticmethod
    def table(p):
        return list(csv.DictReader(io.StringIO(p.stdout)))

    def test_field_reference(self):
        rows = self.table(self.invoke("stations", EX/"volve-f1.csv", "--frame", EX/"volve-frame.json"))
        self.assertEqual(len(rows), 5)
        self.assertEqual(rows[0]["dls_deg"], "")
        for row, tvd, dls in zip(rows[1:], (3099.027254,3136.382977,3173.568060,3184.498981),
                                 (.053921,.150103,.134568,0)):
            self.assertAlmostEqual(float(row["tvd"]), tvd, delta=1e-5)
            self.assertAlmostEqual(float(row["dls_deg"]), dls, delta=1e-6)
            self.assertEqual((row["length_unit"], row["dls_span"], row["north_reference"]),
                             ("m", "30", "grid"))

    def test_published_two_station_example(self):
        row = self.table(self.invoke("stations", EX/"tutorial.csv", "--frame", EX/"tutorial-frame.json"))[-1]
        for k, expected in zip(("north","east","tvd"), (27.22,19.45,94.01)):
            self.assertAlmostEqual(float(row[k]), expected, delta=.005)
        self.assertEqual((row["length_unit"],row["dls_span"]), ("ft","100"))

    def test_vertical_tie_in_and_rising_leg(self):
        self.frame_set(tie_north=-200, tie_east=86, tie_tvd=-2)
        self.stations((200,180,12), (250,180,195))
        row = self.query(240)[0]
        self.assertAlmostEqual(float(row["north"]), -200)
        self.assertAlmostEqual(float(row["east"]), 86)
        self.assertAlmostEqual(float(row["tvd"]), -42)
        self.assertEqual(float(row["dls_deg"]), 0)
        self.assertEqual(row["azi_deg"], "")

    def test_quarter_circle_arbitrary_md_and_left_interval(self):
        self.stations((0,0,45),(100,90,0),(200,90,0))
        rows = self.query(150, 50, 100, 0, 50)
        self.assertEqual([float(r["md"]) for r in rows], [150,50,100,0,50])
        self.assertEqual(rows[1], rows[-1])
        R = 200 / math.pi
        for row, theta in zip(rows[1:3], (math.pi/4, math.pi/2)):
            self.assertAlmostEqual(float(row["north"]), R*(1-math.cos(theta)), places=8)
            self.assertAlmostEqual(float(row["tvd"]), R*math.sin(theta), places=8)
            self.assertAlmostEqual(float(row["inc_deg"]), math.degrees(theta), places=8)
            self.assertAlmostEqual(float(row["dls_deg"]), 27)
            self.assertEqual((row["from_station"],row["to_station"]), ("1","2"))
        self.assertEqual(rows[3]["dls_deg"], "")
        self.assertEqual(rows[3]["azi_deg"], "")

    def test_cross_north_and_arc_subdivision(self):
        self.stations((70,90,359), (150,90,1))
        middle, end = self.query(90,150)
        self.assertAlmostEqual(float(middle["azi_deg"]), 359.5)
        self.assertAlmostEqual(float(end["dogleg_deg"]), 2)
        self.assertAlmostEqual(float(end["east"]), 0)
        self.stations((70,90,359), (90,middle["inc_deg"],middle["azi_deg"]), (150,90,1))
        split = self.query(150)[0]
        for k in ("north","east","tvd","dls_deg"):
            self.assertAlmostEqual(float(split[k]), float(end[k]), places=9)

    def test_near_parallel_resolves_tiny_arc(self):
        self.stations((0,10,90), (20,10.00000001,90))
        row = self.query(10)[0]
        self.assertAlmostEqual(float(row["dogleg_deg"]), 1e-8, delta=1e-13)
        self.assertAlmostEqual(float(row["inc_deg"]), 10.000000005, places=10)

    def test_antipodal_and_almost_antipodal_report_interval(self):
        for deg in (180, 179.9999999):
            self.stations((0,90,0), (100,90,deg))
            p = self.invoke("stations", self.csv, "--frame", self.frame, good=False)
            self.assertIn("反平行", p.stderr)
            self.assertIn("1→2", p.stderr)
            self.assertEqual(p.stdout, "")

    def test_bad_inputs_and_frame(self):
        for bad in ((10,15,5), (9,13,5), (100,15,360), (100,-1,0), (100,5,"nan"), (100,2,"")):
            self.stations((10,15,22), bad)
            self.invoke("stations", self.csv, "--frame", self.frame, good=False)
        self.stations((10,0,0), (90,2,0))
        for md in ("nan", 0, 91):
            self.invoke("query", self.csv, md, "--frame", self.frame, good=False)
        self.invoke("stations", self.csv, good=False)
        self.frame_set(north_reference="")
        self.invoke("stations", self.csv, "--frame", self.frame, good=False)

    def test_archive_reopens_without_csv_and_rejects_tamper(self):
        self.stations((25,0,0),(75,55,120))
        dest = self.work / "saved.json"
        before = self.query(39)
        self.invoke("save", self.csv, "--frame", self.frame, "-o", dest)
        self.csv.unlink()
        self.frame.unlink()
        self.assertEqual(self.table(self.invoke("query", dest, 39)), before)
        f = json.loads(dest.read_text())
        f["survey"]["stations"][1][2] = 0
        dest.write_text(json.dumps(f))
        self.assertIn("摘要", self.invoke("stations", dest, good=False).stderr)

    def test_atomic_output_and_protect_source(self):
        self.stations((0,0,0),(1,2,0))
        p = self.work / "result.csv"
        expected = self.invoke("stations", self.csv, "--frame", self.frame).stdout
        self.invoke("stations", self.csv, "--frame", self.frame, "-o", p)
        self.assertEqual(p.read_text(), expected)
        self.invoke("query", self.csv, 0, 2, "--frame", self.frame, "-o", p, good=False)
        self.assertEqual(p.read_text(), expected)
        old = self.csv.read_bytes()
        self.invoke("stations", self.csv, "--frame", self.frame, "-o", self.csv, good=False)
        self.assertEqual(self.csv.read_bytes(), old)
