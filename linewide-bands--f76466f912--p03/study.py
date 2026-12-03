"""Reproduce the prespecified experiment and its trial-level evidence."""
import argparse
import csv
import json
from pathlib import Path
import platform

import numpy as np
import scipy

from bands import Design, example, generate, summarize, values_for


CASES = [(n,"even","gaussian",.95) for n in (6,12,24,120)] + [
    (12,"even","gaussian",.90),(12,"leverage","gaussian",.95),
    (12,"even","student3",.95),(12,"leverage","student3",.95),
    (12,"even","hetero",.95),(12,"leverage","hetero",.95)]
BOUNDS = [(f"radius_{r}",(-r,r)) for r in (.25,1,4)]
SEEDS = (128,9049)


def study(dest):
    dest.mkdir(parents=True,exist_ok=True)
    rows = []
    samples = {}
    for n,layout,law,level in CASES:
        d = Design.build(values_for(n,layout))
        key = f"n{n}-{layout}-{law}"
        for seed in SEEDS:
            raw,y,err = generate(d,law,seed,8000,include_error=True)
            # Level changes reuse identical responses; one copy of the evidence.
            case = f"{key}-{seed}"
            if case not in samples:
                np.savez_compressed(dest/(case+".npz"),stats=raw,x=d.x,first_y=y,first_error=err)
                samples[case] = example(d,y,raw[0],.95,[None,d.x.min(),d.x.max()],err)
            result = summarize(d,raw,level,law,0,BOUNDS)
            for row in result["domains"]:
                rows.append(dict(n=n,layout=layout,law=law,level=level,seed=seed,
                                 t_mean_width=result["mean_full_width_at_point"]["t"],
                                 WH_mean_width=result["mean_full_width_at_point"]["WH"],**row))
    with (dest/"counts.csv").open("w") as file:
        writer = csv.DictWriter(file,fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
        writer.writeheader()
        writer.writerows(rows)
    (dest/"examples.json").write_text(json.dumps(samples,indent=2)+"\n")
    (dest/"runtime.json").write_text(json.dumps(dict(python=platform.python_version(),
        numpy=np.__version__,scipy=scipy.__version__,seeds=SEEDS,reps=8000,
        columns=["a","b","s"],rng="numpy.default_rng/PCG64"),indent=2)+"\n")
    print(f"{len(CASES)} conditions x {len(SEEDS)} seeds x 8000 paired fits; {len(rows)} domain records")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out",type=Path)
    study(p.parse_args().out)
