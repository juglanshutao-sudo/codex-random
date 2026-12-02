"""Rerun the fixed-threshold stress report from the distributed research subset."""
from pathlib import Path
import argparse
import math
from desk import Router, digest, dumps, read_rows, save, tokens


def measure(train, test, outside, odds):
    known_labels = {r["label"] for r in train}
    if not {r["label"] for r in test} <= known_labels or any(r["label"] in known_labels for r in outside):
        raise ValueError("incorrect inside/outside labels")
    ids = {r["id"] for r in train}
    texts = {tuple(tokens(r["text"])) for r in train}
    if any(r["id"] in ids or tuple(tokens(r["text"])) in texts for r in test+outside):
        raise ValueError("train/test overlap in stress data")
    if len({r["id"] for r in test+outside}) != len(test+outside):
        raise ValueError("evaluation IDs repeat across slices")
    router = Router(train)
    scores = [(slice_name,r,router.predict(r)) for slice_name,rows in
              (("inside",test),("outside",outside)) for r in rows]
    curve=[]
    for threshold in odds:
        def accepted(p):
            return "insufficient_known_terms" not in p["reasons"] and p["margin_log_odds"] >= math.log(threshold)
        routed = [(r,p) for s,r,p in scores if s=="inside" and accepted(p)]
        wrong = [r["id"] for r,p in routed if p["proposed"] != r["label"]]
        false_accept = [r["id"] for s,r,p in scores if s=="outside" and accepted(p)]
        curve.append(dict(minimum_odds=threshold,inside_routed=len(routed),inside_mistakes=wrong,
                          inside_coverage=len(routed)/len(test),outside_false_accept_ids=false_accept,
                          outside_false_accept_rate=len(false_accept)/len(outside)))
    return dict(train_digest=digest(train),inside_digest=digest(test),outside_digest=digest(outside),
                inside_n=len(test),outside_n=len(outside),curve=curve)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    data=Path(__file__).resolve().parent/"data"
    groups=[read_rows(data/name,True) for name in ("train.jsonl","test.jsonl","other-intents.jsonl")]
    save(args.output,dumps(measure(*groups,[1,2,4,8,16,32,64])))
