"""Exercise public commands and cross-check the drawing with Fox arc colors."""
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import xml.etree.ElementTree as ET

from conway import fraction, move, reduced, representative, untangle
from drawing import draw, STATIONS, ROPE, INK

HERE = Path(__file__).resolve().parent


def cli(*args):
    return subprocess.run([sys.executable, str(HERE / "stage.py"), *map(str, args)],
                          capture_output=True, text=True)


class AlgebraAndDiagram(unittest.TestCase):
    def test_forward_from_grid(self):
        for p in range(-35,36):
            for q in range(0,30):
                if p == q == 0:
                    continue
                v = reduced(p,q)
                for c in untangle(v):
                    v = move(v,c)
                self.assertEqual(v,(0,1))

    def test_representatives(self):
        for p in range(-22,23):
            for q in range(0,13):
                if p == q == 0:
                    continue
                v = (0,1)
                target = reduced(p,q)
                for c in representative(target):
                    v = reduced(v[0]-v[1],v[1]) if c == "BACKSWAP" else move(v,c)
                self.assertEqual(v,target)

    def test_projection_crossings_and_coloring(self):
        # Recover the boundary fraction independently from recorded over/under
        # events. On an undercrossing incoming + outgoing = twice the overcolor.
        for n in range(9):
            for cs in product(["SWAP","ROTATE"],repeat=n):
                d = draw(cs)
                colors = {"A":0,"D":0,"B":1,"C":1}
                for x in d.crossings:
                    colors[x.under] = 2*colors[x.over] - colors[x.under]
                    # Geometric underpass really splits around the crossing.
                    center = x.at
                    near = [pt for s in d.strands for pt in (s.points[0],s.points[-1])
                            if .62 < ((pt[0]-center[0])**2+(pt[1]-center[1])**2)**.5 < .65]
                    self.assertEqual(len(near),2)
                a,b,_,c = [colors[d.holders[s]] for s in STATIONS]
                v=(0,1)
                for cmd in cs:
                    v=move(v,cmd)
                self.assertEqual(reduced(b-a,a-c),v)

    def test_canonical_projection_preserves_people_and_ropes(self):
        permutations, signs = set(), set()
        for length in range(9):
            for commands in product(["SWAP", "ROTATE"], repeat=length):
                original = draw(commands)
                value = (0, 1)
                for command in commands:
                    value = move(value, command)
                ref = draw(representative(value))
                ref.match_holders(original.holders)
                self.assertEqual(ref.holders, original.holders)
                permutations.add(tuple(ref.holders[s] for s in STATIONS))
                signs.add(0 if not value[0] else 1 if value[0]>0 else -1)
                for station, point in zip(STATIONS, [(0,0), (ref.width,0),
                                          (ref.width,ref.height), (0,ref.height)]):
                    touching = [s.rope for s in ref.strands if point in (s.points[0],s.points[-1])]
                    self.assertEqual(touching, [ROPE[original.holders[station]]])
                xml = ET.fromstring(ref.svg())
                circles = xml.findall("{*}circle")
                self.assertEqual([node.get("fill") for node in circles],
                                 [INK[ROPE[original.holders[s]]] for s in STATIONS])
        self.assertEqual(len(permutations),24)
        self.assertEqual(signs,{-1,0,1})

    def test_physical_half_turn(self):
        self.assertEqual(draw(["ROTATE"]*2).holders,dict(zip(STATIONS,"CBAD")))
        self.assertEqual(draw(["ROTATE"]*4).svg(),draw([]).svg())
        curl = draw(["ROTATE","SWAP"]).crossings[0]
        self.assertEqual((curl.over, curl.under), ("C", "B"))


class BlackBox(unittest.TestCase):
    def test_demo(self):
        with TemporaryDirectory() as tmp:
            folder=Path(tmp)
            run=cli("replay","SSRSRSS","--json",folder/"log","--svg",folder/"raw","--sheet",folder/"sheet")
            self.assertEqual(run.returncode,0,run.stderr)
            record=json.loads((folder/"log").read_text())
            self.assertEqual([r["fraction"] for r in record["trace"]],
                             [[0,1],[1,1],[2,1],[-1,2],[1,2],[-2,1],[-1,1],[0,1]])
            self.assertEqual(len(ET.parse(folder/"raw").findall("{*}polyline")),17)
            self.assertIn("本次原始投影 · 5 处交叉",(folder/"sheet").read_text())
            self.assertIn("连分数标准代表 · 0 处交叉",(folder/"sheet").read_text())
            self.assertEqual(cli("check",folder/"log").returncode,0)
            record["trace"][1]["crossing"]["over"]="C"
            (folder/"log").write_text(json.dumps(record))
            self.assertEqual(cli("check",folder/"log").returncode,2)

    def test_blind_variants(self):
        with TemporaryDirectory() as tmp:
            card=Path(tmp)/"card.html"
            model = Path(tmp)/"canonical.svg"
            run=cli("solve","1/2","--card",card,"--model",model)
            self.assertEqual(len(ET.parse(model).findall("{*}polyline")),8)
            self.assertEqual(run.returncode,0,run.stderr)
            self.assertEqual([line.split()[1] for line in run.stdout.splitlines()[1:-1]],["ROTATE","SWAP","SWAP"])
            content = card.read_text()
            self.assertNotIn("SSRS",content)
            self.assertIn("站在南侧",content)
            self.assertIn("从上方俯视",content)
            for labeled_diagram in ["右侧换位顺序图","全场逆时针站位图","停止后水平理绳的参照"]:
                self.assertIn(labeled_diagram,content)
            self.assertNotIn("NW·B",content)
            self.assertNotIn("NW·A",content)
            self.assertEqual(cli("replay","SSRS","--sheet",card,"--hide-values").returncode,0)
            html=card.read_text()
            self.assertNotIn("教师核对页",html)
            self.assertNotIn("1/2",html)
            self.assertIn("记录分数",html)
        self.assertIn("等价",cli("compare","SSRSRSS","empty").stdout)
        self.assertIn("不等价",cli("compare","S","R").stdout)
        for spelling in ["inf","-1/0","∞","-3/2","4/-6","0/99"]:
            self.assertEqual(cli("solve",spelling).returncode,0)

    def test_boundaries(self):
        for args in [("solve","0/0"),("solve","-90000"),("solve","nan"),
                     ("replay","S,ROTATE"),("replay","X"),("replay","S"*1025)]:
            result=cli(*args)
            self.assertEqual(result.returncode,2,args)
            self.assertNotIn("Traceback",result.stderr)
        self.assertEqual(fraction("4/-6"),(-2,3))
        self.assertEqual(cli("replay","R"*33,"--sheet","/no/such/folder/doc").returncode,2)
        self.assertEqual(cli("replay","S","--sheet","/no/such/folder/doc").returncode,2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
