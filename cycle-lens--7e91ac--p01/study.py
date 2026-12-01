"""Cycle Lens. Paired confidence-interval coverage for M/M/1 customer waits."""
import argparse
import csv
import hashlib
import json
import math
import random
import statistics
import tempfile
from collections import defaultdict
from pathlib import Path
from statistics import fmean, stdev

Z = statistics.NormalDist().inv_cdf(.975)
DEFAULT_SEED = 2026120101
DEFAULT_LOADS = (.30, .75, .90)
DEFAULT_CYCLES = (32, 128, 512)


def cycles_from(draw_pair, count):
    """Return (customer count, sum of waits, sum of squared waits) per busy cycle."""
    completed = []
    for _ in range(count):
        wait = total = squares = 0.
        customers = 0
        while True:
            customers += 1
            total += wait
            squares += wait * wait
            service, gap = draw_pair()
            wait = max(0., wait + service - gap)
            if wait == 0.:
                completed.append((customers, total, squares))
                break
    return completed


def estimate(cycles, load):
    customers = sum(c for c, _, _ in cycles)
    total = math.fsum(r for _, r, _ in cycles)
    squares = math.fsum(q for _, _, q in cycles)
    center = total / customers
    k = len(cycles)
    residuals = [r - center*c for c, r, _ in cycles]
    reg_se = stdev(residuals) / (math.sqrt(k) * (customers/k))
    iid_se = math.sqrt(max(0., squares - total*center) / ((customers-1)*customers))
    truth = load / (1-load)
    result = {"customers": customers, "total_wait": total, "estimate": center,
              "longest_share": max(c for c, _, _ in cycles) / customers}
    for method, se in (("iid", iid_se), ("reg", reg_se)):
        low, high = center - Z*se, center + Z*se
        result.update({method+"_lo": low, method+"_hi": high,
                       method+"_hit": int(low <= truth <= high)})
    return result


def trial(seed, load, k, repeat):
    key = f"{seed}|{load.hex()}|{k}|{repeat}".encode()
    rng = random.Random(hashlib.sha256(key).digest())
    def independent_service_gap():
        return rng.expovariate(1.), rng.expovariate(load)
    return {"load": load, "cycles": k, "repeat": repeat,
            **estimate(cycles_from(independent_service_gap, k), load)}


def wilson(hits, total):
    p = hits / total
    factor = 1 + Z*Z/total
    midpoint = (p + Z*Z/(2*total))/factor
    half = Z * math.sqrt((p*(1-p) + Z*Z/(4*total))/total)/factor
    return (0. if hits == 0 else midpoint-half,
            1. if hits == total else midpoint+half)


def mean_bounds(values):
    center, se = fmean(values), stdev(values)/math.sqrt(len(values))
    return center-Z*se, center+Z*se


def summaries(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["load"], row["cycles"]].append(row)
    result = []
    for (load, k), group in sorted(groups.items()):
        truth = load/(1-load)
        n = len(group)
        entry = {"load":load, "cycles":k, "replicates":n, "truth":truth,
                 "mean_customers": fmean(v["customers"] for v in group),
                 "mean_longest_share": fmean(v["longest_share"] for v in group),
                 "bias": fmean(v["estimate"] for v in group)-truth}
        for method in ("iid", "reg"):
            hits = sum(v[method+"_hit"] for v in group)
            lo, hi = wilson(hits, n)
            entry.update({method+"_hits":hits, method+"_coverage":hits/n,
                          method+"_wilson_lo":lo, method+"_wilson_hi":hi,
                          method+"_mean_width":fmean(v[method+"_hi"]-v[method+"_lo"] for v in group)})
        diffs = [v["reg_hit"]-v["iid_hit"] for v in group]
        low, high = mean_bounds(diffs)
        entry.update({"reg_only":diffs.count(1), "iid_only":diffs.count(-1),
                      "paired_difference":fmean(diffs), "paired_lo":low, "paired_hi":high})
        # Separate zero-mean renewal identities from finite-sample ratio bias.
        for name, values, target in (
                ("cycle_length", [v["customers"]/k for v in group], 1/(1-load)),
                ("reward_residual", [(v["total_wait"]-truth*v["customers"])/k for v in group], 0.)):
            value = fmean(values)
            se = stdev(values)/math.sqrt(n)
            entry.update({name+"_mean":value, name+"_mcse":se, name+"_target":target})
        result.append(entry)
    return result


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def validate(loads, budgets, repeats):
    if not loads or any(not 0 < x < 1 for x in loads) or len(set(loads)) != len(loads):
        raise ValueError("loads must be distinct numbers strictly between zero and one")
    if not budgets or min(budgets) < 2 or len(set(budgets)) != len(budgets):
        raise ValueError("cycle budgets must be distinct integers of at least two")
    if repeats < 2:
        raise ValueError("at least two independent replicates are required")


def run(dest, loads, budgets, repeats, seed):
    validate(loads, budgets, repeats)
    if dest.exists():
        raise ValueError(f"output directory already exists: {dest}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as stage:
        staged = Path(stage) / "generated"
        staged.mkdir()
        config = {"seed":seed, "loads":list(loads), "cycles":list(budgets),
                  "replicates":repeats, "normal_quantile":Z, "format_version":1}
        rows = [trial(seed, load, k, i) for load in loads for k in budgets for i in range(repeats)]
        write_csv(staged/"trials.csv", rows)
        write_csv(staged/"cells.csv", summaries(rows))
        (staged/"design.json").write_text(json.dumps(config, indent=2)+"\n", encoding="utf8")
        staged.rename(dest)


def audit(dest, replay=False):
    config = json.loads((dest/"design.json").read_text(encoding="utf8"))
    loads, budgets, n = config["loads"], config["cycles"], config["replicates"]
    validate(loads, budgets, n)
    if config["normal_quantile"] != Z or config["format_version"] != 1:
        raise ValueError("unrecognized design constants")
    integer_fields = {"cycles", "repeat", "customers", "reg_hit", "iid_hit"}
    rows = []
    with (dest/"trials.csv").open(newline="", encoding="utf8") as file:
        for raw in csv.DictReader(file):
            row = {key: (int(val) if key in integer_fields else float(val)) for key, val in raw.items()}
            if not all(math.isfinite(v) for v in row.values()):
                raise ValueError("nonfinite trial")
            center = row["total_wait"]/row["customers"]
            if (center != row["estimate"] or center < 0 or row["customers"] < row["cycles"]
                    or not 1/row["cycles"] <= row["longest_share"] <= 1):
                raise ValueError("invalid customer count, estimate or cycle share")
            truth = row["load"]/(1-row["load"])
            for m in ("reg", "iid"):
                lo, hi = row[m+"_lo"], row[m+"_hi"]
                if (not lo <= center <= hi or
                        not math.isclose((hi+lo)*.5,center,abs_tol=1e-12) or
                        row[m+"_hit"] != int(lo <= truth <= hi)):
                    raise ValueError("interval or hit disagrees with target")
            if replay:
                regenerated = trial(config["seed"], row["load"], row["cycles"], row["repeat"])
                if regenerated != row:
                    raise ValueError(f"seed replay disagrees at load={row['load']}, "
                                     f"cycles={row['cycles']}, repeat={row['repeat']}")
            rows.append(row)
    keys = [(r["load"], r["cycles"], r["repeat"]) for r in rows]
    expected = {(load,k,i) for load in loads for k in budgets for i in range(n)}
    if len(keys) != len(expected) or set(keys) != expected:
        raise ValueError("missing, duplicate or unexpected trial coordinates")
    with tempfile.TemporaryDirectory() as scratch:
        fresh = Path(scratch)/"cells.csv"
        write_csv(fresh, summaries(rows))
        if fresh.read_bytes() != (dest/"cells.csv").read_bytes():
            raise ValueError("summary differs from raw trials")
    return len(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    run_parser = sub.add_parser("run", help="simulate all design cells into a new directory")
    run_parser.add_argument("--loads", type=float, nargs="+", default=DEFAULT_LOADS)
    run_parser.add_argument("--cycles", type=int, nargs="+", default=DEFAULT_CYCLES)
    run_parser.add_argument("--replicates", type=int, default=800)
    run_parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    audit_parser = sub.add_parser("audit", help="validate trial arithmetic, keys and summaries")
    audit_parser.add_argument("--replay", action="store_true", help="regenerate each row from the recorded seed")
    for p in (run_parser, audit_parser):
        p.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "run":
            run(args.out,args.loads,args.cycles,args.replicates,args.seed)
        count = audit(args.out, replay=getattr(args, "replay", False))
    except (OSError, ValueError, KeyError, ZeroDivisionError) as exc:
        parser.exit(2, f"cycle-lens: {exc}\n")
    mode = "seed replay" if getattr(args, "replay", False) else "structural audit"
    print(f"{mode}: verified {count} paired trials in {args.out}")


if __name__ == "__main__":
    main()
