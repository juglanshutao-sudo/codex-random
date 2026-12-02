"""Prespecified paired experiment. Write raw measurements and summaries to OUT."""
import argparse
import csv
import json
import random
from pathlib import Path
from statistics import mean

from tandem import compare

LEVELS = (0, 1, 2, 4, 8)
SEEDS = range(3100, 3116)


def instance(seed):
    rng = random.Random(seed)
    groups = list("AABBCC")
    rng.shuffle(groups)
    jobs = [{"id": f"J{k+1}", "family": family, "m1": rng.randint(2, 14),
             "m2": rng.randint(2, 14)} for k, family in enumerate(groups)]
    setups = {m: {a: {b: (rng.randint(1, 3) if a != b else 0) for b in "ABC"}
                  for a in "ABC"} for m in ["m1", "m2"]}
    return {"jobs": jobs, "setup": setups}


def measure(shop_seed, level):
    report = compare(instance(shop_seed), level, 24, 47)
    row = {"shop_seed": shop_seed, "scale": level, "opt": report["exact"]["makespan"],
           "opt_order": " ".join(report["exact"]["witness"]), "opt_ties": report["exact"]["ties"],
           "exact_calls": report["exact"]["calls"]}
    for name, run in report["runs"].items():
        for field in ["start", "end", "start_makespan", "end_makespan", "calls", "gap_pct"]:
            value = run[field]
            row[f"{name}_{field}"] = " ".join(value) if isinstance(value, list) else value
    row["delta_pp"] = 100 * report["delta_time"] / row["opt"]
    return row


def summarize(rows):
    levels, reversals = [], []
    last_nonzero = None
    for scale in LEVELS:
        group = [r for r in rows if r["scale"] == scale]
        deltas = [r["delta_pp"] for r in group]
        delta = mean(deltas)
        levels.append({"scale": scale, "shops": len(group),
                       "johnson_mean_gap_pct": mean(r["johnson_gap_pct"] for r in group),
                       "family_mean_gap_pct": mean(r["family_gap_pct"] for r in group),
                       "mean_delta_pp": delta, "johnson_wins": sum(x < 0 for x in deltas),
                       "ties": deltas.count(0), "family_wins": sum(x > 0 for x in deltas)})
        if delta:
            if last_nonzero is not None and (delta > 0) != (last_nonzero[1] > 0):
                reversals.append([last_nonzero[0], scale])
            last_nonzero = scale, delta
    weak = levels[1]["mean_delta_pp"] < 0
    strong = levels[-1]["mean_delta_pp"] > 0
    return {"levels": levels, "sign_change_brackets": reversals,
            "weak_prediction_supported": weak, "strong_prediction_supported": strong,
            "joint_prediction_supported": weak and strong}


def write_experiment(out):
    rows = [measure(s, level) for s in SEEDS for level in LEVELS]
    if any(r["johnson_start_makespan"] != r["opt"] for r in rows if not r["scale"]):
        raise ValueError("zero-setup control failed")
    if any(r["johnson_calls"] != 24 or r["family_calls"] != 24 or r["exact_calls"] != 720 for r in rows):
        raise ValueError("evaluation count check failed")
    out.mkdir(parents=True, exist_ok=True)
    with (out / "paired.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (out / "summary.json").write_text(json.dumps(summarize(rows), indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    write_experiment(args.out)
