"""Compare exact arc calibration to the original paired trials."""
import argparse
import csv
import math
from pathlib import Path

import numpy as np

from bands import Design, summarize
from calibration import arc_width, calibrated, constants, coverage
from study import BOUNDS, CASES, SEEDS


def write_rows(path, rows):
    with path.open("w") as file:
        fields = list(dict.fromkeys(key for row in rows for key in row))
        writer = csv.DictWriter(file,fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def run(dest):
    dest.mkdir(parents=True,exist_ok=True)
    frozen = Path(__file__).parent/"evidence/v1"
    rows = []
    for n,layout,law,level in CASES:
        for seed in SEEDS:
            key = f"n{n}-{layout}-{law}-{seed}"
            with np.load(frozen/(key+".npz")) as sample:
                d = Design.build(sample["x"])
                intervals = BOUNDS+[("asymmetric",(-.5,2)),("right_ray",(1,math.inf))]
                result = summarize(d,sample["stats"],level,law,0,intervals)
            for row in result["domains"]:
                rows.append(dict(source=key,n=n,layout=layout,law=law,level=level,seed=seed,**row))
    write_rows(dest/"paired.csv",rows)
    limits = []
    for df in [1,4,10,22,118,1000000,math.inf]:
        t,wh = constants(df,.95)
        for r in [0,.25,1,4,math.inf]:
            width = arc_width(-r,r)
            k = calibrated(df,.95,width)
            limits.append(dict(df=df,radius=r,angle=width,t=t,WH=wh,restricted=k,
                exact_t=coverage(t,df,width),exact_WH=coverage(wh,df,width),
                exact_restricted=coverage(k,df,width),width_over_WH=k/wh))
    write_rows(dest/"limits.csv",limits)
    print(f"{len(rows)} paired records; {len(limits)} analytical endpoint/df combinations")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    run(parser.parse_args().output)
