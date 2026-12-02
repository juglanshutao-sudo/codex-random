"""Repeat the CG policy comparison at five budgets on new paired seeds."""
import argparse
import csv
import json
from pathlib import Path
import tempfile

import numpy as np

from experiment import ARMS, run, write_csv

CAPS = (64, 128, 256, 500, 1000)
DRAWS = 10000


def load_rows(directory):
    with (directory / "runs.csv").open() as handle:
        return list(csv.DictReader(handle))


def paired_outcomes(rows):
    systems = {}
    for r in rows:
        key = tuple(int(r[k]) for k in ("grid", "spread", "seed"))
        if r["arm"] in systems.setdefault(key, {}):
            raise ValueError(f"duplicate run {key} {r['arm']}")
        systems[key][r["arm"]] = int(r["success"])
    if any(set(arms) != set(ARMS) for arms in systems.values()):
        raise ValueError("incomplete policy sets")
    return systems


def extremes(small, large):
    if small.keys() != large.keys() or not small:
        raise ValueError("budget extremes require the same nonempty system set")
    changes = {}
    for key in sorted(small):
        def effect(result):
            return result["early10"] - result["late1"]
        changes.setdefault(key[:2], []).append(effect(large[key]) - effect(small[key]))
    bootstrap = np.zeros(DRAWS)
    rng = np.random.default_rng(81723)
    for diffs in changes.values():
        diff = np.asarray(diffs)
        for start in range(0, DRAWS, 128):
            count = min(128, DRAWS - start)
            indices = rng.integers(0, diff.size, size=(count, diff.size))
            bootstrap[start:start+count] += diff[indices].mean(axis=1) / len(changes)
    return dict(effect_change_pp=100 * float(np.mean([np.mean(d) for d in changes.values()])),
                ci95_pp=np.quantile(100*bootstrap, [.025,.975]).tolist())


def study(dest):
    outcomes, summaries = {}, []
    for cap in CAPS:
        directory = dest / f"cap-{cap}"
        directory.mkdir()
        params = argparse.Namespace(grids=[16,32], spreads=[0,1,2,3], seed_start=32,
                                    seeds=32, cap=cap, tol=1e-5, bootstrap=DRAWS, trace="first")
        run(params, directory, apply_primary_rule=(cap == 500))
        rows = load_rows(directory)
        distribution = paired_outcomes(rows)
        outcomes[cap] = distribution
        numeric = json.loads((directory / "report.json").read_text())
        pairs = list(distribution.values())
        summary = dict(cap=cap, pairs=len(pairs), effect_pp=numeric["effect_pp"],
                       low_pp=numeric["ci95_pp"][0], high_pp=numeric["ci95_pp"][1])
        for early, late, label in [(1,1,"both_pass"), (1,0,"early_only"),
                                   (0,1,"late_only"), (0,0,"both_fail")]:
            summary[label] = sum(p["early10"] == early and p["late1"] == late for p in pairs)
        for arm in ARMS:
            cases = [r for r in rows if r["arm"] == arm]
            summary[arm+"_pass"] = sum(int(r["success"]) for r in cases)
            summary[arm+"_capped"] = sum(r["stop"].startswith("budget") for r in cases)
        summaries.append(summary)
    write_csv(dest / "budgets.csv", summaries)
    change = extremes(outcomes[CAPS[0]], outcomes[CAPS[-1]])
    (dest / "extremes.json").write_text(json.dumps(dict(low_cap=CAPS[0], high_cap=CAPS[-1],
                 paired_systems=len(outcomes[CAPS[0]]), draws=DRAWS, **change), indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new directory")
    args = parser.parse_args()
    dest = args.out.resolve()
    if dest.exists():
        parser.error("destination exists")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".budget-", dir=dest.parent) as temp:
        stage = Path(temp) / "data"
        stage.mkdir()
        study(stage)
        if dest.exists():
            parser.error("destination appeared during run")
        stage.rename(dest)
