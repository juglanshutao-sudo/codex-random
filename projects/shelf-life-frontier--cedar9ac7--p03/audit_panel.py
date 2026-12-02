"""Recheck all distributed raw panel rows using a flow oracle and replay."""
import json
from pathlib import Path
from certificate import verify
from shelf import solve

if __name__ == "__main__":
    rows = subsets = 0
    keys = set()
    with Path(__file__).with_name("evidence").joinpath("panel.jsonl").open(encoding="utf-8") as source:
        for line in source:
            row = json.loads(line)
            report = solve(row["scenario"])
            checked = verify(row["scenario"], report)
            if sorted(map(tuple, row["frontier"])) != checked["frontier"]:
                raise ValueError("archived frontier mismatch")
            for raw, method in [("fefo", "fefo"), ("reserve", "reserve_1")]:
                path = report[method]
                if row[raw] != [path["missed_orders"], path["expired_units"]]:
                    raise ValueError("archived baseline mismatch")
            keys.add((row["seed"], row["group"]))
            rows += 1
            subsets += checked["subsets_checked"]
    groups = {"ample-strict", "ample-relaxed", "tight-strict", "tight-relaxed"}
    if rows != 800 or keys != {(s, g) for s in range(200) for g in groups}:
        raise ValueError("archived panel is incomplete or duplicated")
    print(f"All {rows} panels agreed across {subsets} subset flow checks")
