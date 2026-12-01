import itertools
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

from geometry import Path as Shape, fit
from gtfs import Feed
from servicefold import audit

ROOT = Path(__file__).parent
HAIR = ROOT / "examples/hairpin"
HSL = ROOT / "examples/hsl"
TRAM = "1001_20261130_Ke_1_0537"


def command(*args):
    return subprocess.run([sys.executable, "-B", str(ROOT / "servicefold.py"), *map(str,args)],
                          capture_output=True, text=True)


class AuditTests(unittest.TestCase):
    def test_hairpin(self):
        with Feed(HAIR) as feed:
            rows = audit(feed, "fold", 10)["stops"]
        self.assertEqual([r["sequence"] for r in rows], [10,20,30,40])
        self.assertEqual(rows[2]["segment"], [2,3])
        self.assertEqual(rows[2]["flags"], ["nearest-backtrack","order-adjusted","off-shape"])
        self.assertAlmostEqual(rows[2]["along_m"],1578.97,delta=.1)
        self.assertTrue(all(a["along_m"] <= b["along_m"] for a,b in zip(rows,rows[1:])))

    def test_hsl_fixture(self):
        result = command("audit", HSL, TRAM, "--json")
        self.assertEqual(result.returncode,0,result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["shape_id"], "1001_20261109_1")
        self.assertEqual(len(report["stops"]),27)
        self.assertEqual(report["stops"][0]["name"],"Telakkakatu")
        self.assertAlmostEqual(report["rms_m"], 2.99, places=2)

    def test_zip_equals_directory(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)/"sample.zip"
            with ZipFile(path,"w") as archive:
                for file in HAIR.glob("*.txt"):
                    archive.write(file,file.name)
            self.assertEqual(command("audit",path,"fold").stdout,command("audit",HAIR,"fold").stdout)
            self.assertEqual(command("trips",path).stdout,"trip_id,shape_id\nfold,there-and-back\n")

    def test_duplicate_sequence(self):
        with tempfile.TemporaryDirectory() as td:
            directory = Path(td)/"fixture"
            shutil.copytree(HAIR,directory)
            with (directory/"stop_times.txt").open("a") as f:
                f.write("fold,30,C\n")
            result = command("audit",directory,"fold")
            self.assertEqual(result.returncode,2)
            self.assertIn("duplicate stop_sequence",result.stderr)

    def test_bad_trip(self):
        self.assertEqual(command("audit",HAIR,"no-such-trip").returncode,2)

    def test_automation_exit(self):
        self.assertEqual(command("audit",HAIR,"fold","--threshold","10","--fail-on-distance").returncode,1)
        self.assertEqual(command("audit",HAIR,"fold","--threshold","20","--fail-on-distance").returncode,0)

    def test_finite_objective(self):
        path = Shape([(0,0),(0,.01),(.001,.01),(.001,0)])
        stops = [(0,.005),(.001,.01),(.0001,.004)]
        _, positions = fit(path,stops)
        oracle = min(sum(p.error**2 for p in seq)
                     for seq in itertools.product(*(path.candidates(stop) for stop in stops))
                     if all(a.along <= b.along for a,b in zip(seq,seq[1:])))
        self.assertAlmostEqual(sum(p.error**2 for p in positions),oracle)

    def test_antimeridian_and_repeated_vertex(self):
        path = Shape([(0,179.99),(0,179.99),(0,-179.99)])
        self.assertAlmostEqual(path.length,2223.9,delta=.2)
        _, pos = fit(path,[(0,179.99),(0,180),(0,-179.99)])
        self.assertAlmostEqual(pos[1].along,path.length/2,places=4)
        self.assertLess(pos[1].error,.01)


if __name__ == "__main__":
    unittest.main()
