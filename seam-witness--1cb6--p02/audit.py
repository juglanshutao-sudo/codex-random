"""Replay archived seams and recompute final and intermediate edge contrasts."""
import argparse
import csv
import json
import math
from pathlib import Path

from seam import FAMILIES, METHODS, fixture


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pairs(ids):
    horizontal = {(row[x - 1], row[x]) for row in ids for x in range(1, len(row))}
    vertical = {(a, b) for top, bottom in zip(ids, ids[1:]) for a, b in zip(top, bottom)}
    return horizontal, vertical


def contrast(edges, values):
    return sum(abs(values[a] - values[b]) for a, b in edges)


def replay(out):
    trace = json.loads((out / "seams.json").read_text())
    with (out / "measurements.csv").open(newline="") as stream:
        observed = list(csv.DictReader(stream))
    expected_keys = {f"{f}/{p}/{m}" for f in FAMILIES for p in range(4) for m in METHODS}
    expected_keys.update(f"stroke/0/{m}" for m in METHODS)
    require(set(trace) == expected_keys and len(observed) == len(expected_keys), "fixture coverage")
    records, history = {}, []
    for row in observed:
        family, phase, method = row["family"], int(row["phase"]), row["method"]
        key = f"{family}/{phase}/{method}"
        require(key in expected_keys and key not in records, "unexpected or duplicate observation")
        image, mask = fixture(family, phase)
        h, w = len(image), len(image[0])
        values = sum(image, [])
        labels = sum(mask, [])
        ids = [list(range(y * w, (y + 1) * w)) for y in range(h)]
        original_h, original_v = pairs(ids)
        previous_h, previous_v = original_h, original_v
        paths, costs = trace[key]["original_x_by_removal"], trace[key]["immediate_costs"]
        count = 1 if family == "stroke" else 8
        require(len(paths) == len(costs) == int(row["removed"]) == count, "removal count")
        for step, (path, expected_cost) in enumerate(zip(paths, costs), 1):
            require(len(path) == h, "seam height")
            selected = [y * w + x for y, x in enumerate(path)]
            xs = [ids[y].index(value) for y, value in enumerate(selected)]
            require(all(0 < x < len(ids[0]) - 1 for x in xs), "boundary crossing")
            require(all(abs(a - b) <= 1 for a, b in zip(xs, xs[1:])), "disconnected seam")
            if method == "backward":
                immediate = sum(abs(values[ids[y][x - 1]] - values[ids[y][x + 1]]) +
                                abs(values[ids[max(0, y - 1)][x]] - values[ids[min(y + 1, h - 1)][x]])
                                for y, x in enumerate(xs))
            for y, x in enumerate(xs):
                ids[y].pop(x)
            new_h, new_v = pairs(ids)
            if method == "forward":
                immediate = contrast((new_h - previous_h) | (new_v - previous_v), values)
            require(immediate == expected_cost, f"{key} step {step} objective mismatch")
            previous_h, previous_v = new_h, new_v
            horizontal, vertical = new_h - original_h, new_v - original_v
            horizontal_contrast = contrast(horizontal, values)
            vertical_contrast = contrast(vertical, values)
            total = horizontal_contrast + vertical_contrast
            history.append(dict(family=family, phase=phase, method=method, step=step,
                                immediate_cost=immediate, endpoint_contrast=total))
        pixels = sum(map(len, ids))
        kept = sum(labels[p] for line in ids for p in line)
        values_to_check = dict(horizontal_pairs=len(horizontal), vertical_pairs=len(vertical),
                               horizontal_contrast=horizontal_contrast, vertical_contrast=vertical_contrast,
                               new_contrast=total, pixels=pixels, contrast_per_pixel=total / pixels,
                               feature_original=sum(labels), feature_kept=kept, feature_survival=kept/sum(labels))
        for field, expected in values_to_check.items():
            require(math.isclose(float(row[field]), expected, rel_tol=1e-14), f"{key}: {field}")
        records[key] = (total, kept/sum(labels))
    summary = json.loads((out / "summary.json").read_text())
    paired = [dict(family=f, phase=p, **{m: records[f"{f}/{p}/{m}"][0] for m in METHODS})
              for f in FAMILIES for p in range(4)]
    totals = {m: sum(row[m] for row in paired) for m in METHODS}
    ratio = totals["forward"] / totals["backward"] if totals["backward"] else None
    witness = {m: records[f"stroke/0/{m}"][1] for m in METHODS}
    expected = dict(n_primary=len(paired), pooled_contrast=totals, pooled_ratio=ratio,
                    threshold_ratio=0.8, threshold_met=ratio is not None and ratio <= 0.8,
                    strictly_lower=sum(p["forward"] < p["backward"] for p in paired),
                    tied=sum(p["forward"] == p["backward"] for p in paired),
                    paired_totals=paired, witness_survival=witness,
                    witness_met=witness == {"backward": 1.0, "forward": 0.0})
    require(summary == expected, "summary disagrees with raw paths")
    return history


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?", default=Path(__file__).parent / "evidence")
    parser.add_argument("--trajectory", type=Path, help="save one raw row per removed seam")
    args = parser.parse_args()
    history = replay(args.directory)
    if args.trajectory:
        with args.trajectory.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(history[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(history)
    print(f"Replayed {len(history)} seams; checked all 26 final measurements and the pooled decision.")


if __name__ == "__main__":
    main()
