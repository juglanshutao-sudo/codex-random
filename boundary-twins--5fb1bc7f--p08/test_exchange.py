"""Independently derived intersection areas for replicated analytical surfaces."""
import copy
import csv
import io
import json
from pathlib import Path
import tempfile
import unittest
from xml.etree import ElementTree as ET

from audit import load_xml
from scripts.make_variant import variant
from test_twins import A, B, EX, WALL, ring, run, scene
from twins import csv_report


class Reuse(unittest.TestCase):
    def test_official_variants(self):
        unit_wall = (10 * .3048)**2
        with tempfile.TemporaryDirectory(prefix="boundary-twins-reuse-") as tmp:
            for mode,area,raw,relation in (("duplicate",1,2,"full"),("partial",.5,1.5,"partial"),("seam",0,1,None)):
                with self.subTest(mode=mode):
                    src = Path(tmp)/f"{mode}.gbxml"
                    variant(EX,src,mode)
                    report = run(load_xml(src.read_bytes()))
                    area_report = report["exchange_area"]
                    self.assertAlmostEqual(area_report["raw_m2"],raw*unit_wall)
                    self.assertAlmostEqual(area_report["unique_m2"],unit_wall)
                    self.assertAlmostEqual(area_report["repeated_m2"],area*unit_wall)
                    if relation:
                        pair, = report["exchange_overlaps"]
                        self.assertEqual(pair["surfaces"],["aim0194","aim0194-copy"])
                        self.assertEqual(pair["rooms"],["aim0030","aim0090"])
                        self.assertEqual(pair["kind"],relation)
                        self.assertAlmostEqual(pair["repeated_m2"],area*unit_wall)
                        records = [r for r in csv.DictReader(io.StringIO(csv_report(report))) if r["surface"]=="aim0194-copy"]
                        self.assertEqual(len(records),2)
                        self.assertEqual(json.loads(records[0]["exchange_overlaps"]),[pair])
                    else:
                        self.assertEqual(report["exchange_overlaps"],[])

    def test_third_copy_not_three_excess_areas(self):
        root = scene([A,B],WALL,["A","B"])
        for name in ("copy","third"):
            extra = copy.deepcopy(root.find(".//Surface"))
            extra.set("id",name)
            root.find("Campus").append(extra)
        report = run(root)
        totals = report["exchange_area"]
        self.assertEqual((totals["pair_count"],totals["raw_m2"],totals["repeated_m2"],totals["unique_m2"]),(3,12,8,4))

    def test_only_overlap_outside_supported_rooms(self):
        # Two L polylines overlap in the strip z=2..3 above both 2-m-high
        # rooms. Inside the rooms, the analytical patches meet at y=1.
        left = [(1,0,0),(1,1,0),(1,1,2),(1,2,2),(1,2,3),(1,0,3)]
        right = [(1,1,0),(1,2,0),(1,2,3),(1,0,3),(1,0,2),(1,1,2)]
        root = scene([A,B],left,["A","B"])
        extra = copy.deepcopy(root.find(".//Surface"))
        extra.set("id","outside")
        planar = extra.find("PlanarGeometry")
        planar.remove(planar[0])
        ring(planar,right)
        root.find("Campus").append(extra)
        report = run(root)
        self.assertEqual(report["exchange_overlaps"],[])
        self.assertEqual(report["exchange_area"]["unique_m2"],4)

    def test_bad_declaration_retains_both_flags(self):
        root = scene([A,B],WALL,["A","B"])
        extra = copy.deepcopy(root.find(".//Surface"))
        extra.set("id","fault")
        extra.remove(extra.find("AdjacentSpaceId"))
        root.find("Campus").append(extra)
        report = run(root)
        extra_result = next(r for r in report["surfaces"] if r["surface"]=="fault")
        self.assertEqual(extra_result["status"],"missing_neighbor")
        self.assertIn("exchange_overlap",extra_result["flags"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
