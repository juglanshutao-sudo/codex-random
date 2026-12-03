"""Independent exact oracle for all offered grants and withdrawal sizes through goal+1."""
from fractions import Fraction as Q
import argparse, itertools, json, subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[1]

def inverse(a):
    n=len(a)
    aug=[[Q(x) for x in row]+[Q(i==j) for j in range(n)] for i,row in enumerate(a)]
    for c in range(n):
        pivot=next(i for i in range(c,n) if aug[i][c])
        aug[c],aug[pivot]=aug[pivot],aug[c]
        div=aug[c][c]
        aug[c]=[x/div for x in aug[c]]
        for r in range(n):
            if r!=c:
                coef=aug[r][c]
                aug[r]=[x-coef*y for x,y in zip(aug[r],aug[c])]
    return [row[n:] for row in aug]

def compositions(n,d):
    if d<0:return
    for cuts in itertools.combinations(range(d+n-1), n-1):
        walls=(-1,)+cuts+(d+n-1,)
        yield [b-a-1 for a,b in itertools.pairwise(walls)]

def solve(inv,b):
    tried=0
    for target in compositions(len(b),sum(b)):
        tried+=1
        diff=[t-i for t,i in zip(target[1:],b[1:])]
        vector=[sum(a*z for a,z in zip(row,diff)) for row in inv]
        if all(v.denominator==1 for v in vector):
            return {"checked":tried,"target":target,"potential":[0,*map(int,vector)]}
    return {"checked":tried,"target":None,"potential":None}

def apply(lap,b,vec):
    return [b[i]+sum(v*a for a,v in zip(row,vec)) for i,row in enumerate(lap)]

def run(write):
    rows=subprocess.check_output(["node","tests/oracle_cases.cjs"],cwd=root,text=True).splitlines()
    output=[]
    for raw in rows:
        set_=json.loads(raw)
        g=set_["graph"];n=len(g)
        lap=[[(len(adj) if j==i else -int(j in adj)) for j in range(n)] for i,adj in enumerate(g)]
        inv=inverse([row[1:] for row in lap[1:]])
        for c in set_["cases"]:
            b=c["start"];p=c["proof"]
            cert=solve(inv,b)
            win=cert["target"] is not None
            assert win==p["ok"], c
            assert apply(lap,b,p["potential"])==p["reduced"]
            assert all(t>=0 for t in p["reduced"][1:])
            order=p["order"]
            assert sorted(order)==list(range(n)) and order[0]==0
            for k,v in enumerate(order[1:],1):
                assert sum(x in order[:k] for x in g[v])>p["reduced"][v]
            if win:
                assert apply(lap,b,cert["potential"])==cert["target"]
                replay=b[:]
                for v,sign in c["route"]:
                    for j in g[v]:replay[j]-=sign
                    replay[v]+=len(g[v])*sign
                assert min(replay)>=0
            output.append({"level":set_["l"]+1,"grant":c["grant"],"k":c["k"],"take":c["take"],"start":b,"solvable":win,**cert})
    if write:
        (root/"evidence"/"oracle.jsonl").write_text("".join(json.dumps(r,separators=(",",":"))+"\n" for r in output))
    print(json.dumps({"cases":len(output),"solvable":sum(x["solvable"] for x in output),"impossible":sum(not x["solvable"] for x in output),"targets_checked":sum(x["checked"] for x in output),"mismatches":0}))
if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--write-evidence",action="store_true")
    run(parser.parse_args().write_evidence)
