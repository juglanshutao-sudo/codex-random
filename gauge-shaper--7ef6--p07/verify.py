"""Run from the project directory. Exhaustively compare small cases with direct enumeration."""
import json
import subprocess
import sys
from itertools import product
from pathlib import Path
from fractions import Fraction
from shaper import plan

base = json.loads(Path("examples/sleeve.json").read_text())
count = 0
for start,end,repeat,edge,legal,amount,height in product([3,5],[2,3,7],range(1,4),["both","left"],["all","odd","even"],[1,2],[2,7]):
    spec = base | dict(swatch_rows=10,swatch_stitches=10,start_width=start,end_width=end,
                       repeat=repeat,edge=edge,legal=legal,amount=amount,height=height,
                       first_plain=1,last_plain=1,tolerance=2,border=1)
    out = plan(spec)
    slots = [i for i in range(2,height) if legal=="all" or (i%2==1)==(legal=="odd")]
    step = amount*(2 if edge=="both" else 1)
    ranks = []
    for s,e in product(range(2,12), repeat=2):
        if (s-1)%repeat or (e-1)%repeat or abs(s-start)>2 or abs(e-end)>2:
            continue
        sign = (end>start)-(end<start)
        if e not in [s+sign*step*i for i in range(len(slots)+1)]:
            continue
        es,ee = abs(s-start),abs(e-end)
        ranks.append((es+ee,max(es,ee),es,s,e))
    assert bool(ranks)==(out["status"]=="ready"), spec
    if ranks:
        assert min(ranks)[-2:]==(out["cast_on"],out["finish"])
        n=out["cast_on"]
        positions=[]
        for row in out["worksheet"]:
            change=row["stitches"]-n
            if change:
                assert row["row"] in slots and abs(change)==step
                positions.append(slots.index(row["row"]))
            n=row["stitches"]
        gaps=[b-a for a,b in zip(positions,positions[1:])]
        assert not gaps or max(gaps)-min(gaps)<=1
        assert n==out["finish"]
    count+=1
a=plan(base)
inch=base | {"unit":"in"}
for k in ("swatch_width","swatch_height","start_width","end_width","height","tolerance"):
    inch[k]=str(Fraction(str(base[k]))/Fraction("2.54"))
b=plan(inch)
assert a["worksheet"]==b["worksheet"] and Fraction(a["actual_end"])==Fraction(b["actual_end"])*Fraction("2.54")
for name,code,ext in [("sleeve",0,"txt"),("decrease",0,"txt"),("capacity",1,"json"),("parity",1,"json")]:
    cmd=[sys.executable,"shaper.py",f"examples/{name}.json"]+(["--json"] if ext=="json" else [])
    p=subprocess.run(cmd,capture_output=True,text=True)
    assert p.returncode==code and p.stdout==Path(f"evidence/{name}.{ext}").read_text()
assert subprocess.run([sys.executable,"shaper.py","absent"],capture_output=True).returncode==2
print(count,"independent endpoint and replay cases passed; equivalent units, fixtures and CLI exits passed")
for script in ("check_reserves.py","check_repair.py"):
    subprocess.run([sys.executable,script],check=True)
