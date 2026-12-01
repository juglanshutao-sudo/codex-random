"""Run the preregistered grid and export complete verification evidence."""

import argparse
import csv
from dataclasses import asdict
from itertools import product
import json
from pathlib import Path
import statistics

from refracted import Scenario, TOLERANCE, audit, trace


SPEED_RATIOS = (2, 2.5, 3, 4)
DEPTH_FRACTIONS = (0.2, 0.35, 0.5, 0.65, 0.8)
NORMALIZED_OFFSETS = (1, 1.25, 1.5, 1.75, 2)
HYPOTHESIS_THRESHOLD = 2.0


def design():
    for ratio, fraction, offset, fast_at_source in product(
        SPEED_RATIOS, DEPTH_FRACTIONS, NORMALIZED_OFFSETS, (False, True)
    ):
        fast = 1500 * ratio
        speeds = (fast, 1500) if fast_at_source else (1500, fast)
        a = 1000 * fraction
        yield "hypothesis", Scenario(a, 1000 - a, 1000 * offset, *speeds)
    yield "equal_speeds", Scenario(300, 800, 900, 1500, 1500)
    yield "normal_incidence", Scenario(25, 60, 0, 1500, 3800)
    yield "near_grazing", Scenario(2, 120, 100000, 6000, 1400)
    yield "mirrored_grazing", Scenario(2, 120, -100000, 6000, 1400)
    yield "asymmetric", Scenario(1, 999, 2000, 6000, 1500)


def run_grid():
    rows = []
    for group, scenario in design():
        result = trace(scenario)
        comparison = audit(scenario, result)
        rows.append({"group": group, **asdict(scenario), **asdict(result), **asdict(comparison)})
    penalties = [
        row["straight_penalty_percent"] for row in rows if row["group"] == "hypothesis"
    ]
    median = statistics.median(penalties)
    failures = [
        i for i, row in enumerate(rows, start=1)
        if (
            not row["within_tolerance"]
            or row["straight_penalty_percent"] < -100 * TOLERANCE
            or (
                row["group"] in {"equal_speeds", "normal_incidence"}
                and abs(row["straight_penalty_percent"]) > 100 * TOLERANCE
            )
        )
    ]
    if failures:
        disposition = "implementation or experiment incomplete"
    elif median > HYPOTHESIS_THRESHOLD:
        disposition = "supported within the stated scope"
    else:
        disposition = "hypothesis refuted on the stated grid"
    summary = {
        "grid_rows": len(penalties),
        "control_rows": len(rows) - len(penalties),
        "median_straight_penalty_percent": median,
        "range_straight_penalty_percent": [min(penalties), max(penalties)],
        "grid_rows_above_threshold": sum(p > HYPOTHESIS_THRESHOLD for p in penalties),
        "threshold_percent": HYPOTHESIS_THRESHOLD,
        "max_scaled_crossing_error": max(row["scaled_crossing_error"] for row in rows),
        "max_relative_time_error": max(row["relative_time_error"] for row in rows),
        "max_normalized_snell_residual": max(row["normalized_snell_residual"] for row in rows),
        "failing_data_rows_one_based": failures,
        "hypothesis_disposition": disposition,
    }
    return rows, summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    rows, summary = run_grid()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with (args.output_dir / "grid.csv").open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    summary_json = json.dumps(summary, indent=2, allow_nan=False)
    (args.output_dir / "summary.json").write_text(summary_json + "\n", encoding="utf-8")
    print(summary_json)
    return int(bool(summary["failing_data_rows_one_based"]))


if __name__ == "__main__":
    raise SystemExit(main())
