"""Run the frozen four-cell experiment and save all paired observations."""
import argparse
from contextlib import contextmanager
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import platform

import numpy as np

from relax import design, solve


RECEIPT = "cab2cc34b06953d88d844a56d5975b02102b8daa"
PROTOCOL_SHA = "d6012995d591af218040271794c37851190aaaf25af0f1448aa5266b551a92f8"
TAUS = np.array([.3, 2.])
TRUTH = np.array([.35, 1.2, .6])
STRAIN = .01
SD = .03
TIMES = np.geomspace(.25, 12, 32)
CELLS = [(.12, .95), (.12, 1.05), (1.2, .95), (1.2, 1.05)]


def seed(channel, cell):
    digest = hashlib.sha256(f"P04|{RECEIPT}|{channel}|{cell}".encode()).digest()
    return int.from_bytes(digest[:8], "big")


def midpoint_signal(times, duration):
    ages = times[:, None] + (np.arange(1024) + .5) * duration / 1024
    signal = np.full(ages.shape, TRUTH[0])
    for amplitude, tau in zip(TRUTH[1:], TAUS, strict=True):
        signal += amplitude * np.exp(-ages / tau)
    return signal.mean(axis=1)


def loss(estimates):
    relative_error = estimates[1:, :] / TRUTH[1:, None] - 1
    return np.mean(relative_error**2, axis=0)


def bootstrap(step, ramp, rng, count=2000):
    # Both vectors use exactly the same draw of whole curve indices.
    sample = rng.integers(0, len(step), size=(count, len(step)))
    return np.sqrt(ramp[sample].mean(axis=1) / step[sample].mean(axis=1))


def decision(intervals):
    if all(upper <= .8 for _, upper in intervals):
        return "supported"
    if any(lower > .8 for lower, _ in intervals):
        return "refuted"
    return "inconclusive"


@contextmanager
def compressed_csv(path):
    with path.open("wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as zipped:
            with io.TextIOWrapper(zipped, encoding="utf-8", newline="") as handle:
                yield csv.writer(handle, lineterminator="\n")


def run_cell(index, duration, scale, curves, resamples):
    rng = np.random.Generator(np.random.PCG64(seed("noise", index)))
    mean = midpoint_signal(TIMES, duration)
    observations = mean + rng.normal(0, SD, size=(1000, len(TIMES)))
    matrices = [design(TIMES, d, TAUS) for d in [0, duration * scale]]
    step, ramp = [solve(x, observations.T) for x in matrices]
    step_loss, ramp_loss = loss(step), loss(ramp)
    draws = bootstrap(step_loss, ramp_loss, np.random.Generator(np.random.PCG64(seed("bootstrap", index))))
    for trial in range(len(observations)):
        curves.writerow([index, trial, *step[:, trial], *ramp[:, trial], step_loss[trial],
                         ramp_loss[trial], *(observations[trial] * 1e6 * STRAIN)])
    resamples.writerows((index, i, ratio) for i, ratio in enumerate(draws))
    rms_step, rms_ramp = np.sqrt([step_loss.mean(), ramp_loss.mean()])
    return {
        "cell": index, "actual_duration_s": duration, "reported_duration_s": duration*scale,
        "noise_seed": seed("noise", index), "bootstrap_seed": seed("bootstrap", index),
        "rmse_step": rms_step, "rmse_ramp": rms_ramp, "ratio": rms_ramp / rms_step,
        "interval": np.percentile(draws, [.625, 99.375], method="linear").tolist(),
        "step_mean_mpa": step.mean(axis=1).tolist(), "ramp_mean_mpa": ramp.mean(axis=1).tolist(),
        "negative_arm_counts": [int(np.sum(est[1:] < 0)) for est in (step, ramp)],
        "maximum_prediction_gap_pa": float(np.max(np.abs(matrices[0] @ step - matrices[1] @ ramp))
                                           * STRAIN * 1e6),
        "max_midpoint_bias_mpa": float(np.max(np.abs(mean - design(TIMES, duration, TAUS) @ TRUTH))),
    }


def run(out):
    protocol = Path(__file__).with_name("PROTOCOL.md")
    if hashlib.sha256(protocol.read_bytes()).hexdigest() != PROTOCOL_SHA:
        raise ValueError("pre-registration checksum mismatch")
    out.mkdir(parents=True, exist_ok=True)
    targets = ["curves.csv.gz", "resamples.csv.gz", "summary.json"]
    if any((out / name).exists() for name in targets):
        raise ValueError("choose a fresh output directory to preserve earlier evidence")
    with compressed_csv(out / targets[0]) as curves, compressed_csv(out / targets[1]) as resamples:
        curves.writerow(["cell", "trial", *(f"{m}_{k}_mpa" for m in ("step", "ramp")
                                            for k in ("equilibrium", "fast", "slow")),
                         "step_loss", "ramp_loss", *(f"stress_pa_{i:02d}" for i in range(len(TIMES)))])
        resamples.writerow(["cell", "draw", "rmse_ratio"])
        cells = [run_cell(i, d, s, curves, resamples) for i, (d, s) in enumerate(CELLS)]
    summary = {
        "receipt": RECEIPT, "protocol_sha256": PROTOCOL_SHA, "python": platform.python_version(),
        "numpy": np.__version__, "random_generator": "PCG64",
        "hold_times_s": TIMES.tolist(), "taus_s": TAUS.tolist(), "true_moduli_mpa": TRUTH.tolist(),
        "final_strain": STRAIN, "normalized_noise_sd_mpa": SD, "curves_per_cell": 1000,
        "resamples_per_cell": 2000, "cells": cells,
        "maximum_ratio": max(c["ratio"] for c in cells),
        "maximum_upper_bound": max(c["interval"][1] for c in cells),
        "decision": decision(c["interval"] for c in cells),
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    return summary


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, required=True, help="new evidence output directory")
    args = cli.parse_args()
    try:
        result = run(args.out)
        print(json.dumps({k: result[k] for k in ("maximum_ratio", "maximum_upper_bound", "decision")}))
    except (ValueError, OSError) as err:
        cli.error(str(err))
