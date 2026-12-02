"""Exploratory V3 shape study and measured-recording crop sensitivity."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys

from decay import estimate
from study import RATE, write_csv


def profile(knee, factor, seed):
    """0.7-second initial RT, continuous amplitude envelope, late RT scaled by factor."""
    rt = 0.7
    random_draw = random.Random(seed)
    values = []
    for i in range(round(2.4 * rt * RATE)):
        t = i / RATE
        elapsed = min(t, knee) / rt + max(0, t - knee) / (rt * factor)
        values.append(random_draw.gauss(0, 1) * 10 ** (-3 * elapsed)
                      + random_draw.gauss(0, 1) * 10 ** (-42 / 20))
    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    out = parser.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    rows, totals = [], {}
    for knee in (0.10, 0.24):
        for factor in (0.5, 1.0, 2.0):
            counts = Counter()
            for seed in range(201, 209):
                fit = estimate(profile(knee, factor, seed), RATE, shape=True)["compensated"]
                shape = fit.get("shape", {})
                flag = shape.get("flag", fit.get("reason", "missing_local_fit"))
                counts[flag] += 1
                rows.append({"knee_s": knee, "late_rt_factor": factor, "seed": seed,
                             "flag": flag, "t20_s": fit["t20_s"], "r2": fit.get("r2"),
                             "early_extrapolated_s": shape.get("early_extrapolated_s"),
                             "late_extrapolated_s": shape.get("late_extrapolated_s"),
                             "late_over_early": shape.get("late_over_early")})
            totals[f"knee_{knee}_factor_{factor}"] = counts
    write_csv(out / "shape-cases.csv", rows)
    root = Path(__file__).resolve().parent
    wav = root / "examples" / "voices-room1.wav"
    field = {"file_sha256": hashlib.sha256(wav.read_bytes()).hexdigest(),
             "calibrated_rt_s": None, "crops": []}
    for end in (1.3, 1.5, 2.0):
        command = [sys.executable, "-B", str(root / "decay.py"), str(wav),
                   "--start", "1.01", "--end", str(end), "--shape"]
        run = subprocess.run(command, capture_output=True, text=True, check=True)
        field["crops"].append(json.loads(run.stdout))
    for name, contents in (("shape-summary.json", totals), ("measured-crops.json", field)):
        (out / name).write_text(json.dumps(contents, indent=2, allow_nan=False) + "\n")
    print(json.dumps(totals, indent=2))


if __name__ == "__main__":
    main()
