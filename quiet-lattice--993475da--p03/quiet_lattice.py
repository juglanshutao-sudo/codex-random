"""Reproduce the Quiet Lattice signed PCM quantizer experiment."""
import argparse
import csv
import json
from pathlib import Path
import wave

import numpy as np

SIZE = 16384
RATE = 16000
TONE_BIN = 503
SEED = 993475
TRIALS = 12
METHODS = ("plain", "tpdf", "sub")
LEVELS = (0.25, 2.25, 32.25, 130.0)
OFFSETS = np.linspace(-0.5, 0.5, 17)


def draws(master, trial):
    """Independent streams between trials; shared random numbers across conditions."""
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence([master, trial])))
    return rng.uniform(-0.5, 0.5, (2, SIZE))


def sine(level):
    return level * np.sin(2 * np.pi * TONE_BIN * np.arange(SIZE) / SIZE + 0.123)


def quantize(source, method, u, v):
    if method == "plain":
        offset = 0.0
    elif method == "tpdf":
        offset = u + v
    elif method == "sub":
        offset = u
    else:
        raise ValueError(f"Unknown method {method}")
    shifted = source + offset
    lower = np.floor(shifted)
    # At a half step, adding 0.5 to the input can round its lower neighbor up.
    # Compare to the exactly representable boundary of the current PCM cell.
    unbounded = lower + (shifted >= lower + 0.5)
    codes = unbounded.clip(-128, 127).astype(np.int8)
    decoded = codes.astype(float) - (u if method == "sub" else 0.0)
    return codes, decoded, unbounded != codes


def line_powers(error):
    # For this even-length real record, all measured bins are strictly between DC and Nyquist.
    bins = np.arange(1, 10) * TONE_BIN
    return 2 * abs(np.fft.rfft(error)[bins] / SIZE) ** 2


def uniform_distance(values):
    """Two-sided one-sample Kolmogorov distance to U[-.5,.5]."""
    theory_cdf = np.clip(np.sort(values) + 0.5, 0.0, 1.0)
    ranks = np.arange(1, values.size + 1) / values.size
    return max(np.max(ranks - theory_cdf), np.max(theory_cdf - ranks + 1 / values.size))


def save_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        out = csv.DictWriter(handle, fieldnames=rows[0].keys(), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def mean(rows, column):
    return float(np.mean([r[column] for r in rows]))


def main_experiment(out, master):
    out.mkdir(parents=True, exist_ok=True)
    tone_rows, dc_trials, dc_pooled = [], [], []
    streams = [draws(master, i) for i in range(TRIALS)]
    for level in LEVELS:
        x = sine(level)
        for i, (u, v) in enumerate(streams):
            for method in METHODS:
                _, y, saturated = quantize(x, method, u, v)
                e = y - x
                lines = line_powers(e)
                tone_rows.append(dict(level_lsb=level, trial=i, method=method,
                                      mean_error=e.mean(), error_variance=e.var(),
                                      error_power=np.mean(e**2), saturated=int(saturated.sum()),
                                      fundamental_power=lines[0], harmonic_power=lines[1:].sum(),
                                      **{f"h{j}_power": p for j, p in enumerate(lines[1:], 2)}))
    for offset in OFFSETS:
        for method in METHODS:
            all_errors = []
            for i, (u, v) in enumerate(streams):
                _, y, _ = quantize(np.full(SIZE, offset), method, u, v)
                e = y - offset
                dc_trials.append(dict(offset_lsb=offset, trial=i, method=method,
                                      mean_error=e.mean(), variance=e.var(),
                                      near_zero_prob=np.mean(abs(e) < 0.25)))
                all_errors.append(e)
            e = np.concatenate(all_errors)
            dc_pooled.append(dict(offset_lsb=offset, method=method, samples=len(e),
                                  mean_error=e.mean(), variance=e.var(),
                                  near_zero_prob=np.mean(abs(e) < 0.25),
                                  uniform_ks=uniform_distance(e)))
    save_csv(out / "tone-trials.csv", tone_rows)
    save_csv(out / "dc-trials.csv", dc_trials)
    save_csv(out / "dc-pooled.csv", dc_pooled)

    def tones(method, level):
        return [r for r in tone_rows if r["method"] == method and r["level_lsb"] == level]

    plain_power = mean(tones("plain", 2.25), "harmonic_power")
    results = {}
    for method, theory in (("tpdf", 0.25), ("sub", 1 / 12)):
        primary = tones(method, 2.25)
        dc = [r for r in dc_pooled if r["method"] == method]
        reduction = 10 * np.log10(plain_power / mean(primary, "harmonic_power"))
        max_mean = max(abs(r["mean_error"]) for r in dc)
        max_var_gap = max(abs(r["variance"] - theory) for r in dc)
        max_ks = max(r["uniform_ks"] for r in dc)
        probability_gap = dc[8]["near_zero_prob"] - dc[-1]["near_zero_prob"]
        results[method] = dict(
            harmonic_reduction_db=reduction, h1_reduction_at_least_20db=bool(reduction >= 20),
            max_abs_dc_mean=max_mean, max_dc_variance_gap=max_var_gap,
            h2_moments=bool(max_mean < 0.01 and max_var_gap < 0.005),
            max_dc_uniform_ks=max_ks, zero_minus_half_near_zero_probability=probability_gap,
            h2_distribution=bool(max_ks < 0.01 if method == "sub" else probability_gap > 0.65),
            unclipped_error_power=mean(primary, "error_power"),
            overload_saturation_fraction=mean(tones(method, 130), "saturated") / SIZE,
            overload_error_variance=mean(tones(method, 130), "error_variance"))
    summary = dict(seed=master, sample_rate=RATE, samples_per_trial=SIZE, trials=TRIALS,
                   tone_bin=TONE_BIN, phase_radians=0.123, tone_hz=TONE_BIN*RATE/SIZE,
                   plain_primary_harmonic_power=plain_power, results=results)
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


def sample_rows(x, u, v, n):
    outputs = {method: quantize(x, method, u, v) for method in METHODS}
    for i in range(n):
        row = dict(sample=i, x_lsb=x[i], u_lsb=u[i], v_lsb=v[i])
        for method, (codes, decoded, saturated) in outputs.items():
            row.update({f"{method}_code": int(codes[i]), f"{method}_decoded": decoded[i],
                        f"{method}_error": decoded[i] - x[i], f"{method}_saturated": int(saturated[i])})
        yield row


def demo(out, master):
    out.mkdir(parents=True, exist_ok=True)
    x = sine(2.25)
    u, v = draws(master, 0)
    save_csv(out / "sample-excerpt.csv", list(sample_rows(x, u, v, 128)))
    # A shared playback gain preserves relative levels; high-resolution WAV carries fractional decodes.
    gap = np.zeros(RATE // 4)
    segments = [x] + [quantize(x, m, u, v)[1] for m in METHODS]
    audio = np.concatenate([np.r_[gap, section] for section in segments])
    pcm = np.rint(audio * 6000).astype("<i2")
    with wave.open(str(out / "four-ways.wav"), "wb") as w:
        w.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        w.writeframes(pcm.tobytes())


def cli():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=["experiment", "demo", "trial"])
    p.add_argument("--out", type=Path, required=True, help="directory for experiment/demo, CSV path for trial")
    p.add_argument("--seed", type=int, default=SEED)
    p.add_argument("--trial", type=int, default=0, help="trial index for a sample-level CSV")
    group = p.add_mutually_exclusive_group()
    group.add_argument("--sine", type=float, help="peak amplitude in LSB for trial, default 2.25")
    group.add_argument("--dc", type=float, help="constant amplitude in LSB for trial")
    a = p.parse_args()
    if a.seed < 0 or a.trial < 0:
        p.error("seed and trial must be nonnegative")
    if a.command != "trial" and (a.sine is not None or a.dc is not None or a.trial):
        p.error("--sine, --dc and --trial apply only to trial")
    if a.command == "experiment":
        main_experiment(a.out, a.seed)
    elif a.command == "demo":
        demo(a.out, a.seed)
    else:
        level = a.dc if a.dc is not None else (2.25 if a.sine is None else a.sine)
        if not np.isfinite(level) or abs(level) > 1e6:
            p.error("trial level must be finite and within ±1000000 LSB")
        x = np.full(SIZE, a.dc) if a.dc is not None else sine(level)
        u, v = draws(a.seed, a.trial)
        a.out.parent.mkdir(parents=True, exist_ok=True)
        save_csv(a.out, list(sample_rows(x, u, v, SIZE)))


if __name__ == "__main__":
    cli()
