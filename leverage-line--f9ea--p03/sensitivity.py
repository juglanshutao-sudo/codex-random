"""Post-hoc leverage geometry experiment. Uses the original seeds and selected rows."""
import argparse
from pathlib import Path
from statistics import median

from calibration import Design, LEVELS, METHODS, Point, fits, metric_row, publish_results, to_json

ARMS = ("one_sided", "two_sided_fixed_shift", "two_sided_wrong_line")


def geometry(design, k, arm):
    if arm not in ARMS or k not in LEVELS:
        raise ValueError("unknown sensitivity condition")
    original = design.sample("bad", k)
    if arm == "one_sided":
        return original
    # Every other index in the nested, randomized selection moves to the left.
    mirrored = set(design.order[1:k:2])
    points = []
    for i, p in enumerate(original):
        if i not in mirrored:
            points.append(p)
            continue
        x = -p.x
        # Fixed-shift holds signed error constant; wrong-line holds slope -2.5 constant.
        shift = -4 * (p.x if arm == "two_sided_fixed_shift" else x)
        points.append(Point(x, 0.5 + 1.5 * x + design.noise[i] + shift, True))
    return points


def study(out):
    rows = []
    for seed in range(100):
        design = Design.generate(seed)
        for k in LEVELS:
            for arm in ARMS:
                for method, line in fits(geometry(design, k, arm)).items():
                    rows.append(metric_row(seed, (arm, k), method, line))
    cells = []
    for k in LEVELS:
        for arm in ARMS:
            values = {method: [row["rmse"] for row in rows
                               if (row["k"], row["condition"], row["method"]) == (k, arm, method)]
                      for method in METHODS}
            delta = [a-b for a, b in zip(values["Theil-Sen"], values["Siegel"])]
            cells.append(dict(k=k, condition=arm,
                              median_rmse={name: median(v) for name, v in values.items()},
                              siegel_wins_vs_theil=sum(v > 0 for v in delta),
                              median_paired_improvement=median(delta)))
    summary = dict(analysis="post hoc, sensitivity only", seeds=[0, 99], cells=cells)
    publish_results(out, rows, summary)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    try:
        print(to_json(study(args.out)), end="")
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Could not publish sensitivity study: {exc}\n")
