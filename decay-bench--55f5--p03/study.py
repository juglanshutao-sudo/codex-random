"""Run the frozen DecayBench experiment and emit a deterministic evidence directory."""
import argparse
import csv
import json
import random
import statistics
import struct
import wave
from pathlib import Path

from decay import estimate

RATE = 8000
RTS = (0.35, 0.7, 1.2)
SNRS = (35, 42, 65)
SEEDS = range(101, 109)


def measurement(rt, snr, seed, duration_ratio=1.8, kind="stationary"):
    rng = random.Random(seed)
    values = []
    count = round(rt * duration_ratio * RATE)
    for i in range(count):
        t = i / RATE
        elapsed = t / rt
        if kind == "two_slope" and t > 0.18:
            elapsed = 0.18 / rt + (t - 0.18) / (2.4 * rt)
        noise_gain = 10 ** (-snr / 20)
        if kind == "changing_noise" and i >= 15 * count // 16:
            noise_gain *= 8
        values.append(rng.gauss(0, 1) * 10 ** (-3 * elapsed) + rng.gauss(0, 1) * noise_gain)
    return values


def row_for(samples, rt, snr, seed, kind):
    row = {"case": kind, "seed": seed, "rate_hz": RATE, "n": len(samples),
           "generating_rt_s": rt, "initial_snr_db": snr}
    for method, result in estimate(samples, RATE).items():
        value = result["t20_s"]
        row.update({method + "_s": value, method + "_status": result.get("reason", "ok"),
                    method + "_r2": result.get("r2"),
                    method + "_relative_error": abs(value / rt - 1) if value and rt else None})
    return row


def summarize(rows):
    evaluated = [row for row in rows if row["baseline_s"] is not None and row["compensated_s"] is not None]
    def median(key):
        return statistics.median(row[key] for row in evaluated) if evaluated else None
    baseline = median("baseline_relative_error")
    candidate = median("compensated_relative_error")
    coverage = sum(row["compensated_s"] is not None for row in rows) / len(rows)
    reduction = 1 - candidate / baseline if baseline else None
    return {"total": len(rows), "paired": len(evaluated), "candidate_coverage": coverage,
            "paired_baseline_median_abs_relative_error": baseline,
            "paired_candidate_median_abs_relative_error": candidate, "relative_reduction": reduction}


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf8") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_example(path):
    data = measurement(0.7, 35, 101)
    gain = 32000 / max(map(abs, data))
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 2, RATE, len(data), "NONE", "uncompressed"))
        wav.writeframes(b"".join(struct.pack("<h", round(s * gain)) for s in data))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="output directory")
    out = parser.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    rows = [row_for(measurement(rt, snr, seed), rt, snr, seed, "stationary")
            for rt in RTS for snr in SNRS for seed in SEEDS]
    adverse = [
        row_for([0.0] * RATE, None, None, None, "silence"),
        row_for(measurement(0.7, 42, 101, 0.12), 0.7, 42, 101, "short_capture"),
        row_for(measurement(0.7, 42, 101, kind="changing_noise"), 0.7, 42, 101, "changing_noise"),
        row_for(measurement(0.7, 42, 101, kind="two_slope"), None, 42, 101, "two_slope"),
    ]
    primary = summarize([row for row in rows if row["initial_snr_db"] in (35, 42)])
    reduction = primary["relative_reduction"]
    passed = reduction is not None and reduction >= 0.25 and primary["candidate_coverage"] >= 0.90
    summary = {"verdict_in_frozen_grid": "supported" if passed else "refuted",
               "primary": primary,
               "by_snr_db": {snr: summarize([row for row in rows if row["initial_snr_db"] == snr])
                             for snr in SNRS}}
    write_csv(out / "grid.csv", rows)
    write_csv(out / "adverse.csv", adverse)
    (out / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    write_example(out / "example.wav")
    print(json.dumps(summary, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
