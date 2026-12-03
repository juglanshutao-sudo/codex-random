"""Check CLI output, prefix accounting and SQL/binary baselines on fresh inputs."""
from collections import Counter
from itertools import permutations, product
from pathlib import Path
import json
import sqlite3
import subprocess
import sys
import tempfile

def cli(*args):
    return subprocess.run([sys.executable,"-B","loom.py",*map(str,args)],text=True,capture_output=True)

def table(name,cols,rows):
    return dict(name=name,columns=cols,rows=[list(r) for r in rows])

def active(t, order, prefix, col):
    wanted=dict(zip(order,prefix))
    return {r[t["columns"].index(col)] for r in t["rows"]
            if all(r[i]==wanted[c] for i,c in enumerate(t["columns"]) if c in wanted)}

def prefix_scan(tables,order):
    front=[()]
    levels=[]
    trace=[]
    def walk(p):
        if len(p)==len(order):
            return
        col=order[len(p)]
        participants=[t for t in tables if col in t["columns"]]
        candidates=set.intersection(*(active(t,order,p,col) for t in participants))
        for v in sorted(candidates):
            trace.append(p+(v,))
            walk(p+(v,))
    walk(())
    for depth,col in enumerate(order):
        part=[t for t in tables if col in t["columns"]]
        nxt=[p+(v,) for p in front for v in sorted(set.intersection(*(active(t,order,p,col) for t in part)))]
        levels.append((len(front)*len(part),len(nxt)))
        front=nxt
    return levels,trace

def sql_rows(ts, order):
    # Physical column names avoid SQLite's ASCII case-folding semantics.
    names={name:"k"+str(i) for i,name in enumerate(order)}
    with sqlite3.connect(":memory:") as conn:
        for ti,t in enumerate(ts):
            cols=[names[c] for c in t["columns"]]
            conn.execute(f"CREATE TABLE t{ti} ("+",".join(c+" INTEGER NOT NULL" for c in cols)+")")
            conn.executemany(f"INSERT INTO t{ti} VALUES ("+",".join("?" for _ in cols)+")",t["rows"])
        fields=",".join(names[c] for c in order)
        joined=" NATURAL JOIN ".join("t"+str(i) for i in range(len(ts)))
        return conn.execute("SELECT DISTINCT "+fields+" FROM "+joined+" ORDER BY "+fields).fetchall()

with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    inp=d/"q.json"
    ts=[table("R",["A","a"],[(2,-1),(2,-1),(-4,2),(1,0),(3,3)]),
        table("S",["β","a"],[(9,-1),(7,2),(0,0),(-1,2),(6,3)]),
        table("T",["h","β","A"],[(4,9,2),(5,7,-4),(8,-1,-4),(5,6,3),(0,0,8),(4,9,2)]),
        table("U",["h"],[(4,),(5,),(7,),(9,)])]
    inp.write_text(json.dumps(dict(relations=ts)))
    stats=Counter()
    for order in permutations(["A","a","β","h"]):
        out=cli("run",inp,"--order",*order,"--trace",5,"--binary-plan","R","S","T","U")
        assert out.returncode==0,out.stderr
        doc=json.loads(out.stdout)
        rows=[tuple(r) for r in doc["relations"][0]["rows"]]
        oracle=sql_rows(ts,order)
        assert oracle==rows and len(rows)==3
        lv, trace=prefix_scan(ts,order)
        assert lv==[(l["opens"],l["hits"]) for l in doc["levels"]]
        assert [tuple(p) for p in doc["hit_prefixes"]]==trace[:5] and doc["unrecorded_hits"]==len(trace)-5
        assert [s["rows"] for s in doc["binary_stages"]]==[4,5,4,3]
        stats["orders"]+=1
        print("".join(order),"rows",rows,"opens/hits",lv,"seeks",[l["seeks"] for l in doc["levels"]])
    cp=cli("compare",inp)
    assert len(json.loads(cp.stdout)["comparisons"])==24 and cp.returncode==0
    # A disconnected relation and unit relation multiply while the nullary false relation annihilates.
    extra=[table("W",["ω"],[(-7,),(-7,),(2,)]),table("unit",[],[(),()])]
    export=d/"out.json"
    inp.write_text(json.dumps(dict(relations=ts+extra)))
    assert cli("run",inp,"-o",export).returncode==0
    a=json.loads(export.read_text())
    got=cli("run",export,"--order","ω","h","A","β","a")
    assert got.returncode==0 and json.loads(got.stdout)["row_count"]==a["row_count"]==6
    print("disconnected and nullary true ->",a["row_count"],"; reordered exported rows ->",json.loads(got.stdout)["row_count"])
    ts_false=ts+extra+[table("zero",[],[])]
    inp.write_text(json.dumps(dict(relations=ts_false)))
    got=json.loads(cli("run",inp).stdout)
    assert got["row_count"]==0 and sum(l["opens"] for l in got["levels"])==0
    print("nullary false ->",got["row_count"],"opens",sum(l["opens"] for l in got["levels"]))
    inp.write_text(json.dumps(dict(relations=ts)))
    keep=export.read_bytes()
    bad=cli("run",inp,"--order","A","A","β","h","-o",export)
    assert bad.returncode==2 and export.read_bytes()==keep
    print("repeated order",bad.returncode,bad.stderr.strip(),"existing output preserved")
    n=17
    skew=[table("A",["u","v"],[(i,-2) for i in range(n)]),
          table("B",["v","w"],[(-2,i) for i in range(n)]),
          table("C",["u","w"],[(i,i) for i in range(n)])]
    inp.write_text(json.dumps(dict(relations=skew)))
    for plan, counts in ((["A","B","C"],[n,n*n,n]),(["A","C","B"],[n,n,n])):
        comp=cli("compare",inp,"--binary-plan",*plan)
        assert comp.returncode==0
        doc=json.loads(comp.stdout)
        actual=[s["rows"] for s in doc["binary_stages"]]
        assert all(x["rows"]==n for x in doc["comparisons"]) and actual==counts
        print("skew n=17","binary",plan,actual,"six orders (opens,seeks)",
              [(sum(l["opens"] for l in x["levels"]),sum(l["seeks"] for l in x["levels"])) for x in doc["comparisons"]])
    print("SQL engine",sqlite3.sqlite_version,"4-column orders verified",stats["orders"])
