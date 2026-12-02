"""Reconstruct budget interval and theorem labels from raw V1/V3 data."""
import json
from collections import Counter

def read(path):
    with open(path) as f:
        return [json.loads(line) for line in f]
base={(r["family"],r["seed"]):r for r in read("evidence/cases.jsonl")}
rows=read("evidence/followup/paired.jsonl")
unresolved=Counter()
for row in rows:
    old=base[row["family"],row["seed"]]
    assert row["items"]==old["items"]
    lo,hi=row["zero_interval"]
    assert lo<=old["lower"]==old["upper"]<=hi
    if lo<hi:
        unresolved[row["family"]]+=1
    for method in ("ffd","bfd"):
        count=len(old[method]["bins"])
        qual=row["zero_quality"][method]
        assert qual["excess"]==[count-hi,count-lo]
        assert qual["hit"]==[int(count==lo),int(count==hi)]
    f=9*len(old["ffd"]["bins"])-6
    assert f<=11*hi
    label="verified_at_optimum" if lo==hi else "implied_by_interval" if f<=11*lo else "inconclusive"
    assert label==row["zero_quality"]["ffd_theorem"]
    ids=[i for b in row["witness"] for i in b]
    assert sorted(ids)==list(range(len(row["items"])))
    assert all(sum(row["items"][i] for i in b)<=row["capacity"] for b in row["witness"])
    assert row["witness"]==old["witness"] and row["upper"]==len(row["witness"])
print(len(rows),"paired witnesses, hit and excess intervals and theorem labels passed;",sum(unresolved.values()),"zero-budget unresolved",dict(unresolved))
