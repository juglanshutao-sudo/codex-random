"""Paired post-registration experiment, replaying the frozen input archive."""
import csv
import json
from pathlib import Path
from statistics import mean

from compact import exact, greedy, replay, stable, validate


def tally(values):
    return {
        "cases": len(values),
        "mean_difference": mean(values),
        "positive": sum(v > 0 for v in values),
        "tied": values.count(0),
        "negative": sum(v < 0 for v in values),
    }


def ablation(archive, out):
    cases = json.loads(Path(archive).read_text(encoding="utf-8"))
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    with (out / "plans.jsonl").open("w", encoding="utf-8", newline="\n") as stream:
        for case in cases:
            layout, pins, budget = case["layout"], case["pins"], case["budget"]
            results = {}
            for policy, steps in [
                ("slide", stable(layout, pins, budget)),
                ("regional", greedy(layout, pins, budget, region_only=True)),
                ("unrestricted", greedy(layout, pins, budget)),
            ]:
                results[policy] = replay(layout, pins, budget, steps)
            stream.write(json.dumps({**case, "policies": results}, separators=(",", ":")) + "\n")
            row = dict(case)
            for name, plan in results.items():
                row[name + "_largest"] = plan["largest"]
                row[name + "_copied"] = plan["copied"]
            row["within_region_gain"] = row["regional_largest"] - row["slide_largest"]
            row["permission_gain"] = row["unrestricted_largest"] - row["regional_largest"]
            rows.append(row)
    with (out / "paired.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    primary = [row for row in rows if row["family"] == "primary"]
    groups = {"all": primary}
    groups.update({str(b): [r for r in primary if r["budget"] == b] for b in (4, 8)})
    summary = {}
    for name, group in groups.items():
        summary[name] = {key: tally([r[key] for r in group])
                         for key in ("within_region_gain", "permission_gain")}
        summary[name]["mean_copied"] = {p: mean(r[p + "_copied"] for r in group)
                                        for p in ("slide", "regional", "unrestricted")}
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8",
                                       newline="\n")
    return summary


def frontier(layout, pins, max_budget):
    """Exact best hole and minimum copy cost including the full witness at each budget."""
    validate(layout, pins, max_budget)
    if len(layout) > 12 or max_budget > 6:
        raise ValueError("exact search supports heaps up to 12 bytes and budgets up to 6")
    rows = []
    for budget in range(max_budget + 1):
        row = {"budget": budget}
        for name, region_only in (("regional", True), ("unrestricted", False)):
            steps = exact(layout, pins, budget, region_only=region_only)
            row[name] = replay(layout, pins, budget, steps)
        rows.append(row)
    return rows


def archived_frontiers(archive, out):
    cases = json.loads(Path(archive).read_text(encoding="utf-8"))
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    differences = {b: [] for b in range(5)}
    with (out / "exact.jsonl").open("w", encoding="utf-8", newline="\n") as stream:
        for case in cases:
            if case["family"] != "oracle":
                continue
            rows = frontier(case["layout"], case["pins"], 4)
            for row in rows:
                deltas = row["unrestricted"]["largest"] - row["regional"]["largest"]
                differences[row["budget"]].append(deltas)
                record = {"case": case["case"], "layout": case["layout"], "pins": case["pins"], **row}
                stream.write(json.dumps(record, separators=(",", ":")) + "\n")
    summary = {b: tally(values) for b, values in differences.items()}
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8",
                                       newline="\n")
    return summary
