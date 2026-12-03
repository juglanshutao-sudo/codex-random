"""CLI for the finite-pulse flash experiment. Run `python flash.py --help`."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

from inverse import FO_HALF, box, estimates, half_crossing, normalize
from joint import fit_clock
from slab import finite_volume


def record(thickness, alpha, width, sample, offset, noise, seed):
    quantities = [thickness, alpha, width, sample, offset, noise]
    if not np.isfinite(quantities).all() or min(thickness, alpha, sample) <= 0:
        raise ValueError("thickness, diffusivity and sample interval must be finite and positive")
    if width < 0 or noise < 0 or seed < 0:
        raise ValueError("width, noise and seed must be nonnegative")
    rate = alpha / thickness**2
    ideal = FO_HALF / rate
    if abs(offset) > ideal:
        raise ValueError("trigger error must lie within ±1 ideal half-rise time")
    if sample > ideal:
        raise ValueError("sample interval must be at most one ideal half-rise time")
    if width > 30 * ideal:
        raise ValueError("supported pulse duration is at most 30 ideal half-rise times")
    pre = max(4*sample, 2*ideal)
    end = width + abs(offset) + 10*ideal
    pre_count = math.ceil(pre/sample)
    post_count = math.ceil(end/sample)
    if pre_count + post_count + 1 > 20000:
        raise ValueError("record exceeds 20000 samples; increase the sampling interval")
    # Reported clock has onset at offset; its grid always contains reported zero.
    t = np.arange(-pre_count, post_count+1) * sample
    clean, _, _ = finite_volume((t-offset)*rate, width*rate)
    noisy = clean + np.random.default_rng(seed).normal(0, noise, len(t))
    return t, clean, noisy


def summary(t, y, thickness, alpha, width):
    results = {}
    for name, value in estimates(t, y, thickness, width).items():
        results[name] = dict(alpha_mm2_s=float(value), error_pct=100*(value/alpha-1)) if np.isfinite(value) else dict(alpha_mm2_s=None, error_pct=None)
    if any(item["alpha_mm2_s"] is None for item in results.values()):
        half = half_crossing(t, normalize(t, y))
        for name, item in results.items():
            if item["alpha_mm2_s"] is not None:
                continue
            if name == "box_fit":
                item["reason"] = "fit_failed_or_at_bound"
            elif not np.isfinite(half):
                item["reason"] = "no_half_rise_crossing"
            else:
                item["reason"] = "nonpositive_first_half_time" if half <= 0 else "nonpositive_centroid_time"
    return results


def save_case(args):
    t, clean, y = record(args.thickness, args.alpha, args.pulse, args.sample,
                         args.offset, args.noise, args.seed)
    results = summary(t, y, args.thickness, args.alpha, args.pulse)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    normalized = normalize(t, y)
    fit = results["box_fit"]["alpha_mm2_s"]
    prediction = np.full_like(t, np.nan)
    if fit is not None:
        rate = fit / args.thickness**2
        prediction = box(t*rate, args.pulse*rate)
    columns = ["time_s", "rear_clean", "rear_observed", "rear_normalized", "box_fit"]
    signals = [t, clean, y, normalized, prediction]
    if args.fit_clock:
        joint = fit_clock(t, y, args.thickness, args.pulse, fit if fit is not None else np.nan)
        joint_alpha = joint["alpha_mm2_s"]
        joint["error_pct"] = None if joint_alpha is None else 100*(joint_alpha/args.alpha-1)
        results["joint"] = joint
        curve = np.full_like(t, np.nan)
        if joint_alpha is not None:
            rate = joint_alpha / args.thickness**2
            curve = box((t-joint["offset_s"])*rate, args.pulse*rate)
        columns.append("joint_fit")
        signals.append(curve)
    with (out/"curve.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(columns)
        writer.writerows(zip(*signals))
    metadata = dict(thickness_mm=args.thickness, truth_mm2_s=args.alpha, pulse_s=args.pulse,
                    sample_s=args.sample, clock_offset_s=args.offset, noise_sd=args.noise,
                    seed=args.seed, estimates=results)
    (out/"estimates.json").write_text(json.dumps(metadata, indent=2, allow_nan=False)+"\n")
    print(json.dumps(metadata, indent=2, allow_nan=False))


def main():
    parser = argparse.ArgumentParser(description="Estimate diffusivity from a simulated laser flash.")
    parser.add_argument("--thickness", type=float, default=1, help="mm")
    parser.add_argument("--alpha", type=float, default=10, help="true diffusivity, mm²/s")
    parser.add_argument("--pulse", type=float, default=.00694, help="square-pulse duration, seconds (0 = impulse)")
    parser.add_argument("--sample", type=float, default=.000694, help="sample interval, seconds")
    parser.add_argument("--offset", type=float, default=0, help="reported clock at true onset, seconds")
    parser.add_argument("--noise", type=float, default=.002, help="noise SD relative to asymptotic rise")
    parser.add_argument("--fit-clock", action="store_true", help="also fit pulse onset and diffusivity jointly")
    parser.add_argument("--seed", type=int, default=19)
    parser.add_argument("--out", default="flash-output", help="directory for curve.csv and estimates.json")
    args = parser.parse_args()
    try:
        save_case(args)
    except (ValueError, OSError, OverflowError, ZeroDivisionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

