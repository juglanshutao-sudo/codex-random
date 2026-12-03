"""Reproducible side-by-side comparison, charging abstract and full-state expansions to the same limit."""
from pathlib import Path
import sys
from time import perf_counter
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/"src"))
from solve import Board,load,search
from check import verify

print("board cap mode status solution abstract joint total producer_ms verifier_ms")
for name,limit in (("three",120),("three",250),("long",3500),("long",5000),("sealed",64),("parity",50),("three",0)):
    raw=load(root/"examples"/(name+".json"))
    for mode in ("rank","pairs"):
        board=Board.parse(raw)
        start=perf_counter()
        cert=search(board,limit,mode,8192,total_limit=limit)
        elapsed=(perf_counter()-start)*1000
        check="—"
        if cert["status"]!="budget":
            start=perf_counter()
            verify(raw,cert)
            check=f"{(perf_counter()-start)*1000:.3f}"
        abstract=cert.get("abstract_expanded",0)
        print(name,limit,mode,cert["status"],cert.get("distance","—"),
              abstract,cert["expanded"],abstract+cert["expanded"],f"{elapsed:.3f}",check)
