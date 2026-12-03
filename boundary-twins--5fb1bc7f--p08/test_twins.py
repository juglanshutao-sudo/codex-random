"""Regression and adversarial geometries for the public CLI and 3-D pipeline."""
import argparse
import copy
import csv
import io
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET

from audit import audit, load_xml
from geometry import Overlay
from twins import csv_report
from scripts.make_variant import variant

HERE = Path(__file__).resolve().parent
EX = HERE/"examples/rp1810-02.geometry.gbxml"


def ring(parent, points):
    loop = ET.SubElement(parent,"PolyLoop")
    for xyz in points:
        point = ET.SubElement(loop,"CartesianPoint")
        for n in xyz:
            ET.SubElement(point,"Coordinate").text = str(n)
    return loop


def box(room, lo, hi, split=False):
    a,b,c = lo
    x,y,z = hi
    A,B,C,D = (a,b,c),(x,b,c),(x,y,c),(a,y,c)
    E,F,G,H = (a,b,z),(x,b,z),(x,y,z),(a,y,z)
    polygons = [[A,B,C,D],[H,G,F,E],[A,E,F,B],[D,C,G,H],[A,D,H,E]]
    if split:
        m = (b+y)/2
        polygons.extend([[B,(x,m,c),(x,m,z),F],[(x,m,c),C,G,(x,m,z)]])
    else:
        polygons.append([B,F,G,C])
    for polygon in polygons:
        ring(room, polygon)


def scene(specs, polygon, declared):
    root = ET.Element("gbXML",lengthUnit="Meters")
    campus = ET.SubElement(root,"Campus")
    building = ET.SubElement(campus,"Building")
    for name,lo,hi,split in specs:
        space = ET.SubElement(building,"Space",id=name)
        box(ET.SubElement(ET.SubElement(space,"ShellGeometry"),"ClosedShell"),lo,hi,split)
    face = ET.SubElement(campus,"Surface",id="wall",surfaceType="Air")
    for name in declared:
        ET.SubElement(face,"AdjacentSpaceId",spaceIdRef=name)
    ring(ET.SubElement(face,"PlanarGeometry"),polygon)
    return root


WALL = [(1,0,0),(1,2,0),(1,2,2),(1,0,2)]
A = ("A",(0,0,0),(1,2,2),False)
B = ("B",(1,0,0),(2,2,2),False)


def run(root, **settings):
    defaults = dict(plane_m=.001,angle_deg=.1,area_m2=.000001,shell_default="auto")
    geos = Overlay()
    try:
        return audit(ET.tostring(root), argparse.Namespace(**(defaults|settings)), geos)
    finally:
        geos.close()


class Check(unittest.TestCase):
    def test_official_gross_and_net(self):
        report = run(load_xml(EX.read_bytes()))
        self.assertEqual((len(report["spaces"]),len(report["surfaces"])),(2,13))
        r = next(r for r in report["surfaces"] if r["surface"]=="aim0194")
        self.assertEqual(r["status"],"matched_interior")
        self.assertAlmostEqual(r["common_m2"],9.290304)
        for extent in r["rooms"].values():
            self.assertAlmostEqual(extent["shell_m2"],84.00006*.3048**2,places=5)
        self.assertEqual(report["summary"]["invalid_declaration"],2)

    def test_tiled_faces_union_and_opposite_sides(self):
        root = scene([A[:3]+(True,), B], WALL,["A","B"])
        r = run(root)["surfaces"][0]
        self.assertEqual(r["status"],"matched_interior")
        self.assertEqual(len(r["rooms"]["A"]["matching_faces"]),2)
        self.assertAlmostEqual(r["common_m2"],4)

    def test_edge_only_and_disjoint(self):
        c = ("C",(1,2,0),(2,3,2),False)
        d = ("D",(1,4,0),(2,6,2),False)
        r = run(scene([A,c,d],WALL,["A"]))["surfaces"][0]
        self.assertEqual((r["geometry_rooms"],r["status"]),(["A"],"matched_single"))

    def test_partial_common_area(self):
        b = ("B",(1,0,0),(2,1.2,2),False)
        r = run(scene([A,b],WALL,["A","B"]))["surfaces"][0]
        self.assertEqual(r["status"],"partial")
        self.assertAlmostEqual(r["common_residual_m2"],1.6)

    def test_same_side_and_third_room(self):
        r = run(scene([A,("C",*A[1:])],WALL,["A","C"]))["surfaces"][0]
        self.assertIn("same_side",r["flags"])
        self.assertEqual(r["status"],"ambiguous")
        r = run(scene([A,B,("C",*B[1:])],WALL,["A","B"]))["surfaces"][0]
        self.assertIn("multiple_rooms",r["flags"])

    def test_missing_room_geometry_preserves_declarations(self):
        root = scene([A,B],WALL,["A","B"])
        space = root.find(".//Space[@id='B']")
        space.remove(space.find("ShellGeometry"))
        r = run(root)["surfaces"][0]
        self.assertEqual((r["status"],r["declared"]),("unverified",["A","B"]))

    def test_tolerance_when_parallel_plane_offset(self):
        b = ("B",(1.0015,0,0),(2,2,2),False)
        root = scene([A,b],WALL,["A","B"])
        self.assertEqual(run(root)["surfaces"][0]["status"],"unsupported_neighbor")
        self.assertEqual(run(root,plane_m=.002)["surfaces"][0]["status"],"matched_interior")

    def test_rotation_large_origin_reversed_winding_and_units(self):
        root = scene([A,B],WALL,["A","B"])
        root.set("lengthUnit","Millimeters")
        for loop in root.iter("PolyLoop"):
            loop[:] = list(reversed(loop[:]))
            for point in loop:
                coords = list(point)
                x,y,z = [float(c.text) for c in coords]
                v = (x*math.cos(.51)-y*math.sin(.51),x*math.sin(.51)+y*math.cos(.51),z)
                q = (v[0],v[1]*math.cos(.31)-v[2]*math.sin(.31),v[1]*math.sin(.31)+v[2]*math.cos(.31))
                for c,n in zip(coords,q):
                    c.text = str((n+100_000)*1000)
        r = run(root)["surfaces"][0]
        self.assertEqual(r["status"],"matched_interior")
        self.assertAlmostEqual(r["common_m2"],4,places=7)

    def test_concave_target(self):
        pts = [(1,0,0),(1,2,0),(1,2,1),(1,1,1),(1,1,2),(1,0,2)]
        r = run(scene([A,B],pts,["A","B"]))["surfaces"][0]
        self.assertEqual(r["status"],"matched_interior")
        self.assertEqual(r["common_m2"],3)

    def test_invalid_surface_and_bad_space(self):
        root = scene([A,B],[(1,0,0),(1,1,0),(1,2,0)],["A","B"])
        self.assertEqual(run(root)["surfaces"][0]["status"],"invalid_surface")
        root = scene([A],WALL,["Z"])
        self.assertIn("unknown_space_id",run(root)["surfaces"][0]["flags"])

    def test_duplicate_room_coverage_is_union(self):
        root = scene([A],WALL,["A"])
        shell = root.find(".//ClosedShell")
        shell.append(copy.deepcopy(shell[-1]))
        r = run(root)["surfaces"][0]
        self.assertEqual(r["rooms"]["A"]["covered_m2"],4)
        self.assertEqual(r["status"],"unverified")

    def test_nested_units_and_unsupported_ring(self):
        root = scene([A,B],WALL,["A","B"])
        planar = root.find(".//Surface/PlanarGeometry")
        planar.set("unit","Centimeters")
        for c in planar.iter("Coordinate"):
            c.text = str(float(c.text)*100)
        self.assertEqual(run(root)["surfaces"][0]["common_m2"],4)
        planar.append(copy.deepcopy(planar[0]))
        self.assertEqual(run(root)["surfaces"][0]["status"],"invalid_surface")

    def test_dangling_and_wrong_room_boundary_refs(self):
        root = load_xml(EX.read_bytes())
        first = root.find(".//Space/SpaceBoundary")
        first.set("surfaceIdRef","does-not-exist")
        kinds = {d[1] for d in run(root)["diagnostics"]}
        self.assertTrue({"unknown_surface_id","boundary_ref_conflict"} <= kinds)

    def test_common_residual_with_aligned_and_opposite_gaps(self):
        target = [(1,0,0),(1,1,0),(1,1,1),(1,0,1)]
        left = ("L",(0,0,0),(1,.994,1),False)
        for low,high,status,remainder in ((.006,1,"partial",.012),(0,.994,"matched_interior",.006)):
            with self.subTest(low=low):
                right = ("R",(1,low,0),(2,high,1),False)
                result = run(scene([left,right],target,["L","R"]),area_m2=.01)["surfaces"][0]
                self.assertAlmostEqual(result["common_residual_m2"],remainder)
                self.assertEqual(result["status"],status)

    def test_csv_unknown_declaration_keeps_empty_measures(self):
        root = load_xml(EX.read_bytes())
        wall = root.find(".//Surface[@id='aim0194']")
        wall.findall("AdjacentSpaceId")[1].set("spaceIdRef","ROOM-404")
        rows = {r["room"]:r for r in csv.DictReader(io.StringIO(csv_report(run(root))))
                if r["surface"]=="aim0194"}
        self.assertEqual(set(rows),{"ROOM-404","aim0030","aim0090"})
        self.assertEqual(rows["ROOM-404"]["covered_m2"],"")
        self.assertEqual(rows["ROOM-404"]["source"],"unknown_space_id")

    def test_official_variants_and_cli_round_trip(self):
        with tempfile.TemporaryDirectory(prefix="boundary-twins-test-") as tmp:
            tmp = Path(tmp)
            edited, report, table = tmp/"fault.gbxml",tmp/"report.json",tmp/"rows.csv"
            variant(EX,edited,"both")
            cmd = [sys.executable,str(HERE/"twins.py")]
            proc = subprocess.run(cmd+["scan",str(edited),"--json",str(report),"--csv",str(table),"--fail-on-issues"],
                                  capture_output=True,text=True)
            self.assertEqual(proc.returncode,1,proc.stderr)
            result = json.loads(report.read_text())
            rows = {r["surface"]:r["status"] for r in result["surfaces"]}
            self.assertEqual(rows["aim0194"],"missing_neighbor")
            self.assertEqual(rows["aim0138"],"wrong_neighbor")
            self.assertEqual(len(list(csv.DictReader(io.StringIO(table.read_text())))),15)
            shown = subprocess.run(cmd+["show",str(report),"--surface","aim0194"],capture_output=True,text=True)
            self.assertEqual(shown.returncode,0,shown.stderr)
            self.assertIn("9.290304",shown.stdout)
            edited.write_text("<gbXML>")
            bad = subprocess.run(cmd+["scan",str(edited)],capture_output=True,text=True)
            self.assertEqual(bad.returncode,2)
            self.assertNotIn("Traceback",bad.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
