import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile

def cli(*args):
    return subprocess.run([sys.executable,"-B","loom.py",*map(str,args)],text=True,capture_output=True)

def tab(name,cols,rows):
    return dict(name=name,columns=cols,rows=[list(r) for r in rows])

def countgroup(tables):
    # Brute-force tuples from independent sets; no prefix index or planner calls.
    vals=set()
    for candidate in itertools.product(*(t["rows"] for t in tables)):
        binding={}
        pairs=[(k,v) for tb,row in zip(tables,candidate) for k,v in zip(tb["columns"],row)]
        if all(binding.setdefault(k,v)==v for k,v in pairs):
            vals.add(tuple(sorted(binding.items())))
    return len(vals)

with tempfile.TemporaryDirectory() as temp:
    d=Path(temp); src=d/"q.json"
    ts=[tab("Ω",["k","x"],[(1,4),(1,7),(2,8),(2,8),(3,3)]),
        tab("a",["k","y"],[(1,2),(1,4),(2,5)]),tab("A",["x","y"],[(4,2),(7,4),(3,3)]),
        tab("unit",[],[(),()]),tab("span",["v"],[(4,),(6,),(-1,)])]
    for tag,tables in [("five", ts),("empty",ts+[tab("zero",[],[])]),
                       ("seven-tied",[tab(chr(73-i),[],[()]) for i in range(7)])]:
        src.write_text(json.dumps({"relations":tables}))
        cp=cli("plan",src)
        assert cp.returncode==0,cp.stderr
        result=json.loads(cp.stdout)
        sizes={tuple(sorted(t["name"] for t in group)):countgroup(group)
               for n in range(2,len(tables)) for group in itertools.combinations(tables,n)}
        expected=min((sum(sizes[tuple(sorted(names[:n]))] for n in range(2,len(names))),names)
                     for names in itertools.permutations([t["name"] for t in tables]))
        assert sizes=={tuple(r["tables"]):r["rows"] for r in result["subsets"]}
        assert (result["intermediate_total"],tuple(result["plan"]))==expected
        print(tag,"checked subsets",len(sizes),"orders",math_factor:=len(list(itertools.permutations(tables))),
              "cost/order",expected,"stage_rows",result["intermediate_rows"])
    src.write_text(json.dumps({"relations":ts+[tab("n"+str(i),[],[()]) for i in range(3)]}))
    cp=cli("plan",src)
    assert cp.returncode==2
    print("8-table planner boundary",cp.returncode,cp.stderr.strip())
    # A hand-made dead branch and a surviving branch; validate every seek against the participating input set.
    gap=[tab("H",["g","x"],[(0,-6),(0,-3),(0,2),(1,9)]),
         tab("J",["g","x"],[(0,-5),(0,0),(0,7),(1,4),(1,9)])]
    src.write_text(json.dumps({"relations":gap}))
    def run(n):
        got=cli("run",src,"--order","g","x","--seek-trace",n)
        assert got.returncode==0
        return json.loads(got.stdout)
    full=run(30)
    assert full["relations"][0]["rows"]==[[1,9]]
    for e in full["seek_events"]:
        t=next(t for t in gap if t["name"]==e["relation"])
        col=t["columns"].index(e["column"])
        vals=sorted({r[col] for r in t["rows"] if not e["prefix"] or r[0]==e["prefix"][0]})
        i=vals.index(e["from"])
        rest=[(j,v) for j,v in enumerate(vals[i+1:],i+1) if v>=e["target"]]
        j,v=rest[0] if rest else (len(vals),None)
        assert (e["reached"],e["skipped"])==(v,j-i)
    subset=run(2)
    assert subset["seek_events"]==full["seek_events"][:2] and subset["unrecorded_seeks"]==len(full["seek_events"])-2
    assert full["levels"]==subset["levels"] and any(e["reached"] is None for e in full["seek_events"])
    print("gap events (all, omitted at 2)",len(full["seek_events"]),subset["unrecorded_seeks"],full["seek_events"])

