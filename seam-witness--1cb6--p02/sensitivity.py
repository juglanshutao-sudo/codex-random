"""Post-review checks for phase choice, family composition and stroke position."""
import argparse
import csv
import json
from pathlib import Path

from seam import FAMILIES, METHODS, carve, fixture, metrics


def write_rows(path, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def stroke_image(column, ramp):
    """Matching neighbors surround the labeled column in both backgrounds."""
    if not 1 <= column <= 30:
        raise ValueError("Use an interior column in 1..30.")
    image, mask = [], []
    for y in range(24):
        mask.append([x == column for x in range(32)])
        row = [40 + abs(x - column) if ramp else 40 for x in range(32)]
        row[column] = 110 + 5 * y
        image.append(row)
    return image, mask


def compare_phases():
    rows = []
    for family in FAMILIES:
        for phase in range(20):
            image, mask = fixture(family, phase)
            row = dict(family=family, phase=phase, set="frozen" if phase < 4 else "extension")
            for method in METHODS:
                result = metrics(carve(image, method, 8), mask)
                row[method] = result["new_contrast"]
                row[f"{method}_feature_kept"] = result["feature_kept"]
            rows.append(row)
    return rows


def pool(rows):
    totals = {m: sum(row[m] for row in rows) for m in METHODS}
    return dict(pairs=len(rows), **totals, ratio=totals["forward"] / totals["backward"],
                lower=sum(row["forward"] < row["backward"] for row in rows),
                ties=sum(row["forward"] == row["backward"] for row in rows))


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    rows = compare_phases()
    write_rows(out / "phase_controls.csv", rows)
    groups = {key: [row for row in rows if row["set"] == key] for key in ("frozen", "extension")}
    scope = {key: pool(subset) for key, subset in groups.items()}
    for family in FAMILIES:
        scope[f"frozen_without_{family}"] = pool([r for r in groups["frozen"] if r["family"] != family])
    strokes = []
    for ramp in (False, True):
        for x in range(1, 31):
            image, mask = stroke_image(x, ramp)
            for method in METHODS:
                result = carve(image, method, 1)
                metric = metrics(result, mask)
                strokes.append(dict(background="v-ramp" if ramp else "flat", column=x, method=method,
                                    feature_kept=metric["feature_kept"], feature_original=metric["feature_original"],
                                    immediate_cost=result.costs[0], endpoint_contrast=metric["new_contrast"]))
    write_rows(out / "stroke_controls.csv", strokes)
    for background in ("flat", "v-ramp"):
        for method in METHODS:
            erased = [r["column"] for r in strokes if r["background"] == background and
                      r["method"] == method and r["feature_kept"] == 0]
            scope[f"{background}_{method}_erased_columns"] = erased
    (out / "sensitivity.json").write_text(json.dumps(scope, indent=2) + "\n")
    return scope


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).parent / "evidence")
    result = run(parser.parse_args().out)
    for key in ("frozen", "extension"):
        entry = result[key]
        print(f'{key:<10} {entry["forward"]}/{entry["backward"]} = {entry["ratio"]:.4f}; '
              f'forward lower on {entry["lower"]}/{entry["pairs"]}.')
    for bg in ("flat", "v-ramp"):
        counts = [len(result[f"{bg}_{m}_erased_columns"]) for m in METHODS]
        print(f"{bg:<10} fully erased on {counts[0]}/30 backward, {counts[1]}/30 forward positions.")
