import hashlib
import json
import math
from collections import Counter, deque
from itertools import product
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

from route import edge, maze, tour
from threadletter import choose_seams

HERE = Path(__file__).parent


def run(*args):
    return subprocess.run([sys.executable, "-B", str(HERE/"threadletter.py"), *map(str,args)],
                          capture_output=True, text=True)


def brute(start, edges):
    # BFS in (current vertex, covered edge mask), independent optimal closed walk oracle.
    todo = deque([(start,0,0)])
    seen = {(start,0)}
    while todo:
        a, mask, length = todo.popleft()
        if mask == (1 << len(edges)) - 1 and a == start:
            return length
        for i, (b,c) in enumerate(edges):
            if a not in (b,c):
                continue
            state = (c if a == b else b, mask | 1 << i)
            if state not in seen:
                seen.add(state)
                todo.append((*state,length+1))


class Checks(unittest.TestCase):
    def test_tiny_oracle(self):
        for seed, density in product(range(8),[0,0.35,1]):
            cells = set(product(range(3),range(2)))
            start, edges = next(maze(cells,density,random.Random(seed)))
            path, _ = tour(start,edges)
            self.assertEqual(len(path)-1,brute(start,edges))
            self.assertEqual(path[0],path[-1])
            self.assertEqual(set(edges),{edge(a,b) for a,b in zip(path,path[1:])})

    def test_all_small_connected_graphs(self):
        cells = set(product(range(3), range(2)))
        pairs = [(a, b) for a in sorted(cells) for b in sorted(cells)
                 if a < b and abs(a[0]-b[0]) + abs(a[1]-b[1]) == 1]
        count = 0
        for mask in range(1, 1 << len(pairs)):
            edges = [e for i, e in enumerate(pairs) if mask & 1 << i]
            origin = edges[0][0]
            optimum = brute(origin, edges)
            if optimum is None:
                continue
            path, _ = tour(origin, edges)
            self.assertEqual(len(path)-1, optimum)
            count += 1
        self.assertEqual(count, 80)

    def test_fractional_singleton_score(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            font = base/"fixture.json"
            font.write_text('{"x":["#.#","...","#.#"],"z":["##","##"]}')
            for cycles, expected_down in [(0, 3.506), (1, 2.504)]:
                edition = base/str(cycles)
                result = run("xz", edition, "--font", font, "--subdivide", 1,
                             "--pitch", 0.501, "--cycles", cycles)
                self.assertEqual(result.returncode, 0, result.stderr)
                paths = ET.parse(edition/"plate.svg").findall(".//{*}path")
                ink = travel = 0.
                previous = None
                for path in paths:
                    pts = [tuple(map(float, pair.split()))
                           for pair in path.get("d")[1:].split(" L")]
                    if previous:
                        travel += math.dist(previous, pts[0])
                    ink += sum(math.dist(a,b) for a,b in zip(pts,pts[1:]))
                    previous = pts[-1]
                stats = json.loads(result.stdout)
                self.assertEqual(round(ink,3), expected_down)
                self.assertEqual(stats["pen_down_mm"], expected_down)
                self.assertEqual(stats["between_path_travel_mm"], round(travel,3))

    def test_seam_optimality(self):
        # Independent enumeration of every seam assignment on a chain with a dot.
        # The dot ends 0.125 mm east of its grid vertex at pitch 0.501.
        loops = [[(0,0),(0,1),(0,0)], [(1,3),(2,3),(2,2),(1,2),(1,3)],
                 [(4,1)], [(7,1),(6,1),(7,1)], [(9,3),(9,2),(9,3)]]
        def map_pt(p):
            return (round(7+p[0]*.501,3), round(7+p[1]*.501,3))
        def travel(chosen):
            dist = 0.
            for i,(a,b) in enumerate(zip(chosen,chosen[1:])):
                end = map_pt(a)
                if len(loops[i]) == 1:
                    end = (round(end[0] + .501/4, 3), end[1])
                dist += math.dist(end, map_pt(b))
            return dist
        best = min(map(travel,product(*[set(p) for p in loops])))
        strokes = [dict(vertices=p[:]) for p in loops]
        choose_seams(strokes,.501)
        self.assertAlmostEqual(travel([s["vertices"][0] for s in strokes]),best)
        for before,stroke in zip(loops,strokes):
            after = stroke["vertices"]
            self.assertEqual(Counter(zip(before,before[1:])),Counter(zip(after,after[1:])))
            self.assertEqual(after[0],after[-1])

    def test_edition_seam_comparison(self):
        recorded = json.loads((HERE/"evidence/seam-comparison.json").read_text())
        with tempfile.TemporaryDirectory() as tmp:
            for mode in ["original", "shortest"]:
                p = run("TIDE", Path(tmp)/mode, "--seed", 503, "--seams", mode)
                self.assertEqual(p.returncode, 0, p.stderr)
                self.assertEqual(json.loads(p.stdout), recorded[mode])
        self.assertLess(recorded["shortest"]["between_path_travel_mm"],
                        recorded["original"]["between_path_travel_mm"])
        self.assertEqual(recorded["shortest"]["pen_down_mm"], recorded["original"]["pen_down_mm"])

    def test_saved_edition(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)/"proof"
            proc = run("TIDE",target,"--font",HERE/"examples/tide/glyphs.json","--seed",503)
            self.assertEqual(proc.returncode,0,proc.stderr)
            for name in ["plate.svg","score.json","glyphs.json"]:
                self.assertEqual((target/name).read_bytes(),(HERE/"examples/tide"/name).read_bytes())
            score = json.loads((target/"score.json").read_text())
            svg = (target/"plate.svg").read_bytes()
            self.assertEqual(hashlib.sha256(svg).hexdigest(),score["svg_sha256"])
            paths = ET.fromstring(svg).findall(".//{*}path")
            self.assertEqual(len(paths),4)
            for s,svgpath in zip(score["strokes"],paths):
                pts = [tuple(p) for p in s["vertices"]]
                self.assertEqual(pts[0],pts[-1])
                self.assertEqual({tuple(map(tuple,e)) for e in s["edges"]},
                                 {edge(a,b) for a,b in zip(pts,pts[1:])})
                drawn = [tuple(map(float,v.split())) for v in svgpath.get("d")[1:].split(" L")]
                self.assertEqual(drawn,[(7+x*1.5,7+y*1.5) for x,y in pts])
            self.assertNotEqual(run("TIDE",target).returncode,0)

    def test_boundaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            custom = base/"custom.json"
            custom.write_text('{"!":["#.#"]}')
            proc = run("!",base/"good","--font",custom,"--subdivide",1)
            self.assertEqual(proc.returncode,0,proc.stderr)
            self.assertEqual(json.loads(proc.stdout)["algorithms"],{"singleton":2})
            for text,args in [("X",[]),(" ",[]),("!",["--pitch","nan"]),("!",["--cycles","1.1"])]:
                self.assertNotEqual(run(text,base/"bad","--font",custom,*args).returncode,0)
                self.assertFalse((base/"bad").exists())
            custom.write_text('{"!":["#.","#"]}')
            self.assertNotEqual(run("!",base/"bad","--font",custom).returncode,0)

if __name__ == "__main__":
    unittest.main(verbosity=2)
