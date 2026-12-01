"""Geometry and topology checks, including tests against exported coordinates."""
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

from knot_margin import EDGES, Maze, Sheet, document, publish_edition

NS = {"s":"http://www.w3.org/2000/svg"}
HERE = Path(__file__).parent


def parse_wall_segments(svg):
    data = svg.find("s:g[@id='walls']/s:path", NS).get("d")
    return [((float(a),float(b)),(float(c),float(d)))
            for a,b,c,d in re.findall(r"M([.\d]+),([.\d]+)L([.\d]+),([.\d]+)", data)]


def distance_to_segment(p, a, b):
    dx,dy = b[0]-a[0], b[1]-a[1]
    t = max(0, min(1, ((p[0]-a[0])*dx + (p[1]-a[1])*dy)/(dx*dx+dy*dy)))
    return math.hypot(p[0]-a[0]-t*dx, p[1]-a[1]-t*dy)


def turns(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])


def segment_gap(a,b,c,d):
    if turns(a,b,c)*turns(a,b,d)<0 and turns(c,d,a)*turns(c,d,b)<0:
        return 0
    return min(distance_to_segment(a,c,d), distance_to_segment(b,c,d),
               distance_to_segment(c,a,b), distance_to_segment(d,a,b))


class BorderTests(unittest.TestCase):
    def test_tree_for_multiple_editions(self):
        for direction in ("cw","ccw"):
            for edge in EDGES:
                for seed in ("linden","map","/&<","38"):
                    s = Sheet(118, 80, 5, 12, 3, .45, direction, edge)
                    m = Maze(s,seed)
                    visited = {m.start}
                    fringe = [m.start]
                    while fringe:
                        current = fringe.pop()
                        for other in m.passages[current] - visited:
                            visited.add(other)
                            fringe.append(other)
                    self.assertEqual(len(visited),s.period*s.lanes)
                    self.assertEqual(sum(map(len,m.passages.values())), 2*(len(visited)-1))
                    route = m.solve()
                    self.assertEqual(len(set(route)),len(route))
                    self.assertEqual({u for u,_ in route},set(range(s.period)))
                    self.assertTrue(all(b in m.passages[a] for a,b in zip(route,route[1:])))

    def test_known_corners(self):
        cw = Sheet(110,90,5,12,3)
        ccw = Sheet(110,90,5,12,3,direction="ccw")
        a,b = cw.divisions
        for s in (cw,ccw):
            sign = 1 if s.direction=="cw" else -1
            for u,expected in ((0,(9,9)),(a,(101,9)),(a+b,(101,81)),(2*a+b,(9,81)),(s.period,(9,9))):
                self.assertEqual(s.point(sign*u,1),expected)
            self.assertEqual(s.point(-.5,1), s.point(s.period-.5,1))

    def test_actual_path_clearance_and_winding(self):
        # Use exported SVG only. A wall/route intersection or a shortcut through
        # a miter fails even when the underlying graph still solves.
        for direction in ("cw","ccw"):
            for edge in EDGES:
                s = Sheet(112,78,5,12,3,.5,direction,edge)
                svg = ET.fromstring(document(Maze(s,"ribbon"),"proof"))
                walls = parse_wall_segments(svg)
                self.assertEqual(len(walls),len({tuple(sorted(pair)) for pair in walls}))
                trace = svg.find("s:polyline",NS)
                points = [tuple(map(float,p.split(","))) for p in trace.get("points").split()]
                needed = (float(trace.get("stroke-width"))+s.weight)/2
                winding = 0
                for a,b in zip(points,points[1:]):
                    ax,ay = a[0]-s.width/2, a[1]-s.height/2
                    bx,by = b[0]-s.width/2, b[1]-s.height/2
                    winding += math.atan2(ax*by-ay*bx,ax*bx+ay*by)
                    for c,d in walls:
                        if (max(a[0],b[0])+needed < min(c[0],d[0]) or
                            max(c[0],d[0])+needed < min(a[0],b[0]) or
                            max(a[1],b[1])+needed < min(c[1],d[1]) or
                            max(c[1],d[1])+needed < min(a[1],b[1])):
                            continue
                        self.assertGreater(segment_gap(a,b,c,d),needed)
                self.assertGreater((1 if direction=="cw" else -1)*winding, 1.8*math.pi)
                # The first and last points lie on the two specified boundaries.
                axis = 1 if edge in ("top","bottom") else 0
                far = edge in ("right","bottom")
                extent = (s.width,s.height)[axis]
                for p,depth in ((points[0],s.inset),(points[-1],s.inset+s.band)):
                    self.assertAlmostEqual(p[axis],extent-depth if far else depth)
                # Count openings by merging all collinear facade segments.
                for depth in (s.inset,s.inset+s.band):
                    holes = []
                    for i,side in enumerate(EDGES):
                        fixed = 1 if i in (0,2) else 0
                        along = 1-fixed
                        ends=(s.width,s.height)
                        v = ends[fixed]-depth if i in (1,2) else depth
                        ranges = sorted(tuple(sorted((p[along],q[along]))) for p,q in walls
                                        if p[fixed]==q[fixed]==v)
                        cursor=depth
                        for left,right in ranges:
                            if left-cursor > .001:
                                holes.append(side)
                            cursor=right
                        if ends[along]-depth-cursor>.001:
                            holes.append(side)
                    self.assertEqual(holes,[edge])

    def test_layers_reproducible_with_xml_seed(self):
        s=Sheet(148,210)
        m=Maze(s,"Oak & <leaf>")
        layers=[ET.fromstring(document(m,k)) for k in ("border","overlay","proof")]
        border,overlay,proof=layers
        for svg in layers:
            self.assertEqual(svg.get("viewBox"),"0 0 148 210")
            self.assertEqual((svg.get("width"),svg.get("height")),("148mm","210mm"))
            self.assertIn("Oak & <leaf>",svg.find("s:desc",NS).text)
        self.assertEqual(parse_wall_segments(border),parse_wall_segments(proof))
        self.assertEqual(overlay.find("s:polyline",NS).get("points"),proof.find("s:polyline",NS).get("points"))
        self.assertIsNone(border.find("s:polyline",NS))
        self.assertIsNone(overlay.find("s:g",NS))
        self.assertEqual(document(m,"border"),document(Maze(s,"Oak & <leaf>"),"border"))
        self.assertNotEqual(document(m,"border"),document(Maze(s,"other"),"border"))

    def test_existing_edition_is_never_partially_replaced(self):
        with tempfile.TemporaryDirectory() as temp:
            out=Path(temp)/"edited"
            out.mkdir()
            marker=out/"border.svg"
            marker.write_text("Artist's marked-up proof")
            (out/"overlay.svg").mkdir()
            run=subprocess.run([sys.executable,str(HERE/"knot_margin.py"),str(out)],capture_output=True)
            self.assertEqual(run.returncode,2,run.stderr)
            self.assertEqual(marker.read_text(),"Artist's marked-up proof")
            self.assertTrue((out/"overlay.svg").is_dir())
            self.assertEqual(set(p.name for p in Path(temp).iterdir()),{"edited"})
            self.assertFalse((out/"proof.svg").exists())

    def test_editable_recipe_round_trip_and_override(self):
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp)
            def make(name,*args):
                return subprocess.run([sys.executable,str(HERE/"knot_margin.py"),str(base/name),*args],capture_output=True)
            run=make("initial","--page","170x110","--edge","left","--lanes","3","--band","13.5",
                     "--direction","ccw","--seed","dock")
            self.assertEqual(run.returncode,0,run.stderr)
            recipe=base/"initial/edition.json"
            run=make("copy","--recipe",str(recipe))
            self.assertEqual(run.returncode,0,run.stderr)
            for original in recipe.parent.iterdir():
                self.assertEqual(original.read_bytes(),(base/"copy"/original.name).read_bytes())
            edited=json.loads(recipe.read_text())
            edited["edge"]="bottom"
            custom=base/"custom.json"
            custom.write_text(json.dumps(edited))
            run=make("variation","--recipe",str(custom),"--seed","new")
            self.assertEqual(run.returncode,0,run.stderr)
            new=json.loads((base/"variation/edition.json").read_text())
            self.assertEqual(new,{**edited,"seed":"new"})
            self.assertNotEqual((base/"initial/border.svg").read_bytes(),(base/"variation/border.svg").read_bytes())
            for data in ([],{**edited,"format":"bad"},{**edited,"lanes":True},{**edited,"band":"4"},
                         {**edited,"foo":1}, {**edited,"inset":-1}):
                custom.write_text(json.dumps(data))
                self.assertEqual(make("invalid","--recipe",str(custom)).returncode,2)
                self.assertFalse((base/"invalid").exists())

    def test_staging_failure_and_concurrent_exports(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            target=root/"edition"
            original=Path.write_bytes
            def fail_after_one(path,data):
                if path.name=="overlay.svg":
                    raise OSError("simulated write failure")
                return original(path,data)
            with patch.object(Path,"write_bytes",fail_after_one):
                with self.assertRaisesRegex(OSError,"simulated write failure"):
                    publish_edition(target,{"border.svg":b"border","overlay.svg":b"trace"})
            self.assertEqual(list(root.iterdir()),[])
            writers=[subprocess.Popen([sys.executable,str(HERE/"knot_margin.py"),str(target),"--seed",seed],
                                      stdout=subprocess.PIPE,stderr=subprocess.PIPE) for seed in ("one","two")]
            for proc in writers:
                proc.communicate(timeout=15)
            self.assertEqual(sorted(p.returncode for p in writers),[0,2])
            recipe=json.loads((target/"edition.json").read_text())
            winner=Maze(Sheet(148,210),recipe["seed"])
            for layer in ("border","overlay","proof"):
                self.assertEqual((target/(layer+".svg")).read_bytes(),document(winner,layer))
            self.assertEqual(list(root.iterdir()),[target])

    def test_cli_rejects_unprintable_or_malformed_input(self):
        with tempfile.TemporaryDirectory() as temp:
            out=Path(temp)/"new"
            for flags in (["--page","a0"],["--inset","nan"],["--lanes","16"],["--page","50x40"],
                          ["--band","-1"],["--weight","inf"],["--seed","bad\x01xml"]):
                run=subprocess.run([sys.executable,str(HERE/"knot_margin.py"),str(out),*flags],capture_output=True)
                self.assertEqual(run.returncode,2,run.stderr)
                self.assertFalse(out.exists())
            run=subprocess.run([sys.executable,str(HERE/"knot_margin.py"),str(out),"--page","letter"],
                               capture_output=True)
            self.assertEqual(run.returncode,0,run.stderr)
            self.assertEqual({p.name for p in out.iterdir()},{"border.svg","overlay.svg","proof.svg","edition.json","calibration.svg"})
            self.assertEqual(ET.parse(out/"proof.svg").getroot().get("width"),"215.9mm")


if __name__=="__main__":
    unittest.main(verbosity=2)
