"""Resolve population Brier regret into squared reliability and lost resolution."""
import argparse
from collections import defaultdict
import csv
import json
import math
from pathlib import Path
import statistics
import sys

from calibridge import SCENARIOS, SCORES, histogram, law, pav


def components(pred, mass, truth):
    """Group by actual reported probability, including ties on nonadjacent scores."""
    groups = defaultdict(list)
    for p, weight, q in zip(pred, mass, truth, strict=True):
        groups[p].append((weight, q))
    reliability = lost_resolution = 0.0
    for p, members in groups.items():
        total = math.fsum(w for w, _ in members)
        origin = members[0][1]
        group_truth = origin + math.fsum(w*(q-origin) for w,q in members) / total
        reliability += total * (p-group_truth)**2
        lost_resolution += math.fsum(w*(q-group_truth)**2 for w,q in members)
    regret = math.fsum(w*(q-p)**2 for p,w,q in zip(pred, mass, truth))
    if not math.isclose(regret, reliability+lost_resolution, abs_tol=1e-14):
        raise ArithmeticError("Brier decomposition identity failed")
    return {"regret":regret, "reliability":reliability, "lost_resolution":lost_resolution}


def monotone_floor(mass, truth):
    """Population lower bound for every nondecreasing forecast on the known grid."""
    if all(a <= b for a,b in zip(truth, truth[1:])):
        return 0.0
    fit = pav(mass, [w*q for w,q in zip(mass, truth)])
    return components(fit, mass, truth)["regret"]


def fit_counts(path, plan):
    sets = defaultdict(dict)
    with path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            key = (row["scenario"], int(row["n_fit"]), int(row["seed"]))
            i, n, h = (int(row[field]) for field in ("level","fit_n","fit_ones"))
            if not 0 <= h <= n or not 0 <= i < len(SCORES) or i in sets[key]:
                raise ValueError(f"invalid or duplicate score count for {key}, level {i}")
            sets[key][i] = (n,h)
    expected = {(s,n,k) for s in plan["scenarios"] for n in plan["fit_sizes"]
                for k in plan["seeds"]}
    if not expected or set(sets) != expected or set(plan["scenarios"]) - set(SCENARIOS):
        raise ValueError("groups.csv conditions disagree with design.json")
    for key, cells in sets.items():
        if len(cells) != len(SCORES) or sum(n for n,_ in cells.values()) != key[1]:
            raise ValueError(f"incomplete fit counts for {key}")
        yield key, tuple(zip(*(cells[i] for i in range(len(SCORES)))))


def analyze(run):
    plan = json.loads((run / "design.json").read_text(encoding="utf-8"))
    if (plan["schema"],plan["grid_points"],plan["fixed_width_bins"]) != (1,len(SCORES),8):
        raise ValueError("unsupported score grid, data schema or reference bin count")
    rows = []
    for (scene, size, seed), (counts, hits) in fit_counts(run/"groups.csv", plan):
        mass, truth = law(scene, True)
        forecasts = {"identity": SCORES, "bins": histogram(counts, hits), "pav": pav(counts, hits)}
        if scene == "folded":
            for nbins in (7, 9):
                forecasts[f"bins_{nbins}"] = histogram(counts,hits,nbins)
        floor = monotone_floor(mass, truth)
        for method, predicted in forecasts.items():
            rows.append({"scenario":scene, "n_fit":size, "seed":seed, "method":method,
                         **components(predicted, mass, truth), "monotone_floor":floor})
    return rows


def summarize(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["scenario"],row["n_fit"],row["method"]].append(row)
    averages = []
    for (scene,size,method), group in groups.items():
        means = {field:statistics.mean(r[field] for r in group)
                 for field in ("regret","reliability","lost_resolution","monotone_floor")}
        averages.append({"scenario":scene, "n_fit":size, "method":method,
                         "n_seeds":len(group), **means})
    return averages


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="experiment directory containing groups.csv and design.json")
    parser.add_argument("--per-seed", action="store_true", help="emit all individual fits")
    args = parser.parse_args()
    try:
        rows = analyze(args.run)
    except (OSError, ValueError, KeyError, csv.Error) as exc:
        parser.exit(2, f"decompose: {exc}\n")
    if not args.per_seed:
        rows = summarize(rows)
    writer = csv.DictWriter(sys.stdout, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


if __name__ == "__main__":
    main()
