"""Offline regression and numerical validation. Run from any directory."""
import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from experiment import DEFAULT_INPUT, ROOT, read_design, storms
from model import simulate


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def close(actual, expected, tolerance, label):
    require(math.isclose(actual, expected, rel_tol=0, abs_tol=tolerance),
            f"{label}: {actual} vs {expected} (absolute tolerance {tolerance})")


def rows(path):
    with path.open() as file:
        return list(csv.DictReader(file))


def euler(storm, k, a, steps_per_minute):
    """Independent left-endpoint ODE integrator, unaware of ponding thresholds."""
    dt = 1 / (60 * steps_per_minute)
    water = 0.0
    samples = []
    for rain, minutes in storm:
        for _ in range(minutes):
            for _ in range(steps_per_minute):
                capacity = k + k * a / water if water else (math.inf if a else k)
                water += dt * min(rain, capacity)
            samples.append(water)
    return samples


def exercise(out, config=DEFAULT_INPUT):
    command = [sys.executable, "-B", str(ROOT / "experiment.py"), "--config", str(config),
               "--out", str(out)]
    return subprocess.run(command, capture_output=True, text=True)


def compare_committed(generated):
    for name in ("events.csv", "minutes.csv", "sensitivity.csv", "burst_position.csv", "field_comparison.csv"):
        expected = rows(ROOT / "results" / name)
        actual = rows(generated / name)
        require(len(expected) == len(actual), f"{name}: number of rows changed")
        for ref, obs in zip(expected, actual):
            require(ref.keys() == obs.keys(), f"{name}: header changed")
            for key, value in ref.items():
                try:
                    number = float(value)
                except ValueError:
                    require(obs[key] == value, f"{name} {key}: changed text")
                else:
                    close(float(obs[key]), number, 1e-8, f"{name} {key}")
    ref = json.loads((ROOT / "results/decision.json").read_text())
    obs = json.loads((generated / "decision.json").read_text())
    close(obs.pop("late_minus_early_mm"), ref.pop("late_minus_early_mm"), 1e-8, "decision")
    require(ref == obs, "conditions or decision changed")


def main():
    design = read_design(DEFAULT_INPUT)
    k = design["conductivity_mm_h"]
    a = design["suction_mm"] * design["moisture_deficit"]
    rain = storms(design)
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        result = exercise(tmp)
        require(result.returncode == 0, result.stderr)
        compare_committed(tmp)
        trace = rows(tmp / "minutes.csv")
        events = {(row["model"], row["storm"]): row for row in rows(tmp / "events.csv")}
        for row in events.values():
            close(float(row["rain_mm"]), float(row["infiltration_mm"]) + float(row["runoff_mm"]),
                  2e-8, "rain balance")
        require(len(trace) == 6 * 180, "expected six 180-minute traces")
        for row in trace:
            absorbed = float(row["infiltration_step_mm"])
            runoff = float(row["runoff_step_mm"])
            close(absorbed + runoff, float(row["rain_mm_h"]) / 60, 2e-9, "minute balance")
            require(min(absorbed, runoff) >= 0, "negative flux")
        print("Canonical CLI: six events, 1080 minute rows; committed raw tables and balances verified.")
        print("Independent Euler integration: maximum absolute cumulative infiltration error (mm)")
        print("storm       2 s          1 s          0.1 s")
        for name, storm in rain.items():
            exact = [float(row["infiltration_mm"]) for row in trace
                     if row["model"] == "green_ampt" and row["storm"] == name]
            errors = []
            for steps in (30, 60, 600):
                estimate = euler(storm, k, a, steps)
                errors.append(max(abs(u-v) for u, v in zip(estimate, exact)))
            require(errors[-1] < 0.0003 and errors[0] > errors[1] > errors[-1], f"Euler: {name}")
            print(f"{name:<9} " + "   ".join(f"{err:.8f}" for err in errors))
        constant = events["green_ampt", "uniform"]
        rate = rain["uniform"][0][0]
        analytic = 60 * k * a / (rate * (rate-k))
        close(float(constant["first_ponding_min"]), analytic, 1e-8, "analytic uniform ponding")
        print(f"Uniform 10 mm/h ponding: {analytic:.7f} min (analytic onset).")
        for name in ("early", "late"):
            close(float(events["constant_capacity", name]["runoff_mm"]), 25-k, 1e-8,
                  "constant-capacity null")
        grid = rows(tmp / "sensitivity.csv")
        for point in grid:
            k_grid, deficit = float(point["conductivity_mm_h"]), float(point["moisture_deficit"])
            if k_grid >= 25 or deficit == 0:
                close(float(point["difference_mm"]), 0, 1e-8, "physical null")
        offsets = rows(tmp / "burst_position.csv")
        require(len(offsets) == 121, "all 121 burst positions")
        close(float(offsets[0]["runoff_mm"]), float(events["green_ampt", "early"]["runoff_mm"]), 1e-9, "early endpoint")
        close(float(offsets[-1]["runoff_mm"]), float(events["green_ampt", "late"]["runoff_mm"]), 1e-9, "late endpoint")
        for minute in (1, 23, 59, 98, 119):
            profile = [(2.5, minute), (25, 60), (2.5, 120-minute)]
            ref = euler(profile, k, a, 60)[-1]
            close(float(offsets[minute]["runoff_mm"]), 30 - ref, 0.0015, "interior timing sweep")
        print("All 121 fixed-volume burst positions; independent 1 s integration at five interior points passed.")
        for sequence in ([(0.0, 1)], [(2.5, 8)], [(25, 1), (0, 10), (25, 1)]):
            whole, _ = simulate(sequence, k, a)
            timed, _ = simulate(sequence, k, a, trace=True)
            close(whole["runoff_mm"], timed["runoff_mm"], 1e-9, "split invariance")
        custom = dict(design, weak_rate_mm_h=10, burst_rate_mm_h=10)
        config = tmp / "custom.json"
        config.write_text(json.dumps(custom))
        require(exercise(tmp / "constant-rain", config).returncode == 0, "equal-intensity CLI")
        zero = json.loads((tmp / "constant-rain/decision.json").read_text())["late_minus_early_mm"]
        close(zero, 0, 1e-8, "identical storms")
        for row in rows(tmp / "constant-rain/field_comparison.csv"):
            require(not row["simulation_minus_field"] and "custom forcing" in row["comparison_scope"],
                    "different forcing incorrectly compared with published field ratios")
        for capillary, ponded in ((2, False), (2 - 1e-6, True), (2 + 1e-6, False)):
            for traced in (False, True):
                summary, _ = simulate([(2, 60), (0, 1)], 1, capillary, trace=traced)
                require((summary["first_ponding_min"] is not None) == ponded, "endpoint ponding")
        null = dict(design, weak_rate_mm_h=1.234, burst_rate_mm_h=12.345,
                    conductivity_mm_h=1.111, moisture_deficit=0,
                    grid_conductivity_mm_h=[1.111], grid_moisture_deficit=[0],
                    hypothesis_threshold_mm=0)
        config.write_text(json.dumps(null))
        require(exercise(tmp / "threshold", config).returncode == 0, "zero threshold")
        null_decision = json.loads((tmp / "threshold/decision.json").read_text())
        require(null_decision["late_minus_early_mm"] == 0 and null_decision["exceeds_or_equals_threshold"]
                and null_decision["grid_at_or_above_threshold"] == 1, "analytic zero decision")
        print("Custom field comparison, exact ponding boundary and adjacent thresholds, numeric zero passed.")
        config.write_text(json.dumps(dict(custom, weak_rate_mm_h=0, burst_rate_mm_h=0)))
        require(exercise(tmp / "dry", config).returncode == 0, "dry CLI")
        for row in rows(tmp / "dry/events.csv"):
            require(row["first_ponding_min"] == row["runoff_ratio"] == "", "dry ratios and onset")
        config.write_text(json.dumps(dict(custom, moisture_deficit=1.2)))
        invalid = exercise(tmp / "invalid", config)
        require(invalid.returncode == 2 and not (tmp / "invalid").exists(), "invalid deficit handling")
        print(f"All {len(grid)} grid rows reproduced. Zero deficit, high conductivity, equal rain,")
        print("dry boundaries, invalid input and whole-segment partition checks passed.")


if __name__ == "__main__":
    main()
