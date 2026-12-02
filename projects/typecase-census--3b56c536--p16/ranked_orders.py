"""Run every priority permutation on the A/B/C/D sfnt corpus."""
import csv
from itertools import permutations
from pathlib import Path
import sys
from census import load_faces, make_report, parse_paths


def write(stream):
    root = Path(__file__).resolve().parent / "fixtures"
    paths = parse_paths([f"{n}={root}/{n}.ttf" for n in "ABCD"])
    points = sorted(map(ord, "abcdef!"))
    faces = load_faces(paths, points)
    results = csv.writer(stream, lineterminator="\n")
    results.writerow(["requested", "order", "ranked_retained", "selected", "ranked_count",
                      "minimum_count", "changed_first_providers"])
    for perm in permutations(paths):
        report = make_report(faces, points, "literal", 100000, list(perm))
        comparison = report["ranked_comparison"]
        changed = sum(len(row["scalars"]) for row in comparison["first_provider_changes"])
        results.writerow(["abcdef!", "".join(perm), "".join(comparison["retained"]),
                          "".join(report["selected"]), comparison["count"], len(report["selected"]), changed])


if __name__ == "__main__":
    write(sys.stdout)
