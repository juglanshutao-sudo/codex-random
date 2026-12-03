"""Independent predicate / decision-depth oracle, plus all reachable optimal plays."""
from functools import lru_cache
from itertools import combinations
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
def oracle(ids,edges):
    if len(ids)==1:return 0
    @lru_cache(None)
    def possible(state, depth):
        if len(state)==1:return True
        if depth==0 or len(state)>4**depth:return False
        for a,b in edges:
            buckets={}
            for rule in state:
                buckets.setdefault((TABLE[rule][a],TABLE[rule][b]),[]).append(rule)
            if len(buckets)>1 and all(possible(tuple(g),depth-1) for g in buckets.values()):
                return True
        return False
    return next(d for d in range(1,10) if possible(tuple(ids),d))

def main():
    js = """const e=require('./engine');console.log(JSON.stringify({table:e.table,edges:e.edges,
    fields:e.reserves, legal:e.fieldEdges, budgets:e.chapters.map((c,i)=>e.reserves.map((_,f)=>e.optimal(e.classes(c[1]).map(g=>g[0]),f).depth))}))"""
    data=json.loads(subprocess.check_output(["node","-e",js],cwd=HERE))
    assert len(PAIRS)==192 and set(PAIRS)==set(map(tuple,data["edges"]))
    assert {k:"".join(map(str,v)) for k,v in TABLE.items()}==data["table"]
    print("Independent Python oracle matched 12 × 64 truth values and 192 undirected edges.")
    for f,sealed in enumerate(data["fields"]):
        assert len(set(sealed))==len(sealed)==7 and set(sealed)<=set(MASKS)
        allowed=[(a,b) for a,b in PAIRS if a not in sealed and b not in sealed]
        assert set(allowed)==set(map(tuple,data["legal"][f]))
        states={(a,(a^b).bit_length()-1) for a,b in allowed+[(y,x) for x,y in allowed]}
        reached=set()
        todo=[min(states)]
        while todo:
            vertex=todo.pop()
            if vertex in reached:continue
            reached.add(vertex);a,k=vertex
            # These are precisely the twelve controls on the editable ticket pair.
            todo.extend(other for i in range(6) for other in [(a^(1<<i),k),(a,i)]
                        if other in states and other not in reached)
        assert reached==states
        exposed={m for a,k in reached for m in (a,a^(1<<k))}
        assert exposed==set(MASKS)-set(sealed)
        for i,deck in enumerate(NAMES):
            unique=list({TABLE[k]:k for k in deck}.values())
            depth=oracle(unique,allowed)
            assert depth==data["budgets"][i][f]==[1,1,2,2,2,2][i]
            assert all(any(all(TABLE[k][m]==y for k in unique) for m in exposed) for y in [0,1])
            for key in unique:
                assert {TABLE[key][m] for m in sealed}=={0,1}
                for chosen in unique:
                    # A mixed trio including a witness always exists, even after every draft was seen.
                    assert any({TABLE[key][m] for m in trio}=={0,1} and
                               (chosen==key or any(TABLE[chosen][m]!=TABLE[key][m] for m in trio))
                               for trio in combinations(sealed,3))
        print(f"Reserve {f+1}: {len(allowed)} legal edges, all {len(states)} oriented editor states connected; exhausting all 57 visible masks preserves 7 unseen. All 6 depths [1,1,2,2,2,2], both stamps and a fresh wrong-signature witness verified for every truth class.")
    subprocess.run(["node","exercise.js"],cwd=HERE,check=True)

if __name__=="__main__":main()
