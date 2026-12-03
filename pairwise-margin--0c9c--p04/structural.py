"""Exploratory follow-up: one exact zero, every k=3, N=6 margin pair and cell."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from experiment import oracle_groups
from margin import Infeasible, audit, bounds, read_case


def trace(t):
    return t[0]+t[4]+t[8]


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    counts = Counter()
    gaps = defaultdict(Counter)
    with (out/"structural.csv").open("w",newline="") as handle:
        writer = csv.writer(handle,lineterminator="\n")
        writer.writerow(("rows","columns","zero","tables","min_hits","max_hits","base_worst",
            "span_base_worst","optimal_worst","span_base","best_cells"))
        labels = ["A","B","C"]
        for (r,c),original in sorted(oracle_groups(6).items()):
            for z in range(9):
                valid = [t for t in original if t[z]==0]
                case = read_case({"labels":labels,"actual":list(r),"predicted":list(c),
                    "cells":[{"actual":labels[z//3],"predicted":labels[z%3],"max":0}]})
                key = [" ".join(map(str,r))," ".join(map(str,c)),labels[z//3]+labels[z%3],len(valid)]
                if not valid:
                    try:
                        bounds(case)
                    except Infeasible:
                        counts["infeasible"]+=1
                        writer.writerow(key+[None]*7)
                        continue
                    raise RuntimeError("missed infeasible case")
                lo,hi = bounds(case)
                endpoints = (min(map(trace,valid)), max(map(trace,valid)))
                if (trace(lo),trace(hi)) != endpoints or lo not in valid or hi not in valid:
                    raise RuntimeError(f"invalid endpoints for {key}")
                report = audit(case)
                for idx,candidate in enumerate(report["all_candidates"]):
                    widths = defaultdict(list)
                    for t in valid:
                        widths[t[idx]].append(trace(t))
                    w = {v:max(b)-min(b) for v,b in widths.items()}
                    expected_max = max(w.values())
                    first = min(v for v in w if w[v]==expected_max)
                    if (candidate["worst_width"],candidate["possible_count_at_worst"],candidate["feasible_counts"]) != (expected_max,first,[min(w),max(w)]):
                        raise RuntimeError(f"invalid conditioned audit for {key},{idx}")
                b = report["max_diagonal_baseline"]["worst_width"]
                span = report["max_feasible_diagonal_span"]
                s = span["worst_width"]
                top = report["best_cells"]
                m = top[0]["worst_width"]
                kind = "restrictive" if len(valid)<len(original) else "redundant"
                counts[kind] += 1
                gaps[kind+"_margin"][b-m] += 1
                gaps[kind+"_feasible_span"][s-m] += 1
                writer.writerow(key+[*endpoints,b,s,m,span["actual"]+span["predicted"],
                    " ".join(x["actual"]+x["predicted"] for x in top)])
    report = {"cases":dict(counts),"baseline_minus_optimal":{k:dict(sorted(v.items())) for k,v in gaps.items()}}
    (out/"structural_summary.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    run(parser.parse_args().output)
