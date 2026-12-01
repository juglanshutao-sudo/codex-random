"""Post-study sensitivity of 10% human review to queue size and arrival order."""
import argparse
from collections import defaultdict
import csv
import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def allocate(records, width, budget, order):
    """Carry fractional review slots forward. Budgets match the full-queue total."""
    if width < 1 or not 0 <= budget <= 100:
        raise ValueError("positive width and 0..100 budget required")
    if order == "writer_grouped":
        items = sorted(records, key=lambda r: (r["writer"], r["row"]))
    elif order == "source":
        items = sorted(records, key=lambda r: r["row"])
    else:
        raise ValueError("unknown arrival order")
    selected = set()
    for first in range(0, len(items), width):
        block = items[first:first + width]
        end = first + len(block)
        slots = (end * budget // 100) - (first * budget // 100)
        ranked = sorted(block, key=lambda r: (r["margin"], r["row"]))
        selected.update(r["row"] for r in ranked[:slots])
    return selected


def analyze(path):
    groups = defaultdict(list)
    with gzip.open(path, "rt", encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            for model in ("clean", "aug"):
                groups[int(row["seed"]), row["condition"], model].append({
                    "row": int(row["uci_test_row"]), "writer": int(row["writer_local"]),
                    "margin": float(row[model + "_margin"]),
                    "error": row[model + "_pred"] != row["truth"], "rank": int(row[model + "_review_rank"])})
    policies = []
    for (seed, condition, model), rows in sorted(groups.items()):
        slots = len(rows) * 10 // 100
        global_review = {r["row"] for r in rows if r["rank"] <= slots}
        if len(global_review) != slots or global_review != allocate(rows, len(rows), 10, "source"):
            raise ValueError("archived global review ranks are inconsistent")
        errors = {r["row"] for r in rows if r["error"]}
        global_missed = errors - global_review
        for order in ("source", "writer_grouped"):
            for width in (32, 128):
                review = allocate(rows, width, 10, order)
                if len(review) != slots:
                    raise ValueError("blocked policy has different resources")
                missed = errors - review
                high = max((r for r in rows if r["row"] in missed),
                           key=lambda r: (r["margin"], -r["row"]), default=None)
                policies.append({
                    "seed": seed, "condition": condition, "model": model, "order": order, "block_size": width,
                    "rows": len(rows), "slots": slots, "release": len(rows) - slots, "global_missed": len(global_missed),
                    "block_missed": len(missed), "newly_missed": len(missed - global_missed),
                    "newly_caught": len(global_missed - missed), "review_replacements": len(review - global_review),
                    "highest_margin_missed": {"uci_test_row": high["row"], "writer_local": high["writer"],
                                              "margin": high["margin"]} if high else None})
    return {"stage": "post-review sensitivity study", "budget_pct": 10, "policies": policies}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=Path, default=ROOT / "evidence" / "rows.csv.gz")
    args = parser.parse_args()
    print(json.dumps(analyze(args.rows), indent=2, allow_nan=False))
