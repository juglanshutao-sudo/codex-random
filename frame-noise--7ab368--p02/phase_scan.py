"""Equal-power coefficient errors with coherent Fourier phase ramps."""
import argparse
import json
import math
from pathlib import Path
import sys

import numpy as np

from frame_noise import PeriodicSTFT, read_design, save, window


def scan(n, length, hop, floor, seed):
    frame = PeriodicSTFT(n, window(length, floor), hop)
    m = len(frame.indices)
    result = dict(window="rect" if floor is None else "hann", floor=floor, hop=hop)
    if np.min(frame.d) == 0:
        return dict(result, status="singular", null_phase=int(np.argmin(frame.d)), passed=True)
    rng = np.random.default_rng(np.random.SeedSequence([seed, n, length, hop]))
    per_frame = np.exp(2j * np.pi * rng.random(m))
    k = np.arange(length)
    rows = []
    for q in range(length):
        # Same magnitude at every coefficient for every direction. Only phases vary.
        ramp = np.exp(-2j * np.pi * (k*q % length) / length)
        z = per_frame[:, None] * ramp / math.sqrt(m * length)
        gain = float(np.linalg.norm(frame.inverse(z)))
        predicted = abs(float(frame.w[q] / frame.d[q % hop]))
        rows.append(dict(offset=q, predicted_gain=predicted, measured_gain=gain,
                         coefficient_norm=float(np.linalg.norm(z))))
    # Averaging over all L coherent locations equals isotropic mean squared gain.
    inv = 1 / frame.d
    scale = float(inv.max())
    sphere = math.sqrt(float((inv/scale).mean()) * (n / (m * length)) * scale)
    measured_rms = math.hypot(*(row["measured_gain"] for row in rows)) / math.sqrt(length)
    passed = all(math.isclose(row["measured_gain"], row["predicted_gain"], rel_tol=1e-10, abs_tol=1e-12)
                 and math.isclose(row["coefficient_norm"], 1., rel_tol=1e-12) for row in rows)
    return dict(result, status="invertible", offsets=rows, isotropic_rms=sphere,
                coherent_rms_across_offsets=measured_rms,
                passed=passed and math.isclose(sphere, measured_rms, rel_tol=1e-10))


def run(design):
    read_design(design)
    rows = [scan(design["samples"], design["length"], hop, floor, design["seed"])
            for hop in design["hops"] for floor in [None, *design["hann_floors"]]]
    return dict(design=design, normalization="unit total norm; equal magnitude in every coefficient",
                cases=rows, passed=all(row["passed"] for row in rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("design", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.design.resolve() == args.output.resolve():
            raise ValueError("choose an output distinct from the input design")
        report = run(json.loads(args.design.read_text()))
        save(report, args.output)
    except (ValueError, OSError, OverflowError) as exc:
        parser.exit(2, f"phase_scan: {exc}\n")
    print("window floor hop  min_gain  max_gain  pooled_rms  expected_rms")
    for row in report["cases"]:
        if row["status"] == "singular":
            print(row["window"], row["floor"], row["hop"], "singular, null phase", row["null_phase"])
            continue
        gains = [r["measured_gain"] for r in row["offsets"]]
        print(row["window"], row["floor"], row["hop"], *(f"{v:.9g}" for v in
              (min(gains), max(gains), row["coherent_rms_across_offsets"], row["isotropic_rms"])))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
