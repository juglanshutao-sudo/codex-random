"""Fixed-observation calibration and anchor placement experiments."""
import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path

from experiment import check_witness, count_coverage, require
from phase import solve


LAYOUTS = {
    "ends": [0, 36],
    "early_cluster": [0, 1, 2, 3, 36],
    "near_gaps": [0, 9, 16, 27, 36],
    "spread": [0, 5, 13, 25, 36],
}
SPEEDS = [4, 6, 7, 8, 12, 16, 24]
ERRORS = [0, 1, 2, 3, 4, 5]
COUNTS = ["records", "samples", "rejected", "truth_tuple_feasible", "wrong_singleton_records",
          "excluded_without_wrong_singleton", "unique_records", "wrong_unique_records",
          "covered_samples", "singleton_samples", "wrong_singleton_samples"]


def tuple_conflict(data, labels):
    """Intersect fixed-branch noise bands and test all Lipschitz endpoint pairs."""
    t, p, v, e = (data[k] for k in ("times", "period", "speed", "error"))
    anchors = dict(data["anchors"])
    bands = []
    for i, (y, k) in enumerate(zip(data["wrapped"], labels)):
        center = y + k * p
        lo, hi = center - e, center + e
        if i in anchors:
            lo, hi = max(lo, anchors[i]), min(hi, anchors[i])
        bands.append((lo, hi))
    worst = None
    for i, (lo, _) in enumerate(bands):
        for j, (_, hi) in enumerate(bands):
            budget = v * abs(t[i] - t[j])
            excess = lo - hi - budget
            if excess > 0 and (worst is None or excess > worst["excess"]):
                worst = dict(lower_index=i, lower=lo, upper_index=j, upper=hi,
                             speed_budget=budget, excess=excess)
    return worst


def measure(data, truth):
    sol = solve(data)
    for witness in sol["witnesses"]:
        check_witness(data, witness)
    options = sol["labels"]
    covered = count_coverage(truth, options)
    wrong = [i for i, (k, choices) in enumerate(zip(truth, options)) if len(choices) == 1 and k not in choices]
    conflict = tuple_conflict(data, truth)
    rejected = sol["status"] == "infeasible"
    if conflict is None:
        require(not rejected and covered == len(truth) and not wrong, "joint and marginal checks disagree")
        outcome = "truth_tuple_feasible"
    elif rejected:
        outcome = "rejected"
    elif wrong:
        outcome = "wrong_singleton_records"
    else:
        outcome = "excluded_without_wrong_singleton"
    return dict(status=sol["status"], outcome=outcome, covered_samples=covered,
                singleton_samples=sum(len(choices) == 1 for choices in options),
                wrong_singleton_indices=wrong, feasible_labels=options, true_tuple_conflict=conflict)


def hand_cases():
    # Both examples deliberately violate a single declared bound. Positive ground truth and
    # negative feasible witnesses share the same two wrapped readings.
    cases = []
    for kind, x, nominal, tight in [("speed", [0, 6], (6, 0), (4, 0)),
                                     ("error", [0, 5], (5, 1), (5, 0))]:
        for label, (v, e) in [("nominal", nominal), ("tight", tight)]:
            data = dict(period=10, speed=v, error=e, times=[0, 1], wrapped=[0, 6], anchors=[[0, 0]])
            result = measure(data, [0, 0])
            expected = "truth_tuple_feasible" if label == "nominal" else "wrong_singleton_records"
            require(result["outcome"] == expected, f"{kind} boundary example failed")
            cases.append(dict(kind=kind, declaration=label, input=data, true_angles=x, true_labels=[0, 0],
                              witness=solve(data)["witnesses"], **result))
    return cases


def runs(base, seed, layout, v, e):
    data = base["input"].copy()
    t = data["times"]
    data.update(anchors=[[t.index(i), base["true_angles"][t.index(i)]] for i in LAYOUTS[layout]],
                speed=v, error=e)
    return dict(seed=seed, layout=layout, speed=v, error=e, **measure(data, base["true_labels"]))


def sum_group(group):
    counts = dict.fromkeys(COUNTS, 0)
    for row in group:
        counts["records"] += 1
        counts["samples"] += len(row["feasible_labels"])
        counts[row["outcome"]] += 1
        counts["unique_records"] += row["status"] == "unique"
        counts["wrong_unique_records"] += row["status"] == "unique" and bool(row["wrong_singleton_indices"])
        counts["covered_samples"] += row["covered_samples"]
        counts["singleton_samples"] += row["singleton_samples"]
        counts["wrong_singleton_samples"] += len(row["wrong_singleton_indices"])
    return counts


def write_evidence(source, out):
    with source.open(encoding="utf-8") as f:
        base_rows = [r for r in map(json.loads, f)
                     if (r["cadence"], r["error"], r["anchors"]) == ("dropouts", 2, "ends")]
    require(sorted(r["seed"] for r in base_rows) == list(range(811, 835)), "incomplete fixed-observation panel")
    out.mkdir(parents=True, exist_ok=True)
    groups = defaultdict(list)
    transitions = 0
    marginal_checks = 0
    with (out / "sensitivity.jsonl").open("w", encoding="utf-8") as stream:
        for base in base_rows:
            seed = base["seed"]
            grid = {}
            for v in SPEEDS:
                for e in ERRORS:
                    row = runs(base, seed, "ends", v, e)
                    grid[v, e] = row["feasible_labels"]
                    groups["ends", v, e].append(row)
                    print(json.dumps(row, separators=(",", ":")), file=stream)
            for layout in ("early_cluster", "near_gaps", "spread"):
                row = runs(base, seed, layout, 8, 2)
                groups[layout, 8, 2].append(row)
                print(json.dumps(row, separators=(",", ":")), file=stream)
            for i, v in enumerate(SPEEDS):
                for j, e in enumerate(ERRORS):
                    previous = []
                    if i:
                        previous.append(grid[SPEEDS[i - 1], e])
                    if j:
                        previous.append(grid[v, ERRORS[j - 1]])
                    for before in previous:
                        after = grid[v, e]
                        require(all(set(a).issubset(b) for a, b in zip(before, after)),
                                f"relaxation lost labels for seed={seed}, v={v}, e={e}")
                        transitions += 1
                        marginal_checks += len(after)
    with (out / "sensitivity.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["layout", "speed", "error", *COUNTS])
        for key, group in groups.items():
            summary = sum_group(group)
            writer.writerow([*key, *(summary[k] for k in COUNTS)])
    boundary = dict(speeds=SPEEDS, errors=ERRORS, layouts=LAYOUTS, checked_grid_edges=transitions,
                    checked_marginal_inclusions=marginal_checks, boundary_examples=hand_cases())
    (out / "boundaries.json").write_text(json.dumps(boundary, indent=2) + "\n", encoding="utf-8")
    print(f"{sum(map(len, groups.values()))} calibration/layout trials; "
          f"{transitions} grid edges; {marginal_checks} marginal inclusions")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    evidence = Path(__file__).parent / "evidence"
    parser.add_argument("--source", type=Path, default=evidence / "trials.jsonl")
    parser.add_argument("--out", type=Path, default=evidence)
    args = parser.parse_args()
    write_evidence(args.source, args.out)
