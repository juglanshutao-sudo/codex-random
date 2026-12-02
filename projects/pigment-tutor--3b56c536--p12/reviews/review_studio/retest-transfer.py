from pathlib import Path
import json,sys
import numpy as np
sys.path[:0]=[str(Path.cwd()),str(Path.cwd()/"tools")]
from pigment import fit,scores,labels
from plates import make,sparse
pub=json.loads(Path("evidence/query-trial.json").read_text())
init=[("seed-11",make(11)[0],sparse(11,6))]
corr,truth,_=make(23)
before=fit(init,"texture")
def metrics(m,seed):
    im,ground,_=make(seed)
    called=scores(im,m)>=.5
    counts=np.bincount(2*ground.ravel().astype(int)+called.ravel(),minlength=4)
    return counts[-1]/counts[1:].sum()
base=[metrics(before,s) for s in (67,71,83)]
print("baseline",base)
for method,arm in pub["arms"].items():
    brush=[]
    errors=0
    m=before
    for event in arm["queries"]:
        x,y=event["xy"]
        sc=scores(corr,m)
        errors+=(sc[y,x]>=.5)!=truth[y,x]
        label="pigment" if truth[y,x] else "paper"
        assert label==event["label"]
        brush.append({"label":label,"radius":1,"points":[[x,y]]})
        m=fit(init+[("seed-23",corr,brush)],"texture",len(brush)+1)
    assert {s["id"] for s in m["sources"]}=={"seed-11","seed-23"}
    unpainted=labels(corr.size,brush)==0
    changed=np.count_nonzero(((scores(corr,before)>=.5)!=(scores(corr,m)>=.5))&unpainted)
    actual=[metrics(m,s) for s in (67,71,83)]
    assert np.allclose(actual,[r["iou"] for r in arm["heldout"]]) and np.all(np.array(actual)<base)
    print(method,"center errors",errors,"changed outside",changed,"held-out IoU",actual)
