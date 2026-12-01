"""Reproduce the fixed independent follow-up study in evidence/v3/PROTOCOL.md."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import numpy as np

from experiment import FREQUENCIES, interval, trial, write_csv

ROOT = Path(__file__).resolve().parent
POLICIES = ("disagreement", "random", "alternating_edges")


def comparison(records, baseline):
    truth = np.array([float(row["true_frequency"]) for row in records])
    design = np.array([float(row["disagreement"]) for row in records])
    other = np.array([float(row[baseline]) for row in records])
    difference = design - other
    ci = interval(difference, truth)
    return {"design_rate": float(design.mean()), "baseline_rate":float(other.mean()),
            "gain": float(difference.mean()), "ci95": ci,
            "wins":int((difference>0).sum()), "losses":int((difference<0).sum()),
            "ties":int((difference==0).sum()),
            "per_truth_gain":{str(f):float(difference[truth==f].mean()) for f in FREQUENCIES}}


def pairs_from_main():
    pairs = {}
    with gzip.open(ROOT/"evidence/v1/trials.csv.gz","rt",newline="") as f:
        for row in csv.DictReader(f):
            if row["condition"] == "nominal":
                entry = pairs.setdefault(row["seed"], {"true_frequency":row["true_frequency"]})
                entry[row["policy"]] = float(row["correct_2"])
    return comparison([pairs[k] for k in sorted(pairs)], "alternating_edges")


def summarize(records):
    comparisons = {}
    for condition in ("nominal", "narrow"):
        group = [row for row in records if row["condition"] == condition]
        if sorted(int(r["seed"]) for r in group) != list(range(91000, 93048)):
            raise ValueError("incomplete holdout or duplicated seeds")
        comparisons[condition] = {p:comparison(group,p) for p in ("alternating_edges","random")}
    lo,hi = comparisons["nominal"]["alternating_edges"]["ci95"]
    decision = "positive" if lo>0 else "negative" if hi<0 else "undetermined"
    return {"primary_holdout_decision":decision,"holdout":comparisons,
            "exploratory_v1_edge_comparison":pairs_from_main()}


def run(out):
    out.mkdir(parents=True,exist_ok=True)
    records = []
    for condition in ("nominal","narrow"):
        for seed in range(91000,93048):
            rows = trial(seed,condition)
            item = {"condition":condition,"seed":seed,"true_frequency":rows[0]["true_frequency"]}
            item.update({r["policy"]:r["correct_2"] for r in rows if r["policy"] in POLICIES})
            records.append(item)
    write_csv(out/"pairs.csv",records)
    summary = summarize(records)
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    print(json.dumps(run(parser.parse_args().out),indent=2))
