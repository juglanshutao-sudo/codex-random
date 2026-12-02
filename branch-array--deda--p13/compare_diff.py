"""Compare exact subtree reuse to ordinary path copies and a flat scan."""
import argparse
import json
from array_archive import Archive


def measure(canonical):
    n=4096
    base=list(range(n))
    # Separate descendants replace every value independently. Values are unique.
    changed=[-v-1 for v in base]
    archive=Archive(canonical=canonical)
    archive.apply(dict(op="init",id="base",values=base))
    for name in ("left","right"):
        archive.apply(dict(op="edit",id=name,parent="base",changes=[[i,v] for i,v in enumerate(changed)]))
    archive.apply(dict(op="edit",id="two",parent="right",changes=[[17,40],[18,41]]))
    archive.apply(dict(op="edit",id="sparse",parent="base",changes=[[1,90],[n-1,94]]))
    two=changed.copy()
    two[17:19]=[40,41]
    sparse=base.copy()
    sparse[1],sparse[-1]=90,94
    workloads=[("base","sparse",base,sparse),("left","right",changed,changed),
               ("left","two",changed,two),("base","left",base,changed)]
    for before,after,l,r in workloads:
        out=archive.diff(before,after)
        expected=[(i,x,r[i]) for i,x in enumerate(l) if x != r[i]]
        got=[(s["start"]+j,x,y) for s in out["ranges"]
             for j,(x,y) in enumerate(zip(s["before"],s["after"]))]
        assert got==expected
        print(json.dumps(dict(canonical=bool(canonical),before=before,after=after,
                              flat_visits=n,nodes=out["visits"],changed=len(got),
                              ranges=len(out["ranges"]),oracle_matches=True)))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--baseline",action="store_true")
    baseline=ap.parse_args().baseline
    if baseline:
        measure(False)
    else:
        measure(False)
        measure(True)
