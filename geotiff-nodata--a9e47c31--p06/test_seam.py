import csv
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def rows(path):
    return [line.split() for line in path.read_text().splitlines()[6:]]


class MergeTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)

    def tile(self, name, body, x="0", y="0", width=2, height=2,
             cell="1", form="corner", nodata="-9"):
        p = self.work / (name + ".asc")
        p.write_text(f"NCOLS {width}\nnrows {height}\nxll{form} {x}\nyll{form} {y}\n"
                     f"cellsize {cell}\n" + (f"NODATA_value {nodata}\n" if nodata else "") + body)
        return p

    def run_cli(self, paths, *options, out="result", ok=True):
        target = self.work / out
        r = subprocess.run([sys.executable, ROOT / "seam.py", "-o", target, *options, *paths],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0 if ok else 2, (r.stdout, r.stderr))
        if not ok:
            self.assertFalse(target.exists())
            return r.stderr
        return target

    def test_alignment_holes_disagreement_and_provenance(self):
        a = self.tile("a", "1 -9\n3 4\n")
        b = self.tile("b", "12 13 2 8", x="1.5", y="1.5", form="center")
        # b lies one row north and one column east; its lower left fills a's upper right hole.
        for p in (a,b):
            p.with_suffix(".prj").write_text('LOCAL_CS["test"]')
        out = self.run_cli([a,b])
        self.assertEqual(rows(out/"dem.asc"), [["-9999","12","13"],["1","2","8"],["3","4","-9999"]])
        self.assertEqual(rows(out/"source.asc"), [["0","2","2"],["1","2","2"],["1","1","0"]])
        self.assertEqual(rows(out/"coverage.asc"), [["0","1","1"],["1","1","1"],["1","1","0"]])
        self.assertEqual((out/"dem.prj").read_bytes(), a.with_suffix(".prj").read_bytes())
        m = json.loads((out/"manifest.json").read_text())
        self.assertEqual(m["sources"][1]["sha256"], hashlib.sha256(b.read_bytes()).hexdigest())
        self.assertEqual(m["stats"]["missing_cells"], 2)

    def test_precedence_and_ties(self):
        a = self.tile("a","4 2\n1 -9")
        b = self.tile("b","1 2\n5 -9")
        msg = self.run_cli([a,b],ok=False)
        self.assertIn("disagreement",msg)
        for policy, top, bottom, owners in [
                ("first", "4", "1", ["1","1"]), ("last","1","5",["2","2"]),
                ("min","1","1",["2","1"]), ("max","4","5",["1","1"])]:
            out = self.run_cli([a,b],"--policy",policy,out=policy)
            self.assertEqual(rows(out/"dem.asc"), [[top,"2"],[bottom,"-9999"]])
            self.assertEqual(rows(out/"source.asc")[0],owners)
            self.assertEqual(rows(out/"coverage.asc"), [["2","2"],["2","0"]])
            with (out/"conflicts.csv").open() as f:
                conflicts = list(csv.DictReader(f))
            self.assertEqual(len(conflicts),2)
            self.assertEqual(json.loads(conflicts[0]["observations"]),[[1,"4"],[2,"1"]])
            self.assertEqual((conflicts[0]["x_center"],conflicts[0]["y_center"]),("0.5","1.5"))

    def test_alignment_and_projection_guards(self):
        a = self.tile("a","1 2 3 4")
        b = self.tile("b","1 2 3 4",x=".5")
        self.assertIn("off lattice",self.run_cli([a,b],ok=False))
        b = self.tile("b","1 2 3 4",cell=".5")
        self.assertIn("cellsize",self.run_cli([a,b],ok=False))
        b = self.tile("b","1 2 3 4")
        a.with_suffix(".prj").write_text('LOCAL_CS["A"]')
        self.assertIn("projection",self.run_cli([a,b],ok=False))
        b.with_suffix(".prj").write_text('LOCAL_CS["B"]')
        self.assertIn("projection",self.run_cli([a,b],ok=False))

    def test_invalid_input_and_retry(self):
        a = self.tile("a","0 2 3 4",nodata=None)
        for body in ("1 2 3", "1 2 3 4 5", "1 2 3 NaN", "1 2 3 junk"):
            p = self.tile("b",body)
            self.run_cli([a,p], "--policy","last",ok=False)
            self.assertFalse(any(self.work.glob(".seam-*")))
        p = self.tile("b","-9 -9 -9 -9")
        out = self.run_cli([a,p])
        self.assertEqual(rows(out/"dem.asc"), [["0","2"],["3","4"]])
        before = (out/"manifest.json").read_bytes()
        r = subprocess.run([sys.executable, ROOT/"seam.py","-o",out,a],capture_output=True)
        self.assertEqual(r.returncode,2)
        self.assertEqual((out/"manifest.json").read_bytes(),before)

    def test_destination_nodata_is_distinct_from_source_nodata(self):
        a = self.tile("a","-9 -9999 0 -1")
        self.assertIn("output NoData",self.run_cli([a],ok=False))
        out = self.run_cli([a],"--nodata=-8888")
        self.assertEqual(rows(out/"dem.asc"),[["-8888","-9999"],["0","-1"]])

    def test_export_reopens_for_large_decimals_and_derived_origin(self):
        source = self.tile("wide", "1e50 123456789012345678901234567890.5",
                           x="1e50", y="0.5", form="center", width=2, height=1)
        first = self.run_cli([source])
        second = self.run_cli([first/"dem.asc"], out="again")
        self.assertEqual((first/"dem.asc").read_bytes(), (second/"dem.asc").read_bytes())
        from decimal import Decimal
        values = rows(first/"dem.asc")[0]
        self.assertEqual([Decimal(v) for v in values],
                         [Decimal("1e50"), Decimal("123456789012345678901234567890.5")])

    def test_malformed_ambiguous_origin(self):
        a = self.tile("a","1 2 3 4")
        a.write_text(a.read_text().replace("yllcorner","yllcenter"))
        self.assertIn("origin", self.run_cli([a],ok=False))

    def test_portable_bundle_verification(self):
        a = self.tile("a","1 2 3 4")
        a.with_suffix(".prj").write_text('LOCAL_CS["test"]')
        bundle = self.run_cli([a])
        def check(*inputs):
            return subprocess.run([sys.executable, ROOT/"verify.py", bundle, *inputs],
                                  capture_output=True, text=True)
        self.assertEqual(check(a).returncode, 0)
        a.write_text(a.read_text().replace("1 2 3 4","1 2 3 5"))
        self.assertIn("source 1", check(a).stderr)
        self.assertEqual(check().returncode, 0)
        (bundle/"source.prj").write_bytes(b"CORRUPTED")
        self.assertIn("source.prj", check().stderr)
        (bundle/"source.prj").write_bytes(a.with_suffix(".prj").read_bytes())
        (bundle/"dem.asc").write_bytes(b"")
        self.assertIn("dem.asc", check().stderr)

    def test_real_terrain(self):
        source = ROOT/"examples"
        out = self.run_cli([source/"west.asc",source/"east.asc"],"--policy","first")
        raw = "".join(" ".join(row)+"\n" for row in rows(out/"dem.asc")).encode()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         "d8feb0a35c8a7062afc44fca2cdd8ac679f75620ea32700c0da6070310f1753b")
        m = json.loads((out/"manifest.json").read_text())
        self.assertEqual(m["stats"], {"valid_cells":384,"missing_cells":0,"overlap_cells":62,
                                      "conflict_cells":1})
        self.assertEqual(rows(out/"source.asc")[8][11],"2")


if __name__ == "__main__":
    unittest.main()
