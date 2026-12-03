import copy
from collections import deque
import json
from pathlib import Path
import random
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from solve import Board,load,search
from check import verify

def brute(board):
    """Tiny unheuristic oracle, scanning literal bit strings for the enabling suffix."""
    widths=board["rows"]
    start,goal=tuple(board["start"]),tuple(board["goal"])
    queue=deque([start]); dist={start:0}
    while queue:
        s=queue.popleft()
        if s==goal:
            return dist[s]
        for ends in board["latches"].values():
            if any(k>1 and not row.endswith("1"+"0"*(k-2)) for k,row in zip(ends,s)):
                continue
            n=tuple(r if not k else f"{int(r,2)^(1<<(k-1)):0{w}b}" for r,k,w in zip(s,ends,widths))
            if n not in dist:
                dist[n]=dist[s]+1; queue.append(n)
    return None

class Rings(unittest.TestCase):
    def test公开样例与发行证书(self):
        for name,d in (("three",13),("pair",10),("split",14),("sealed",None),("opened",1),("offset",5)):
            with self.subTest(name=name):
                s=load(ROOT/"examples"/(name+".json")); cert=search(Board.parse(s),50000)
                self.assertEqual(cert,load(ROOT/"demo"/(name+".json")))
                verify(s,cert)
                self.assertEqual(brute(s),d)
                self.assertEqual(cert.get("distance"),d)
                if name=="sealed": self.assertEqual(len(cert["closure"]),32)

    def test随机板独立广搜(self):
        rng=random.Random(1865)
        for i in range(120):
            widths=[rng.randint(1,3) for _ in range(rng.randint(1,3))]
            rods={}
            for j in range(rng.randint(1,7)):
                wire=[rng.randint(0,w) for w in widths]
                if any(wire): rods[str(j)]=wire
            if not rods: rods={"a":[1]*len(widths)}
            states=[[f"{rng.randrange(1<<w):0{w}b}" for w in widths] for _ in range(2)]
            s=dict(title="oracle",rows=widths,latches=rods,start=states[0],goal=states[1])
            cert=search(Board.parse(s),10000)
            with self.subTest(board=i):
                self.assertEqual(brute(s),cert.get("distance"))
                verify(s,cert)

    def test拒绝篡改(self):
        s=load(ROOT/"examples/three.json"); good=load(ROOT/"demo/three.json")
        for change in ("after","closure","overshoot","hash"):
            c=copy.deepcopy(good)
            if change=="after": c["steps"][0]["after"]="000:000:000"
            if change=="closure": c["lower_cut"].pop("001:001:001")
            if change=="overshoot":
                # A legal two-step detour reaches the same goal but must fail the lower-bound proof.
                c["steps"][:0]=[{"rod":"共闩","after":"001:001:001"},{"rod":"共闩","after":"000:000:000"}]
                c["distance"]+=2
            if change=="hash": c["board_sha256"]="other"
            with self.subTest(change=change),self.assertRaises(ValueError): verify(s,c)
        s=load(ROOT/"examples/sealed.json"); good=load(ROOT/"demo/sealed.json")
        for value in ("001:001","goal"):
            c=copy.deepcopy(good)
            if value=="goal": c["closure"].append(":".join(s["goal"]))
            else: c["closure"].remove(value)
            with self.assertRaises(ValueError): verify(s,c)

    def test预算和零步(self):
        s=load(ROOT/"examples/three.json"); c=search(Board.parse(s),0)
        self.assertEqual((c["status"],c["expanded"],c["frontier_lower_bound"]),("budget",0,7))
        with self.assertRaises(ValueError): verify(s,c)
        s["goal"]=s["start"][:]
        c=search(Board.parse(s),0)
        self.assertEqual(c["distance"],0); verify(s,c)

    def test原子回退与畸形输入(self):
        s=dict(title="守卫",rows=[2,3],latches={"gate":[2,3]},start=["01","001"],goal=["11","101"])
        b=Board.parse(s)
        self.assertEqual(list(b.neighbors(b.start)),[])
        self.assertEqual(b.start,(1,1))
        bad=[("rows",[True,3]),("start",["1","001"]),("latches",{"x":[0,0]}),("latches",{"x":[3,1]}),
             ("latches",{"x":[[1,2],3]}),("latches",{"x":[1]})]
        for field,value in bad:
            with self.subTest(field=field),self.assertRaises(ValueError): Board.parse({**s,field:value})

if __name__=="__main__":
    unittest.main()
