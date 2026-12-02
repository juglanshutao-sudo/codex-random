"""Measure review yield and sensitivity to one removed target verse per trial."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from cli import assess, fixed_model, metrics, read, unpack
from needle import align, fit

ROOT = Path(__file__).resolve().parents[1]


def run():
    model=fit(read(ROOT/"data/train.json"))
    docs=read(ROOT/"data/test.json")
    reviews=[]
    trials=[]
    for doc in docs:
        s,t,gold=unpack(doc)
        for link in align(s,t,model)["links"]:
            reviews.append({"id":doc["id"],"span":link["span"],"posterior":link["posterior"],
                            "correct":tuple(link["span"]) in gold})
        for k,link in enumerate(doc["links"]):
            damaged=doc["links"][:k]+[{"s":[s],"t":[]} for s in link["s"]]+doc["links"][k+1:]
            s,t,gold=unpack({"links":damaged})
            row={"doc":doc["id"],"removed_target":link["ref"]}
            for name,m in [("trained",model),("fixed",fixed_model())]:
                spans=[l["span"] for l in align(s,t,m)["links"]]
                gaps=[tuple(g) for g in gold if g[2]==g[3]]
                row[name]={**assess(spans,gold),"gold_gaps":len(gaps),
                           "correct_gaps":sum(list(g) in spans for g in gaps)}
            trials.append(row)
    cutoffs={}
    for cut in [0,.5,.8,.9,.95]:
        kept=[l for l in reviews if l["posterior"]>=cut]
        cutoffs[str(cut)]={"retained":len(kept),"correct":sum(l["correct"] for l in kept),
                           "total_predictions":len(reviews)}
    omission={}
    for name in ("trained","fixed"):
        totals={k:sum(r[name][k] for r in trials) for k in ["correct","predicted","gold","correct_gaps","gold_gaps"]}
        omission[name]={**totals,"f1":metrics(totals["correct"],totals["predicted"],totals["gold"])["f1"]}
    return {"heldout_filter":cutoffs,"heldout_errors":[r for r in reviews if not r["correct"]],
            "omission_summary":omission,"omission_trials":trials}


if __name__=="__main__":
    print(json.dumps(run(),ensure_ascii=False,indent=2))
