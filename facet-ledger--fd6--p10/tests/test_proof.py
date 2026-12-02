import csv
import json
import random
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from math import sqrt
from pathlib import Path

from drawing import sheet
from facet import compare, proof, verify
from geometry import audit, blank, clip, unit, area
from model import build

ROOT = Path(__file__).resolve().parents[1]


def tier(side="crown", angle=0, indices=None, **setting):
    return dict(name="Tier",side=side,angle_deg=angle,indices=indices or [0],**setting)


def design(*tiers):
    return dict(title="Test",blank_mm=[2,2,2],gear=8,tiers=list(tiers))


class Proof(unittest.TestCase):
    def test_corner_against_simplex(self):
        mesh, planes = blank([1,1,1])
        n = unit((1,1,1))
        for cut in (0.05,0.3,0.6,0.99):
            d = (1.5-cut)/sqrt(3)
            m, e = clip(mesh,planes,"tip",n,d)
            rec = audit(m,dict(planes,tip=(n,d)),1)
            self.assertEqual((e,rec["euler"]),("cuts",2))
            self.assertAlmostEqual(rec["volume"],1-cut**3/6,places=13)
            self.assertAlmostEqual(area(m["tip"]),sqrt(3)*cut**2/2,places=13)

    def test_canonical_axes_and_reference_depth(self):
        r = build(design(tier(depth_mm=0.5),tier("crown",90,[2],offset_mm=.5),
                         tier("pavilion",90,[2],offset_mm=.5),tier("pavilion",0,depth_mm=.5)))
        self.assertEqual([s["normal"] for s in r["steps"]],[(0,0,1),(1,0,0),(-1,0,0),(0,0,-1)])
        self.assertEqual(r["spans_mm"],[1,2,1])
        self.assertAlmostEqual(r["final_volume_mm3"],2)

    def test_noop_events_and_empty(self):
        r = build(design(tier(offset_mm=1.2),tier(offset_mm=1),tier(angle=45,offset_mm=sqrt(2)),
                         tier(offset_mm=.5),tier(offset_mm=.5),tier(offset_mm=.4),
                         tier(offset_mm=-1),tier(offset_mm=0)))
        self.assertEqual([s["event"] for s in r["steps"]],
                         ["misses","duplicate","grazes","cuts","duplicate","cuts","empties","already_empty"])
        self.assertEqual(r["steps"][5]["erased"],["F004"])
        self.assertEqual(r["final_volume_mm3"],0)
        self.assertEqual(r["facets"],{})
        self.assertIn("Empty solid",sheet(r))

    def test_degenerate_plane_through_edges(self):
        r = build(design(tier("crown",90,[1],offset_mm=0)))
        self.assertAlmostEqual(r["final_volume_mm3"],4)
        self.assertEqual(r["steps"][0]["vertices"],6)
        duplicates = build(design(tier(offset_mm=1-1e-10)))
        self.assertEqual(duplicates["steps"][0]["event"],"duplicate")

    def test_measurement_witnesses_and_octant_symmetry(self):
        r = build(json.loads((ROOT/"examples/undercut.json").read_text()))
        final = r["steps"][-1]["meetpoints"]
        for p in final:
            self.assertGreaterEqual(len(p["faces"]),3)
            for label in p["faces"]:
                f = r["facets"][label]
                self.assertAlmostEqual(sum(u*v for u,v in zip(f["normal"],p["xyz_mm"])),f["offset_mm"],places=10)
        self.assertLess(max(r["facets"][f"F{k:03}"]["area_mm2"] for k in range(17,25))-
                        min(r["facets"][f"F{k:03}"]["area_mm2"] for k in range(17,25)),1e-11)
        result = compare(ROOT/"examples/undercut.json",ROOT/"examples/overcut.json")
        self.assertEqual(result["first_changed_plane_step"],25)
        self.assertEqual(result["step_labels_only_on_left"],[f"F{i:03}" for i in range(17,25)])

    def test_scale_covariance(self):
        obj = json.loads((ROOT/"examples/undercut.json").read_text())
        a = build(obj)
        for s in (0.002,1000):
            b = dict(obj,blank_mm=[v*s for v in obj["blank_mm"]],
                     tiers=[dict(t,offset_mm=t["offset_mm"]*s) for t in obj["tiers"]])
            c = build(b)
            self.assertEqual(a["facets"].keys(),c["facets"].keys())
            self.assertAlmostEqual(a["final_volume_mm3"],c["final_volume_mm3"]/s**3)

    def test_many_planes(self):
        rng = random.Random(730)
        cuts = [tier(rng.choice(["crown","pavilion"]),rng.randrange(91),[rng.randrange(8)],
                     offset_mm=rng.uniform(.45,1.1)) for _ in range(45)]
        r = build(design(*cuts))
        for row in r["steps"]:
            self.assertEqual(row["euler"],2)
            self.assertLessEqual(row["max_violation_mm"],4*r["tolerance_mm"])
            self.assertGreaterEqual(row["removed_mm3"],-1e-13)

    def test_print_projection_visible_faces(self):
        r = build(design(tier("pavilion",90,[2],offset_mm=.5),tier(offset_mm=.5)))
        xml = ET.fromstring(sheet(r))
        tags = [p.attrib["data-face"] for p in xml.iter("{http://www.w3.org/2000/svg}polygon")]
        self.assertEqual(tags,["F002","rough-Z","rough-Y"])

    def test_reopen_and_detect_altered_trace(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"new"
            proof(ROOT/"examples/undercut.json",out)
            verify(out)
            self.assertGreater(len(list(csv.reader((out/"meets.csv").read_text().splitlines()))),25)
            with self.assertRaisesRegex(ValueError,"already exists"):
                proof(ROOT/"examples/undercut.json",out)
            (out/"meets.csv").write_bytes(b"broken")
            with self.assertRaisesRegex(ValueError,"meets.csv"):
                verify(out)

    def test_invalid_design_cli_is_distinct_from_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            inp, dest=base/"bad.json",base/"output"
            inp.write_text(json.dumps(design(tier(indices=[8],offset_mm=.5))))
            proc=subprocess.run([sys.executable,str(ROOT/"facet.py"),"proof",str(inp),str(dest)],capture_output=True)
            self.assertEqual(proc.returncode,2)
            self.assertFalse(dest.exists())
            self.assertIn(b"index",proc.stderr)
            for invalid in [design(tier(depth_mm=2,offset_mm=0)),design(tier(angle=True,depth_mm=1)),
                            design(tier(offset_mm=float("nan")))]:
                with self.assertRaises(ValueError):
                    build(invalid)


if __name__ == "__main__":
    unittest.main()
