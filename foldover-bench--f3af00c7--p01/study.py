"""Execute the fixed design in PREREG.md; write long-form raw data and summaries."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import fmean
from math import sqrt
from bench import design, augment, screening, geometry, matrix, validate_effects, responses
from oracle import verify


SCENES = {
    "R3": ({"D":"AB","E":"AC"}, "A", {"1":5,"BD":2,"CE":-0.5}),
    "R3-sign": ({"D":"-AB","E":"AC"}, "A", {"1":5,"A":1,"BD":2,"CE":-0.5}),
    "R4": ({"D":"ABC"}, "AB", {"1":5,"AB":0.5,"CD":1.5}),
    "null": ({"D":"AB","E":"AC"}, "A", {"1":5}),
}


def write_csv(path, records):
    with path.open("w",encoding="utf8",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=records[0],lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def run(out):
    out.mkdir(parents=True,exist_ok=True)
    raw, summary, checks = [], [], []
    groups = defaultdict(list)
    for scene,(generators,target,effects) in SCENES.items():
        spec = {"free":"ABC","generators":generators,"target":target,"effects":effects}
        names, rows, terms = design(spec)
        beta = validate_effects(spec,terms)
        j = terms.index(target)
        chosen = screening(names, rows, terms, target)[0]["flip"]
        plans = [("replicate",""), ("targeted", chosen), ("mirror","".join(names))]
        plans += [("blind",name) for name in names]
        for method, flip in [("original",""),*plans]:
            observed = rows if method=="original" else augment(rows,flip)
            x = matrix(observed,terms)
            info, _ = geometry(x,terms)
            deleted_rank = verify(x,terms,target,info)
            estimable = int(target in info["estimable"])
            checks.append(dict(scene=scene,method=method,flip=flip,target=target,runs=len(x),
                               rank=info["rank"],deleted_rank=deleted_rank,estimable=estimable))
            if method=="original":
                continue
            for sigma in (0,1,3):
                for seed in range(32):
                    y = responses(x,beta,sigma,seed)
                    value = sum(r[j]*v for r,v in zip(x,y))/len(x)
                    record = dict(scene=scene,method=method,flip=flip,noise_sd=sigma,seed=seed,
                                  runs=len(x),rank=info["rank"],target=target,estimable=estimable,
                                  truth=beta[j],estimate=value,error=value-beta[j])
                    raw.append(record)
                    groups[(scene,sigma,method)].append(record)
    for (scene,sigma,method), records in sorted(groups.items()):
        summary.append(dict(scene=scene,noise_sd=sigma,method=method,records=len(records),
                     mean_rank=fmean(r["rank"] for r in records),
                     estimable_rate=fmean(r["estimable"] for r in records),
                     bias=fmean(r["error"] for r in records),
                     rmse=sqrt(fmean(r["error"]**2 for r in records))))
    for name, data in [("raw",raw),("summary",summary),("oracle",checks)]:
        write_csv(out/(name+".csv"),data)
    print(f"{len(raw)} trial estimates, {len(summary)} summaries, {len(checks)} rank checks -> {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=Path("results"))
    run(parser.parse_args().out)
