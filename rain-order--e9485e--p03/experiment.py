"""Run the paired-storm experiment using only the Python standard library."""
import argparse
import csv
import json
import math
from pathlib import Path

from model import simulate

ROOT = Path(__file__).resolve().parent
DEFAULT_INPUT = ROOT / "inputs/design.json"


def read_design(path):
    design = json.loads(path.read_text())
    for key in ("weak_minutes", "burst_minutes"):
        if type(design[key]) is not int or design[key] <= 0:
            raise ValueError(f"{key} must be a positive integer")
    def check(key, value, *, maximum=None, positive=False):
        if (type(value) not in (int, float) or not math.isfinite(value) or
                value < 0 or (positive and value == 0) or (maximum is not None and value > maximum)):
            raise ValueError(f"invalid {key}: {value!r}")

    for key in ("conductivity_mm_h", "suction_mm", "moisture_deficit",
                "weak_rate_mm_h", "burst_rate_mm_h", "hypothesis_threshold_mm"):
        check(key, design[key], maximum=1 if key == "moisture_deficit" else None,
              positive=key == "conductivity_mm_h")
    if design["weak_rate_mm_h"] > design["burst_rate_mm_h"]:
        raise ValueError("weak_rate_mm_h must be <= burst_rate_mm_h")
    for key, deficit_axis in (("grid_conductivity_mm_h", False), ("grid_moisture_deficit", True)):
        if not isinstance(design[key], list) or not design[key]:
            raise ValueError(f"{key} must contain at least one value")
        for item in design[key]:
            check(key, item, maximum=1 if deficit_axis else None, positive=not deficit_axis)
        if design[key] != sorted(set(design[key])):
            raise ValueError(f"{key} must contain distinct ascending values")
    return design


def storms(d):
    weak = d["weak_rate_mm_h"], d["weak_minutes"]
    burst = d["burst_rate_mm_h"], d["burst_minutes"]
    minutes = weak[1] + burst[1]
    mean = (weak[0] * weak[1] + burst[0] * burst[1]) / minutes
    return {"early": [burst, weak], "late": [weak, burst], "uniform": [(mean, minutes)]}


def write_rows(path, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: format(value, ".10f") if isinstance(value, float) else value
                             for key, value in row.items()})


def run(design, output):
    rain = storms(design)
    conductivity = design["conductivity_mm_h"]
    suction = design["suction_mm"]
    capillary = suction * design["moisture_deficit"]
    output.mkdir(parents=True, exist_ok=True)
    totals, trace = [], []
    for method, term in (("green_ampt", capillary), ("constant_capacity", 0)):
        for name, storm in rain.items():
            summary, samples = simulate(storm, conductivity, term, trace=True)
            totals.append({"model": method, "storm": name, **summary})
            trace.extend({"model": method, "storm": name, **row} for row in samples)
    write_rows(output / "events.csv", totals)
    write_rows(output / "minutes.csv", trace)
    grid = []
    for k in design["grid_conductivity_mm_h"]:
        for deficit in design["grid_moisture_deficit"]:
            early, late = (simulate(rain[name], k, suction * deficit)[0]["runoff_mm"]
                           for name in ("early", "late"))
            grid.append({"conductivity_mm_h": k, "moisture_deficit": deficit,
                         "early_runoff_mm": early, "late_runoff_mm": late,
                         "difference_mm": late - early})
    write_rows(output / "sensitivity.csv", grid)
    paired = {row["storm"]: row for row in totals if row["model"] == "green_ampt"}
    with (ROOT / "inputs/field_summary.csv").open() as file:
        observation = list(csv.DictReader(file))
    reference_storms = storms(read_design(DEFAULT_INPUT))
    same_forcing = rain == reference_storms
    contrast = []
    for row in observation:
        event = row["storm"]
        observed = float(row["field_runoff_ratio"])
        simulated = paired[event]["runoff_ratio"]
        contrast.append({"storm": event, "field_ratio": observed, "simulated_ratio": simulated,
                         "simulation_minus_field": simulated - observed if same_forcing else None,
                         "comparison_scope": "published profile classes; illustrative" if same_forcing else
                                             "custom forcing; no field residual"})
    write_rows(output / "field_comparison.csv", contrast)
    effect = paired["late"]["runoff_mm"] - paired["early"]["runoff_mm"]
    threshold = design["hypothesis_threshold_mm"]
    decision = {"design": design, "late_minus_early_mm": effect,
                "exceeds_or_equals_threshold": effect >= threshold,
                "grid_size": len(grid),
                "grid_at_or_above_threshold": sum(row["difference_mm"] >= threshold for row in grid),
                "grid_zero_within_1e-8_mm": sum(abs(row["difference_mm"]) <= 1e-8 for row in grid)}
    # Translate the same burst through the weak-rain period without changing
    # rain volume, intensity, duration or the initial soil condition.
    sweep = []
    weak_minutes = design["weak_minutes"]
    burst = (design["burst_rate_mm_h"], design["burst_minutes"])
    weak = design["weak_rate_mm_h"]
    early_excess = paired["early"]["runoff_mm"]
    for before in range(weak_minutes + 1):
        profile = [(weak, before), burst, (weak, weak_minutes - before)]
        event = [segment for segment in profile if segment[1] > 0]
        summary, _ = simulate(event, conductivity, capillary)
        sweep.append({"burst_start_min": before, "rain_mm": summary["rain_mm"],
                      "runoff_mm": summary["runoff_mm"],
                      "extra_vs_early_mm": summary["runoff_mm"] - early_excess,
                      "first_ponding_min": summary["first_ponding_min"]})
    write_rows(output / "burst_position.csv", sweep)
    decision["first_sampled_burst_start_meeting_threshold_min"] = next(
        (r["burst_start_min"] for r in sweep if r["extra_vs_early_mm"] >= threshold), None)
    (output / "decision.json").write_text(json.dumps(decision, indent=2, allow_nan=False) + "\n")
    return decision


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--out", type=Path, default=ROOT / "results")
    args = parser.parse_args()
    try:
        result = run(read_design(args.config), args.out)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"experiment: {exc}\n")
    print(f"Late minus early: {result['late_minus_early_mm']:.6f} mm.")
    print(f"At or above specified threshold: {result['exceeds_or_equals_threshold']}. Tables: {args.out}")


if __name__ == "__main__":
    main()
