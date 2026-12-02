"""Six oracle-centered brush queries on a correction plate, then score untouched plates."""
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from pigment import ROOT,fit,scores,labels,uncertain_regions
from plates import make,sparse

def evaluate(model):
    results=[]
    for seed in (67,71,83):
        im,truth,thin=make(seed)
        pred=scores(im,model)>=.5
        hits=int((pred&truth).sum());union=int((pred|truth).sum())
        results.append({"seed":seed,"intersection":hits,"union":union,"iou":hits/union,
                        "thin_hits":int(pred[thin].sum()),"thin_count":int(thin.sum()),
                        "thin_recall":float(pred[thin].mean())})
    return results

def trial():
    training=[("seed-11",make(11)[0],sparse(11,6))]
    initial=fit(training,"texture")
    im,truth,_=make(23)
    first=scores(im,initial)>=.5
    output={"baseline":evaluate(initial),"arms":{}}
    for strategy in ("uncertainty","uniform"):
        rng=np.random.default_rng(37)
        strokes=[];events=[];model=initial
        for step in range(6):
            sc=scores(im,model)
            brush=labels(im.size,strokes)
            if strategy=="uncertainty":
                chosen=uncertain_regions(sc,brush)[0]
                x,y=chosen["point"]
            else:
                possible=np.argwhere(brush==0)
                y,x=map(int,possible[rng.integers(len(possible))])
            label="pigment" if truth[y,x] else "paper"
            events.append({"step":step+1,"xy":[x,y],"label":label,"score":float(sc[y,x]),
                           "prior_center_error":bool((sc[y,x]>=.5)!=truth[y,x])})
            strokes.append({"label":label,"radius":1,"points":[[x,y]]})
            model=fit(training+[("seed-23",im,strokes)],"texture",step+2)
        outside=labels(im.size,strokes)==0
        pred=scores(im,model)>=.5
        output["arms"][strategy]={"queries":events,"heldout":evaluate(model),"unpainted":int(outside.sum()),
                                  "changed_outside":int(((first!=pred)&outside).sum())}
    return output

if __name__=="__main__":
    result=trial()
    (ROOT/"evidence/query-trial.json").write_text(json.dumps(result,indent=2)+"\n")
    for name,rows in [("baseline",result["baseline"])]+[(key,val["heldout"]) for key,val in result["arms"].items()]:
        print(name,[(r["seed"],round(r["iou"],4),round(r["thin_recall"],4)) for r in rows])
