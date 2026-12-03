"""Reproduce the preregistered density, collision and position-pair experiment."""
import argparse
import csv
import json
import random
from pathlib import Path
from statistics import mean

from fingerprint import index, match, winners

METHODS = ("winnow", "threshold", "periodic", "all")  # frozen V1 protocol
N=1024
K,W=3,7
RATES=(0,.25,.5,.75,.9,.99,1)


def sentence(seed,rate):
    rng=random.Random(seed)
    # Consume the same variates for every rate, even when replacing a word.
    tokens=[]
    for _ in range(N):
        draw,word=rng.random(),rng.randrange(10_000)
        tokens.append("the" if draw<rate else f"word{word}")
    return tokens


def study(out):
    out.mkdir()
    iid=[]
    raw=[]
    for seed in range(16):
        rng=random.Random(90000+seed)
        stream=rng.sample(range(1<<42),N)
        iid.append(len(set(winners(stream,W)))/N)
        for rate in RATES:
            left,right=(sentence(2*seed+d,rate) for d in (0,1))
            for bits in (8,64):
                for method in METHODS:
                    a,b=(index(x,K,W,bits,method) for x in (left,right))
                    result=match(a,b,0)
                    raw.append(dict(seed=seed,repetition=rate,bits=bits,method=method,
                                    tokens=N,grams=N-K+1,left_anchors=len(a.selected),
                                    right_anchors=len(b.selected),candidates=result["candidates"],
                                    verified=result["verified"],false_collisions=result["false_collisions"]))
    with (out/"replicates.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=raw[0]); writer.writeheader(); writer.writerows(raw)
    summary=[]
    for rate in RATES:
        for bits in (8,64):
            for method in METHODS:
                group=[r for r in raw if (r["repetition"],r["bits"],r["method"])==(rate,bits,method)]
                avg=mean((r["left_anchors"]+r["right_anchors"])/2 for r in group)
                summary.append(dict(repetition=rate,bits=bits,method=method,
                        anchors_per_1000_tokens=1000*avg/N,selected_per_kgram=avg/(N-K+1),
                        **{key:mean(r[key] for r in group) for key in ("candidates","verified","false_collisions")}))
    with (out/"means.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=summary[0]); writer.writeheader(); writer.writerows(summary)
    assert abs(mean(iid)-2/(W+1))<.02
    assert summary[-4]["selected_per_kgram"]>.95
    with (out/"iid.json").open("w") as f:
        json.dump(dict(note="distinct random ranks, sampled without replacement; ordering is uniform",
            n=N,w=W,seeds=list(range(90000,90016)),densities=iid,mean=mean(iid),
            asymptotic=2/(W+1),finite_mean=(1+(N-W)*2/(W+1))/N),f,indent=2)
        f.write("\n")
    print(f"{len(raw)} observations; random-rank mean density {mean(iid):.6f}; {out}")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True,help="new output directory")
    a=p.parse_args()
    try:
        study(a.out)
    except OSError as err:
        p.exit(2,f"study: {err}\n")
