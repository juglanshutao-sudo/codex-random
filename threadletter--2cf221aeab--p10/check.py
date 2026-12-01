import hashlib
import json
from collections import deque
from itertools import product
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

from route import edge, maze, tour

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
