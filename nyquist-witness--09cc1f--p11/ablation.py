"""2×2 follow-up: open-pole anchors × response refinement, at matched actual cost."""
import argparse
import csv
import gzip
import io
import json
from collections import Counter, defaultdict
from pathlib import Path

from experiment import systems
from nyquist import METHODS, estimate, reference, score
from run import table

OUTCOMES = ("correct","wrong","undecided")
BUDGETS = (24,48,96)
SEEDS = (27411,27412)


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    counts = defaultdict(Counter)
    cells = defaultdict(Counter)
    raw = []
    for seed in SEEDS:
        for block,w,a,zeta,ratio,kcrit,k,low,radius,loop in systems(seed):
            for budget in BUDGETS:
                estimates = [estimate(loop,k,low,radius,budget,method)[0] for method in METHODS]
                assert all(r["evaluations"] == budget for r in estimates)
                truth = reference(loop,k)
                assert truth == (2 if ratio > 1 else 0)
                for r in estimates:
                    method = r["method"]
                    result = score(r,truth)
                    counts[seed,"all",budget,method][result] += 1
                    if zeta<=.01 and ratio>1:
                        counts[seed,"primary",budget,method][result] += 1
                    cells[seed,zeta,ratio,budget,method][result] += 1
                    raw.append(dict(seed=seed,block=block,omega=w,a=a,zeta=zeta,ratio=ratio,kcrit=kcrit,
                                    numerator="[1]", denominator=json.dumps(loop.d.tolist()),omega_min=low,
                                    radius=radius,**r,reference_z=truth,outcome=result))
    with (out/"trials.csv.gz").open("wb") as f:
        with gzip.GzipFile(fileobj=f,filename="",mode="wb",mtime=0) as compressed:
            with io.TextIOWrapper(compressed,encoding="utf-8",newline="") as stream:
                writer = csv.DictWriter(stream,fieldnames=list(raw[0]))
                writer.writeheader()
                writer.writerows(raw)
    summary = [dict(seed=s,group=g,budget=b,method=m,**{o:c[o] for o in OUTCOMES})
               for (s,g,b,m),c in counts.items()]
    table(out/"matrix.csv", summary, list(summary[0]))
    strata = [dict(seed=s,zeta=z,ratio=r,budget=b,method=m,**{o:c[o] for o in OUTCOMES})
              for (s,z,r,b,m),c in cells.items()]
    table(out/"cells.csv",strata,list(strata[0]))
    effects = []
    for seed in SEEDS:
        for group in ("primary","all"):
            for budget in BUDGETS:
                c = {m:counts[seed,group,budget,m]["correct"] for m in METHODS}
                n = sum(counts[seed,group,budget,"fixed"].values())
                plain = c["unanchored_adaptive"]-c["fixed"]
                anchored = c["adaptive"]-c["anchored_static"]
                effects.append(dict(seed=seed,group=group,budget=budget,n=n,
                    anchors_in_static=c["anchored_static"]-c["fixed"],
                    anchors_in_adaptive=c["adaptive"]-c["unanchored_adaptive"],
                    refine_without_anchors=plain,refine_with_anchors=anchored,
                    interaction_correct=anchored-plain))
    table(out/"effects.csv",effects,list(effects[0]))
    for s in SEEDS:
        print(f"seed={s} primary, budget=48, correct/wrong/undecided")
        for m in METHODS:
            v=counts[s,"primary",48,m]
            print(m, *(v[o] for o in OUTCOMES), sep="\t")
    print(f"{len(raw)} method outputs; {len(raw)//4} matched-cost quartets.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,default=Path("evidence/v3"))
    run(cli.parse_args().out)
