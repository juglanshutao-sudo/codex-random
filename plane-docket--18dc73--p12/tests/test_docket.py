from pathlib import Path
from tempfile import TemporaryDirectory
import csv
import itertools
import io
import subprocess
import sys
import unittest
from xml.etree import ElementTree as ET
from examples.make_cases import metadata, write
from plane_docket import inventory, rows
from tiff_index import FormatError, read_tiff

BASE = Path(__file__).resolve().parents[1]
OFFICIAL = BASE / "examples" / "official" / "tubhiswt_C0.ome.tif"


def load(path):
    grids, uses, errors = inventory(path)
    return list(rows(grids, uses)), errors


class Planes(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def file(self, name, tags, z=1, t=1, c=1, count=1, order="XYZTC", uuid=None, **formats):
        path = self.tmp / name
        write(path, metadata(order, z, t, c, tags, uuid), count, **formats)
        return path

    def example(self, name):
        return load(BASE / "examples" / f"{name}.ome.tif")[0]

    def test_spec_1_default_count_and_extra_ifds(self):
        r = self.example("ordered")
        self.assertEqual([(row[1:4], row[6]) for row in r],
                         [((z,t,c), i) for i,(c,t,z) in enumerate(itertools.product(range(2),range(2),range(3)))])
        self.assertTrue(all(row[4] == "mapped" for row in r))

    def test_spec_2_sparse(self):
        r = self.example("sparse")
        coords = [(z,t,c) for z,t,c in itertools.product(range(4),range(3),range(2))]
        self.assertEqual([row[1:4] for row in r[:10]], coords[:10])
        self.assertEqual([row[6] for row in r[:10]], list(range(10)))
        self.assertEqual([row[4] for row in r[10:]], ["missing"]*14)

    def test_spec_3_skip(self):
        r = self.example("skip")
        self.assertEqual([(row[1:4],row[6]) for row in r[:5]],
                         [((0,0,0),3),((1,0,0),4),((2,0,0),5),((3,0,0),6),((0,1,0),7)])
        self.assertEqual([row[4] for row in r[5:]], ["missing"]*19)

    def test_spec_4_reverse(self):
        r = self.example("reverse")
        self.assertEqual([(row[2], row[6]) for row in r], [(t,5-t) for t in range(6)])

    def test_coordinates_conflict_and_missing(self):
        r = self.example("conflict")
        self.assertEqual([(x[1], x[4], x[6]) for x in r],
                         [(0,"coordinate_conflict",0),(0,"coordinate_conflict",1),(1,"missing","")])

    def test_page_claimed_by_two_coordinates(self):
        r,_=load(self.file("a.tif",[{"IFD":0},{"IFD":0,"FirstT":1}],t=2))
        self.assertEqual([x[4] for x in r], ["page_conflict"]*2)

    def test_tiff_orders_and_bigtiff(self):
        for endian,big in itertools.product("<>", (True,False)):
            with self.subTest(endian=endian,big=big):
                r,e=load(self.file("a.tif",[{}],z=2,count=2,endian=endian,big=big))
                self.assertEqual([(x[1],x[4],x[6]) for x in r],[(0,"mapped",0),(1,"mapped",1)])
                self.assertFalse(e)

    def test_default_or_explicit_absent_page(self):
        r,_=load(self.file("a.tif",[{"IFD":4}],t=2))
        self.assertEqual([x[4] for x in r],["absent_ifd","missing"])

    def test_explicit_overrun(self):
        r,e=load(self.file("a.tif",[{"PlaneCount":2}]))
        self.assertEqual(r[0][4], "mapped")
        self.assertIn("run exceeds logical dimensions",e[0])

    def test_official_uuid_and_cli_lookup(self):
        result = subprocess.run([sys.executable, BASE/"plane_docket.py", OFFICIAL, "--plane","0","0","1"],
                                capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        records = list(csv.DictReader(io.StringIO(result.stdout)))
        self.assertEqual(len(records),1)
        member = records[0]["file"]
        self.assertEqual(member,"tubhiswt_C1.ome.tif")
        reverse = subprocess.run([sys.executable, BASE/"plane_docket.py", OFFICIAL, "--page",member,"0"],
                                 capture_output=True,text=True)
        self.assertEqual(reverse.returncode,0,reverse.stderr)
        self.assertEqual(reverse.stdout,result.stdout)

    def test_missing_uuid_mismatch_and_uuid_scan(self):
        p=self.file("a.tif",[{"file":"b.tif","uuid":"urn:uuid:b"}])
        r,e=load(p)
        self.assertEqual(r[0][4],"missing")
        self.assertIn("b.tif",e[0])
        self.file("b.tif",[{}],uuid="urn:uuid:c")
        self.assertIn("mismatch",load(p)[1][0])
        self.file("b.tif",[{}],uuid="urn:uuid:b")
        p=self.file("a.tif",[{"uuid":"urn:uuid:b"}])
        self.assertEqual(load(p)[0][0][5],"b.tif")
        self.file("copy.tif",[{}],uuid="urn:uuid:b")
        self.assertIn("2 local matches",load(p)[1][0])

    def test_multisample_channel(self):
        p=self.tmp/"rgb.tif"
        write(p,metadata("XYCTZ",1,1,3,[{}],samples=3),1)
        r,e=load(p)
        self.assertEqual(r,[])
        self.assertIn("multi-sample",e[0])

    def test_truncated_input(self):
        p=self.file("a.tif",[{}])
        p.write_bytes(p.read_bytes()[:-7])
        with self.assertRaisesRegex(FormatError,"outside"):
            read_tiff(p)

    def test_skips_invalid_mapping_continues(self):
        r,e=load(self.file("a.tif",[{"FirstZ":"-1"},{"IFD":0}]))
        self.assertEqual(r[0][4],"mapped")
        self.assertIn("FirstZ",e[0])

    def test_two_images_share_page(self):
        p=self.tmp/"multi.tif"
        r1=ET.fromstring(metadata("XYZCT",1,1,1,[{"IFD":0}]))
        r2=ET.fromstring(metadata("XYZCT",1,1,1,[{"IFD":0}],image="Image:1"))
        r1.append(r2[0])
        write(p,ET.tostring(r1),1)
        records,e=load(p)
        self.assertFalse(e)
        self.assertEqual([(r[0],r[4]) for r in records],[("Image:0","page_conflict"),("Image:1","page_conflict")])

    def test_global_claim_limit_suppresses_csv(self):
        p = self.file("limit.tif", [{"IFD": 0}, {"IFD": 0, "PlaneCount": 500000}], z=500000)
        result = subprocess.run([sys.executable, BASE/"plane_docket.py", p, "--plane", "0", "0", "0"],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertIn("mapping claim limit", result.stderr)

    def test_local_bad_declaration_keeps_inspectable_rows(self):
        p = self.file("bad.tif", [{"FirstZ": "-1"}, {"IFD": 0}])
        result = subprocess.run([sys.executable, BASE/"plane_docket.py", p], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("FirstZ", result.stderr)
        self.assertEqual([r["status"] for r in csv.DictReader(io.StringIO(result.stdout))], ["mapped"])
