"""Five held-out filming-date folds. Fit, threshold and query each fold independently."""
import argparse
import csv
import json
from pathlib import Path
from collections import Counter, defaultdict

import numpy as np
from sklearn.metrics import balanced_accuracy_score, confusion_matrix
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from learner import KNOWN, classify, corpus, train


def summary(pred):
    known=[p for p in pred if p["label"] in KNOWN]
    unknown=[p for p in pred if p["label"] not in KNOWN]
    accepted=[p for p in known if p["decision"]!="unknown"]
    by_record=defaultdict(list)
    for p in known:
        by_record[p["recording"]].append(p["candidate"]==p["label"])
    actual=[p["label"] for p in known]
    guess=[p["candidate"] for p in known]
    unknown_labels=sorted(set(p["label"] for p in unknown))
    return {
        "known_hits":len(known),"known_recordings":len(by_record),
        "category_counts":dict(Counter(actual)),
        "closed_set_balanced_accuracy":float(balanced_accuracy_score(actual,guess)),
        "envelope_only_balanced_accuracy":float(balanced_accuracy_score(actual,[p["baseline"] for p in known])),
        "recording_equal_accuracy":float(np.mean([np.mean(v) for v in by_record.values()])),
        "confusion_rows_true_cols_candidate":confusion_matrix(actual,guess,labels=KNOWN).tolist(),
        "label_order":KNOWN,"known_accepted":len(accepted),
        "known_coverage":len(accepted)/len(known),
        "accepted_accuracy":sum(p["label"]==p["decision"] for p in accepted)/max(len(accepted),1),
        "unknown_hits":len(unknown),"unknown_rejected":sum(p["decision"]=="unknown" for p in unknown),
        "unknown_by_label":{m:dict(total=sum(p["label"]==m for p in unknown),
                                  rejected=sum(p["label"]==m and p["decision"]=="unknown" for p in unknown))
                            for m in unknown_labels}}


def run(out, policy):
    out.mkdir(parents=True,exist_ok=True)
    all_rows=corpus()
    known=[r for r in all_rows if r["label"] in KNOWN]
    x=np.array([r["v"] for r in known]);y=np.array([r["label"] for r in known]);g=np.array([r["group"] for r in known])
    folds=[];pred=[]
    for fold,(tr,ts) in enumerate(StratifiedGroupKFold(5,shuffle=True,random_state=41).split(x,y,g)):
        train_days=set(g[tr]);test_days=set(g[ts])
        assert not train_days & test_days
        tr_rows=[known[i] for i in tr]
        test=[r for r in all_rows if r["group"] in test_days]
        assert not {r["recording"] for r in test} & {r["recording"] for r in tr_rows}
        fit=train(tr_rows)
        env=make_pipeline(StandardScaler(),KNeighborsClassifier(5))
        env.fit(x[tr,24:32],y[tr])
        base=env.predict(np.array([r["v"][24:32] for r in test]))
        answers=classify(fit,tr_rows,[r["v"] for r in test],policy)
        folds.append({"fold":fold,"train_dates":sorted(train_days),"test_dates":sorted(test_days),
                      "train_hits":len(tr),"test_known":len(ts)})
        for r,a,b in zip(test,answers,base):
            pred.append({"fold":fold,"id":r["id"],"recording":r["recording"],"date":r["group"],
                         "label":r["label"],"candidate":a["candidate"],"decision":a["decision"],
                         "score":max(a["votes"].values()),"margin":a["margin"],"baseline":b,
                         "nearest_distance":a["examples"][0]["distance"],"reason":"|".join(a["reasons"])})
    assert len(pred)==len(all_rows)
    with (out/"predictions.csv").open("w",newline="") as s:
        writer=csv.DictWriter(s,fieldnames=pred[0].keys());writer.writeheader();writer.writerows(pred)
    result=summary(pred)
    (out/"summary.json").write_text(json.dumps(result,indent=2)+"\n")
    (out/"folds.json").write_text(json.dumps(folds,indent=2)+"\n")
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    p.add_argument("--policy",choices=("v1","v3"),default="v3")
    args=p.parse_args()
    print(json.dumps(run(args.output,args.policy),indent=2))
