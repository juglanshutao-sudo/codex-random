"""Run interval sensitivity and paired pruning ablation on the original inputs."""
import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import mean

from experiment import FAMILIES, write
from shelf import solve

ROOT = Path(__file__).resolve().parent


def intervals(row):
    lower, upper = row["lower"], row["upper"]
    result = {}
    for name in ("ffd", "bfd"):
        count = len(row[name]["bins"])
        result[name] = {"excess": [count - upper, count - lower],
                        "hit": [int(count == lower), int(count <= upper)]}
    left = 9 * len(row["ffd"]["bins"])
    if left > 11 * upper + 6:
        raise ValueError("FFD exceeds the theorem for every possible optimum")
    if lower == upper:
        result["ffd_theorem"] = "verified_at_optimum"
    elif left <= 11 * lower + 6:
        result["ffd_theorem"] = "implied_by_interval"
    else:
        result["ffd_theorem"] = "inconclusive"
    return result


def summarize_intervals(rows):
    values = [intervals(r) for r in rows]
    out = {"cases": len(rows), "unresolved": sum(r["lower"] < r["upper"] for r in rows),
           "ffd_theorem": dict(Counter(v["ffd_theorem"] for v in values))}
    for name in ("ffd", "bfd"):
        out[name] = {"hits": [sum(v[name]["hit"][i] for v in values) for i in range(2)],
                     "mean_excess": [mean(v[name]["excess"][i] for v in values) for i in range(2)]}
    return out


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    original = [json.loads(line) for line in
                (ROOT / "evidence/cases.jsonl").read_text().splitlines()]
    results = {}
    with (out/"paired.jsonl").open("w", encoding="utf8") as raw:
        for name in FAMILIES:
            before = [row for row in original if row["family"] == name]
            after, limited = [], []
            for ref in before:
                cap, items = ref["capacity"], ref["items"]
                # Recompute V1 work, feasible witness and search outcome before comparison.
                classic = solve(cap, items, pruning="classic")
                if any(classic[k] != ref[k] for k in classic):
                    raise ValueError(f"baseline diverged on {name}/{ref['seed']}")
                fast = solve(cap, items, pruning="residual")
                if not (ref["lower"] == fast["lower"] == fast["upper"] == ref["upper"]):
                    raise ValueError("exact answers disagree")
                zero = solve(cap, items, 0, pruning="classic")
                after.append(fast)
                limited.append(zero)
                record = {"family": name, "seed": ref["seed"], "classic_nodes": ref["nodes"],
                          "residual_nodes": fast["nodes"], "pruned": fast["subset_pruned"],
                          "capacity": cap, "items": items, "lower": fast["lower"],
                          "upper": fast["upper"], "witness": fast["witness"],
                          "identical_witness": fast["witness"] == ref["witness"],
                          "zero_interval": [zero["lower"], zero["upper"]],
                          "zero_quality": intervals(zero)}
                raw.write(json.dumps(record, separators=(",", ":")) + "\n")
            results[name] = {"zero_budget_classic": summarize_intervals(limited),
                             "full_budget_residual": summarize_intervals(after),
                             "paired_cases": len(before),
                             "classic_nodes": sum(r["nodes"] for r in before),
                             "residual_nodes": sum(r["nodes"] for r in after),
                             "classic_max": max(r["nodes"] for r in before),
                             "residual_max": max(r["nodes"] for r in after),
                             "pruned_states": sum(r["subset_pruned"] for r in after),
                             "identical_witness": sum(a["witness"] == b["witness"]
                                                      for a,b in zip(before, after))}
    write(out/"ablation.json", results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    run(parser.parse_args().out)
