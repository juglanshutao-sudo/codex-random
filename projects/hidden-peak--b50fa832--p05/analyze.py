"""Summarize raw records and write representative trace fixtures."""
import argparse
import csv
import gzip
import json
from collections import defaultdict
from math import exp, log, sqrt
from pathlib import Path
from statistics import mean, median, variance

from experiment import trace

Z = 1.959963984540054


def read_csv(directory, name):
    with gzip.open(directory/(name+".csv.gz"), "rt", newline="") as handle:
        yield from csv.DictReader(handle)


def wilson(k, n):
    p = k / n
    d = 1 + Z ** 2 / n
    center = (p + Z ** 2 / (2*n)) / d
    radius = Z / d * sqrt(p*(1-p)/n + Z**2/(4*n*n))
    return max(0, center-radius), min(1, center+radius)


def summarize(rows):
    n = len(rows)
    bad = sum(int(r["bad"]) for r in rows)
    false = [int(r["false_success"]) for r in rows if r["false_success"]]
    hit = [int(r["hit"]) for r in rows if r["hit"]]
    errs = sorted(float(r["abs_error"]) for r in rows)
    info = dict(n=n, mean_calls=mean(int(r["calls"]) for r in rows),
                bad=bad, bad_rate=bad/n, mae=mean(errs), median_error=median(errs),
                p90_error=errs[(9*n+9)//10-1], exhausted=sum(r["status"]=="budget" for r in rows),
                miss_rate=1-mean(hit) if hit else None)
    lo, hi = wilson(bad, n)
    info.update(bad_low=lo, bad_high=hi, false_count=None, false_rate=None,
                false_low=None, false_high=None)
    if false:
        total = sum(false)
        lo, hi = wilson(total, n)
        info.update(false_count=total, false_rate=total/n, false_low=lo, false_high=hi)
    return info


def paired(by_width):
    """Fixed width allocation; rows within widths are independent pairs."""
    pairs = [list(group.values()) for group in by_width.values()]
    p, s = [mean(mean(i[m] for i in group) for group in pairs) for m in ("plain","scout32")]
    def se(transform):
        return sqrt(sum(variance(transform(i) for i in g)/len(g) for g in pairs))/len(pairs)
    diff = s-p
    diff_se = se(lambda i: i["scout32"]-i["plain"])
    log_se = se(lambda i: i["scout32"]/s-i["plain"]/p)
    ratio = s/p
    return dict(plain=p, scout32=s, difference=diff,
                difference_ci95=[diff-Z*diff_se, diff+Z*diff_se], risk_ratio=ratio,
                ratio_ci95=[exp(log(ratio)-Z*log_se),exp(log(ratio)+Z*log_se)],
                threshold=0.5, target_met=(ratio <= .5),
                plain_only=sum(i["plain"] and not i["scout32"] for g in pairs for i in g),
                scout_only=sum(i["scout32"] and not i["plain"] for g in pairs for i in g))


def analyze(directory):
    descriptions = {c["id"]:c for c in read_csv(directory, "cases")}
    groups = defaultdict(list)
    by_width = defaultdict(lambda: defaultdict(dict))
    counts = defaultdict(int)
    hit_bad_example = None
    for row in read_csv(directory, "trials"):
        c = descriptions[row["id"]]
        cap, method, split = int(row["cap"]), row["method"], c["split"]
        denom = round(1/float(c["width"])) if float(c["width"]) else 0
        peaks = len(json.loads(c["centers"]))
        key = (split, denom, c["shape"], peaks, c["slope"], cap, method)
        groups[key].append(row)
        counts[split] += 1
        if split=="primary" and cap==129 and method in ("plain","scout32"):
            by_width[denom][c["id"]][method] = int(row["false_success"])
            if method=="scout32" and row["hit"]=="1" and row["false_success"]=="1" and not hit_bad_example:
                hit_bad_example = c["id"]
    summaries=[]
    for key, rows in sorted(groups.items()):
        split, denom, shape, peaks, slope, cap, method = key
        info=summarize(rows)
        summaries.append(dict(split=split, denominator=denom, shape=shape, peaks=peaks,
                              slope=slope, cap=cap, method=method, **info))
    with (directory/"summary.csv").open("w", newline="") as f:
        writer=csv.DictWriter(f, summaries[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(summaries)
    primary = paired(by_width)
    report=dict(cases=len(descriptions), rows_by_split=counts, primary=primary,
                hit_but_false_example=hit_bad_example)
    (directory/"result.json").write_text(json.dumps(report,indent=2)+"\n")
    examples=[("stress-128-6","scout32"),("stress-128-6","force-scout32"),
              ("stress-128-0","scout32"),("control-cubic","plain")]
    if hit_bad_example:
        examples.append((hit_bad_example,"scout32"))
    (directory/"traces.json").write_text(json.dumps([trace(i,m,129) for i,m in examples],
                                                    separators=(",",":"))+"\n")
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("evidence"))
    analyze(parser.parse_args().out)
