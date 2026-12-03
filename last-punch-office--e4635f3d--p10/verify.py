"""Independent predicate / decision-depth oracle, plus all reachable optimal plays."""
from functools import lru_cache
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
NAMES = ["HV","MT","HVMK","TBUXK","HVMEJND","HVMTBXKJEUND"]
MASKS = range(64)
PAIRS = [(x,y) for x in MASKS for y in MASKS if x < y and (x^y).bit_count()==1]

def facts(m):
    rows = [[bool(m & (1 << (r*3+j))) for j in range(3)] for r in range(2)]
    h = any(row[i] and row[i+1] for row in rows for i in (0,1))
    v = any(x and y for x,y in zip(*rows))
    mirror = any(row[0] and row[2] for row in rows)
    t,b = (sum(row)%2==1 for row in rows)
    return dict(H=h,D=h,V=v,M=mirror,N=mirror,T=t,B=b,X=t and b,K=m.bit_count()>=3,
                E=h or v,J=h and v,U=t or b)
TABLE = {k:tuple(int(facts(m)[k]) for m in MASKS) for k in facts(0)}
def oracle(ids):
    if len(ids)==1:return 0
    @lru_cache(None)
    def possible(state, depth):
        if len(state)==1:return True
        if depth==0 or len(state)>4**depth:return False
        for a,b in PAIRS:
            buckets={}
            for rule in state:
                buckets.setdefault((TABLE[rule][a],TABLE[rule][b]),[]).append(rule)
            if len(buckets)>1 and all(possible(tuple(g),depth-1) for g in buckets.values()):
                return True
        return False
    return next(d for d in range(1,10) if possible(tuple(ids),d))

def main():
    js = """const e=require('./engine');console.log(JSON.stringify({table:e.table,edges:e.edges,
    budgets:e.chapters.map((_,i)=>e.create(i,1996).budget)}))"""
    data=json.loads(subprocess.check_output(["node","-e",js],cwd=HERE))
    assert len(PAIRS)==192 and set(PAIRS)==set(map(tuple,data["edges"]))
    assert {k:"".join(map(str,v)) for k,v in TABLE.items()}==data["table"]
    print("Independent Python oracle matched 12 × 64 truth values and 192 undirected edges.")
    for i,deck in enumerate(NAMES):
        unique=list({TABLE[k]:k for k in deck}.values())
        depth=oracle(unique)
        assert depth==data["budgets"][i]
        print(f"Chapter {i+1}: {len(deck)} cards / {len(unique)} classes / minimax depth {depth}")
    subprocess.run(["node","exercise.js"],cwd=HERE,check=True)

if __name__=="__main__":main()
