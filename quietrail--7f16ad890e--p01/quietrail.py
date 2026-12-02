"""Reproducible fixed-point audio requantization study. All amplitudes use target LSBs."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np


FS, N = 48_000, 16_384
LOW, HIGH = -32_768, 32_767
SEEDS = tuple(range(100, 108))
CASES = ("quiet_sine", "idle_dc", "silence", "near_rail")
# Columns are dither, feedback.
METHODS = {"round": (False, False), "tpdf": (True, False),
           "ef": (False, True), "ef_tpdf": (True, True)}


def stimulus(case):
    if case == "quiet_sine":
        return 0.75 * np.sin((2 * np.pi * 337 / N) * np.arange(N))
    level = {"idle_dc": 1 / 32, "silence": 0.0, "near_rail": 32766.875}[case]
    return np.full(N, level)


def tpdf(seed, length):
    rng = np.random.Generator(np.random.PCG64(seed))
    return rng.random(length) - rng.random(length)


def quantize(signal, noise, feedback):
    """Return delivered codes, low/high clamp counts, and requested code extrema."""
    if len(signal) != len(noise) or len(signal) == 0:
        raise ValueError("signal and dither must be nonempty and equal in length")
    delivered = np.empty(len(signal), dtype=np.int16)
    state = 0.0
    low_clips = high_clips = 0
    request_min = math.inf
    request_max = -math.inf
    for i, (value, dither) in enumerate(zip(signal, noise)):
        u = float(value) + state
        requested = math.floor(u + float(dither) + 0.5)
        code = min(HIGH, max(LOW, requested))
        delivered[i] = code
        request_min = min(request_min, requested)
        request_max = max(request_max, requested)
        low_clips += int(requested < LOW)
        high_clips += int(requested > HIGH)
        if feedback:
            state = u - code
    return delivered, low_clips, high_clips, request_min, request_max


def spectrum(error):
    """One-sided rectangular-window power per FFT bin, including DC and Nyquist."""
    n = len(error)
    power = np.abs(np.fft.rfft(error) / n) ** 2
    power[1:((n + 1) // 2)] *= 2
    return np.fft.rfftfreq(n, 1 / FS), power


def measure(x, codes, low, high, request_min, request_max):
    error = codes.astype(np.float64) - x
    hz, power = spectrum(error)
    band = (hz >= 20) & (hz <= 4000)
    return dict(
        band_lsb2=float(power[band].sum()), full_lsb2=float(power.sum()),
        line1500_lsb2=float(power[round(1500 * len(x) / FS)]),
        mean_error_lsb=float(error.mean()), peak_error_lsb=float(np.abs(error).max()),
        output_peak_lsb=int(np.abs(codes.astype(np.int32)).max()),
        request_min=request_min, request_max=request_max, low_clips=low, high_clips=high,
        clip_fraction=(low + high) / len(x),
        parseval_abs_lsb2=abs(float(power.sum() - np.mean(error ** 2))))


def compare(rows):
    lookup = {(r["case"], r["method"], r["seed"]): r for r in rows}

    def summarize(values):
        return dict(min=float(np.min(values)), median=float(np.median(values)),
                    max=float(np.max(values)))

    def contrast(case, field, baseline):
        values = []
        for seed in SEEDS:
            base_seed = seed if METHODS[baseline][0] else None
            ref = lookup[case, baseline, base_seed][field]
            trial = lookup[case, "ef_tpdf", seed][field]
            values.append(10 * math.log10(trial / ref))
        return summarize(values)

    band = contrast("quiet_sine", "band_lsb2", "tpdf")
    full = contrast("quiet_sine", "full_lsb2", "tpdf")
    idle = contrast("idle_dc", "line1500_lsb2", "ef")
    silence = float(np.mean([lookup["silence", "tpdf", s]["full_lsb2"] for s in SEEDS]))
    exact = lookup["silence", "round", None]["full_lsb2"]
    rail = {m: summarize([r["clip_fraction"] for r in rows
                          if r["case"] == "near_rail" and r["method"] == m]) for m in METHODS}
    return dict(
        H1=dict(band_change_db=band, full_change_db=full,
                supported=band["median"] <= -6 and full["median"] >= 2),
        H2=dict(line_change_db=idle, supported=idle["median"] <= -12),
        H3=dict(round_power_lsb2=exact, mean_tpdf_power_lsb2=silence,
                supported=exact == 0 and silence > 0 and abs(silence - 0.25) <= 0.025),
        H4=dict(near_rail_clip_fraction=rail, supported=rail["tpdf"]["max"] > 0),
        max_parseval_abs_lsb2=max(r["parseval_abs_lsb2"] for r in rows))


def run(folder):
    folder.mkdir(parents=True, exist_ok=True)
    noises = {s: tpdf(s, N) for s in SEEDS}
    zeros = np.zeros(N)
    rows, archive = [], {}
    for case in CASES:
        x = stimulus(case)
        archive[case] = x
        for method, (dithered, feedback) in METHODS.items():
            for seed in (SEEDS if dithered else (None,)):
                codes, *limits = quantize(x, noises[seed] if dithered else zeros, feedback)
                rows.append(dict(case=case, method=method, seed=seed, **measure(x, codes, *limits)))
                suffix = seed if dithered else "fixed"
                archive[f"{case}__{method}__{suffix}"] = codes
    with (folder / "runs.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    np.savez_compressed(folder / "codes.npz", **archive)
    summary = compare(rows)
    rendered = json.dumps(summary, indent=2, allow_nan=False)
    (folder / "summary.json").write_text(rendered + "\n")
    print(rendered)


def trace_key(case, method, seed):
    return f"{case}__{method}__{seed if METHODS[method][0] else 'fixed'}"


def export_spectrum(args):
    with np.load(args.archive, allow_pickle=False) as data:
        codes = data[trace_key(args.case, args.method, args.seed)]
        hz, power = spectrum(codes - data[args.case])
    np.savetxt(args.out, np.column_stack((hz, power)), delimiter=",",
               header="hz,power_lsb2_per_bin", comments="", fmt="%.17g")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="command", required=True)
    simulate = modes.add_parser("run", help="write the complete registered experiment")
    simulate.add_argument("--out", type=Path, required=True)
    spec = modes.add_parser("spectrum", help="export one realized error spectrum as CSV")
    spec.add_argument("--archive", type=Path, required=True)
    spec.add_argument("--case", choices=CASES, required=True)
    spec.add_argument("--method", choices=METHODS, required=True)
    spec.add_argument("--seed", type=int, choices=SEEDS, default=SEEDS[0])
    spec.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "run":
        run(args.out)
    else:
        export_spectrum(args)


if __name__ == "__main__":
    main()
