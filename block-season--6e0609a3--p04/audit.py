"""Recalculate coverage counts, widths and paired differences using only saved raw rows."""
from argparse import ArgumentParser
from collections import defaultdict
import csv
import gzip
import json
from math import isclose, isfinite
from pathlib import Path
from statistics import mean, stdev


def require(condition, detail):
    if not condition:
        raise ValueError(f"evidence mismatch: {detail}")


def audit(root):
    settings = json.loads((root / "settings.json").read_text())
    trials = settings["trials"]
    groups = defaultdict(dict)
    with gzip.open(root / "trials.csv.gz", "rt", newline="") as raw:
        for row in csv.DictReader(raw):
            key = (int(row["n"]), float(row["rho"]), row["method"], int(row["length"]))
            trial = int(row["trial"])
            require(trial not in groups[key], (key,trial,"duplicate"))
            lo, hi, avg, se = (float(row[k]) for k in ("lower","upper","mean","conditional_se"))
            require(all(map(isfinite, (lo, hi, avg, se))) and lo <= hi and se >= 0, (key,trial,"endpoints"))
            groups[key][trial] = (int(lo <= 0 <= hi), hi-lo, avg, se)
    expected = {(n,r,m,k) for n in settings["sizes"] for r in settings["rho"]
                for m,k in settings["methods"] + [["oracle",0]]}
    require(expected == groups.keys(), "missing or unexpected group")
    seen = set()
    with (root / "summary.csv").open() as file:
        for row in csv.DictReader(file):
            key = (int(row["n"]),float(row["rho"]),row["method"],int(row["length"]))
            require(key not in seen, "duplicate summary")
            seen.add(key)
            data = groups[key]
            require(set(data)==set(range(trials)), (key,"trial range"))
            hits, widths, means, ses = zip(*data.values())
            expected_values = dict(coverage=mean(hits),covered=sum(hits),width=mean(widths),
                                   mean_se=mean(ses),empirical_se=stdev(means))
            for col, val in expected_values.items():
                require(isclose(float(row[col]), val, abs_tol=1e-12), (key,col))
    require(seen==expected, "summary groups")
    compared = set()
    with (root / "paired.csv").open() as file:
        for r in csv.DictReader(file):
            n, rho = int(r["n"]), float(r["rho"])
            contrast = r["contrast"]
            ref_method, ref_len = {"moving8_minus_iid":("iid",1),
                                   "moving8_minus_fixed8":("fixed",8)}[contrast]
            group = (n,rho,contrast)
            require(group not in compared, "duplicate contrast")
            compared.add(group)
            a,b = groups[n,rho,"moving",8], groups[n,rho,ref_method,ref_len]
            diff = [a[t][0]-b[t][0] for t in range(trials)]
            require(diff.count(1)==int(r["gain"]) and diff.count(-1)==int(r["loss"]), group)
            require(isclose(mean(diff),float(r["difference"]),abs_tol=1e-12), group)
    require(len(compared)==len(settings["sizes"])*len(settings["rho"])*2, "contrast count")
    require(sum(map(len,groups.values()))==settings["raw_rows"], "raw row count")
    print(f"PASS: {len(groups)} groups, {settings['raw_rows']} individual intervals, {len(compared)} paired contrasts.")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    audit(parser.parse_args().results)
