"""Check saved impact output against independent, per-input gcov text profiles."""
import argparse
import json
from pathlib import Path
from verify_capture import extract_gcov


def identities(group, points):
    if group == "lines":
        return {p["line"] for p in points}
    if group == "branches":
        # This C fixture has exactly one conditional per branch-bearing line.
        return {(p["line"], int(p["branch"])) for p in points}
    return {name for p in points for name in p["aliases"]}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("capture", type=Path)
    ap.add_argument("impact_json", type=Path)
    args = ap.parse_args()
    report = json.loads(args.impact_json.read_text())
    shards = report["shards"]
    groups = ["lines", "branches", "functions"]
    names = [Path(s["path"]).stem for s in shards]
    if sorted(names) != ["negative", "range", "repeat"]:
        raise SystemExit("Expected the independent three-shard fixture")
    hit_sets = {name: [set(k for k, n in t.items() if n and n > 0)
                       for t in extract_gcov(args.capture / f"{name}.gcov")] for name in names}
    for index, group in enumerate(groups):
        combined = set.union(*(hits[index] for hits in hit_sets.values()))
        if len(combined) != report["covered"][group]:
            raise SystemExit(f"{group}: incorrect combined hit count")
        for name, shard in zip(names, shards):
            mine = hit_sets[name][index]
            others = set.union(*(hits[index] for other, hits in hit_sets.items() if other != name))
            lost = combined - others
            points = shard["unique"][group]
            if (any(p["source"] != "examples/grade.c" for p in points)
                    or len(mine) != shard["hit"][group] or len(points) != len(lost)
                    or identities(group, points) != lost):
                raise SystemExit(f"{name} {group}: lost points or hits disagree with gcov")
            print(f"omit {name:8s} {group:9s}: {len(mine)} hit, {len(lost)} lost; {sorted(lost)}")


if __name__ == "__main__":
    main()
