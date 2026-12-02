"""Measure the effect of shared noise and compare with same-start null controls."""
import argparse
import csv
import gzip
import io
import json
import math
from pathlib import Path
import tempfile

from src.engine import Ring
from study import validate, write_csv

CONTRASTS = ("shared", "independent", "free_null", "jam_null")


def wilson(hits, count):
    """Two-sided 95% Wilson score interval for independent Bernoulli pairs."""
    z = 1.959963984540054
    p = hits / count
    denom = 1 + z*z/count
    center = (p + z*z/(2*count)) / denom
    radius = z / denom * math.sqrt(p*(1-p)/count + z*z/(4*count*count))
    return max(0.,center-radius), min(1.,center+radius)


def run(source, out):
    config = json.loads((source/"config.json").read_text())
    densities = validate(config)
    count = config["seeds"]
    if config["seed_start"] + 2*count > 2**64:
        raise ValueError("no room for a second disjoint seed range")
    baseline = {}
    with gzip.open(source/"trials.csv.gz","rt",newline="") as fp:
        for row in csv.DictReader(fp):
            if row["model"] == "deterministic":
                continue
            key = (int(row["length"]),row["requested_density"],row["model"],int(row["seed"]),
                   int(row["horizon"]),row["window"])
            if key in baseline:
                raise ValueError(f"duplicate primary row {key}")
            baseline[key] = int(row["free_distance"]), int(row["jam_distance"])

    engine = Ring()
    groups = {}
    output = out/"noise-trials.csv.gz"
    with output.open("wb") as raw, gzip.GzipFile(filename="",fileobj=raw,mode="wb",mtime=0) as gz, io.TextIOWrapper(gz,encoding="utf-8",newline="") as fp:
        w = csv.writer(fp)
        w.writerow(["length","cars","density","model","base_seed","new_seed","horizon","window",
                    "steps","base_free","base_jam","new_free","new_jam"])
        for length in config["lengths"]:
            for density in densities:
                cars = int(length * density)
                for model, stopped in [("standard",config["moving_p"]),("slow",config["stopped_p"])]:
                    for i in range(count):
                        base_seed = config["seed_start"] + i
                        new_seed = base_seed + count
                        accumulated = []
                        for clustered in (False, True):
                            distances, _ = engine.run(length,cars,config["vmax"],max(config["horizons"]),
                                                      new_seed,config["moving_p"],stopped,clustered)
                            accumulated.append(distances.cumsum())
                        for h in config["horizons"]:
                            for window, width in (("prefix",h),("tail",config["tail"])):
                                a,b = baseline.pop((length,str(density),model,base_seed,h,window))
                                c,d = (int(v[h-1] - (v[h-width-1] if h>width else 0)) for v in accumulated)
                                w.writerow((length,cars,str(density),model,base_seed,new_seed,h,window,width,a,b,c,d))
                                for name, diff in zip(CONTRASTS,(a-b,a-d,a-c,b-d)):
                                    key = (length,str(density),model,h,window,name)
                                    groups.setdefault(key,[]).append(diff / (length * width))
    if baseline:
        raise ValueError("unexpected primary rows for supplied design")
    rows = []
    for (length,density,model,h,window,name), values in groups.items():
        hits = sum(abs(x) > config["threshold"] for x in values)
        lo, hi = wilson(hits,count)
        rows.append(dict(length=length,density=density,model=model,horizon=h,window=window,
                         contrast=name,mean=sum(values)/count,n=count,n_above=hits,rate=hits/count,
                         rate_low=lo,rate_high=hi))
    write_csv(out/"noise-summary.csv",list(rows[0]),rows)
    print(f"{len(groups)*count//4} source pairs, {len(rows)} condition contrasts")
    print(f"Complementary seeds {config['seed_start']+count} to {config['seed_start']+2*count-1}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--study",type=Path,required=True,help="completed study output directory")
    p.add_argument("--out",type=Path,required=True,help="new output directory")
    args = p.parse_args()
    if args.out.exists():
        p.error("output path already exists")
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as scratch:
        dest = Path(scratch)/"noise"
        dest.mkdir()
        try:
            run(args.study,dest)
        except (OSError, ValueError, KeyError) as exc:
            p.error(str(exc))
        dest.rename(args.out)


if __name__ == "__main__":
    main()
