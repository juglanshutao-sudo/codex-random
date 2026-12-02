"""Derive the post-review penalty decomposition from the frozen experiment tables."""
import csv
import json
from pathlib import Path


def audit(evidence):
    frontiers = {}
    for line in (evidence / "frontiers.jsonl").read_text().splitlines():
        case = json.loads(line)
        if case["model"] == "mixed":
            frontiers[case["id"]] = [(p["makespan"], p["peak"]) for p in case["frontier"]]
    scores = {}
    with (evidence / "measurements.csv").open() as f:
        for row in csv.DictReader(f):
            key = row["graph"]
            if key in frontiers and row["model"] == "mixed" and row["budget"] == "2":
                scores.setdefault(key, {})[row["policy"]] = (int(row["makespan"]), int(row["peak"]))
    rows = []
    for name, policies in scores.items():
        ct, cp = policies["critical"]
        pt, pp = policies["pressure"]
        if pt <= ct or pp >= cp:
            continue
        frontier = frontiers[name]
        free = min(t for t, p in frontier)
        capped = min(t for t, p in frontier if p <= pp)
        rows.append({"graph": name, "critical_cycles": ct, "critical_peak": cp,
                     "pressure_cycles": pt, "achieved_peak": pp, "fastest_any_peak": free,
                     "fastest_at_achieved_cap": capped, "necessary_cycles": capped - free,
                     "pressure_heuristic_regret": pt - capped, "critical_time_regret": ct - free,
                     "both_on_frontier": (ct, cp) in frontier and (pt, pp) in frontier})
    return rows


if __name__ == "__main__":
    import sys
    rows = audit(Path(__file__).parent / "evidence")
    writer = csv.DictWriter(sys.stdout, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
