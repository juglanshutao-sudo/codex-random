"""Independent single-day Monte Carlo with sorted arrays, plus quadrature refinement."""
import csv
from pathlib import Path
import argparse
from math import ceil, sqrt

import numpy as np
from transition import expected

CASES = [(19,0,3),(49,0,3),(49,7,3),(49,24,3),(49,49,3),
         (49,7,1),(199,175,3),(199,7,1)]


def verify(destination):
    destination.parent.mkdir(parents=True,exist_ok=True)
    rng=np.random.Generator(np.random.PCG64(81043))
    paths=65536
    with destination.open("w",encoding="utf-8",newline="") as f:
        out=csv.writer(f,lineterminator="\n")
        out.writerow(("window","high_scores","new_scale","paths","metric","analytic","sample","mc_se","z"))
        largest=0.
        for w,high,current in CASES:
            measures=[]
            for _ in range(paths//1024):
                draws=np.abs(rng.normal(size=(1024,w)))
                draws[:,:high] *= 3
                cutoff=np.sort(draws,axis=1)[:,ceil(.9*(w+1))-1]
                y=rng.normal(scale=current,size=1024)
                lower,upper=-cutoff,cutoff
                width=upper-lower
                score=width+20*np.maximum(lower-y,0)+20*np.maximum(y-upper,0)
                measures.append(np.column_stack(((y>=lower)&(y<=upper),width,score)))
            data=np.concatenate(measures)
            benchmark=expected(w,high,current)
            for i,m in enumerate(("coverage","width","score")):
                mean=data[:,i].mean()
                se=data[:,i].std(ddof=1)/sqrt(paths)
                z=(mean-benchmark[i])/se
                largest=max(largest,abs(z))
                out.writerow((w,high,current,paths,m,benchmark[i],mean,se,z))

    errors=np.zeros(3)
    cells=0
    for w in (19,49,199):
        for h in range(w+1):
            for current in (1,3):
                baseline=np.array(expected(w,h,current,256))
                refined=np.array(expected(w,h,current,384))
                errors=np.maximum(errors,np.abs(baseline-refined))
                cells+=1
    print(f"Comparisons of 256 vs 384 quadrature nodes: {cells} configurations.")
    print("Max absolute difference, coverage/width/interval score:",*[f"{v:.3g}" for v in errors])
    print(f"Independent simulation: {len(CASES)} configurations × {paths} new draws; "
          f"max |standardized difference| across 24 means {largest:.3f}.")
    if np.any(errors > 1e-8) or largest > 5:
        raise AssertionError("quadrature or independent simulation witness failed")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    verify(parser.parse_args().output)
