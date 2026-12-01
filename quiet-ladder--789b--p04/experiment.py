"""Fixed full-scale, paired eight-bit quantization experiment."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import math
import platform
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
RATE = 8000
FREQUENCY = 996
N = 2000
PHASES = 8
LEVELS = range(-72, 7)
METHODS = ("linear", "mulaw")


def compress(x):
    return np.sign(x) * np.log1p(255 * np.abs(x)) / np.log(256.0)


def expand(u):
    x = np.sign(u) * np.expm1(np.log(256.0) * np.abs(u)) / 255
    return np.where(np.abs(u) == 1, u, x)


def encode(x, method):
    x = np.asarray(x, dtype=float)
    if not np.isfinite(x).all():
        raise ValueError("samples must be finite")
    x = np.clip(x, -1, 1)
    if method == "mulaw":
        x = compress(x)
    elif method != "linear":
        raise ValueError("method must be linear or mulaw")
    return (128 + np.floor(127.5 * x)).astype(np.uint8)


def decode(codes, method):
    a = np.asarray(codes)
    if not np.issubdtype(a.dtype, np.integer) or np.any((a < 0) | (a > 255)):
        raise ValueError("codes must be integers between 0 and 255")
    u = (2 * a.astype(float) - 255) / 255
    if method == "linear":
        return u
    if method == "mulaw":
        return expand(u)
    raise ValueError("method must be linear or mulaw")


def test_tone(level, phase):
    # 249 cycles/record. Interleave eight offsets within one angular grid spacing.
    n = np.arange(N)
    angle = (n * (FREQUENCY * N // RATE)) % N
    return 10**(level / 20) * np.sin(2 * np.pi * (angle + phase / PHASES) / N)


def mixed_signal():
    t = np.arange(N) / RATE
    # A bounded additive tone with fixed phases; no blockwise peak normalization.
    voice = (np.sin(2*np.pi*192*t) + 0.55*np.sin(2*np.pi*384*t) +
             0.25*np.sin(2*np.pi*576*t)) / 1.8
    fade = np.minimum(1, np.minimum(t, (N-1)/RATE - t) / 0.012)
    parts = [
        ("silence", 0*t),
        ("weak", 10**(-54/20) * np.sin(2*np.pi*316*t) * fade),
        ("chord", 0.92 * voice * fade),
        ("decay", 0.8 * np.exp(-28*t) * np.sin(2*np.pi*436*t) * fade),
        ("overload", 10**(3/20) * np.sin(2*np.pi*196*t) * fade),
    ]
    return parts


def measure(x, method):
    codes = encode(x, method)
    y = decode(codes, method)
    clipped = np.clip(x, -1, 1)
    error = x - y
    error_power = float(np.mean(error**2))
    signal_power = float(np.mean(x**2))
    if signal_power == 0:
        sqnr = None
    elif error_power == 0:
        sqnr = math.inf
    else:
        sqnr = 10 * math.log10(signal_power / error_power)
    p05, p50, p95 = np.quantile(error, [.05, .5, .95])
    return dict(samples=x.size, signal_power=signal_power, mse=error_power, sqnr_db=sqnr,
                rmse=math.sqrt(error_power), peak_abs_error=np.max(abs(error)),
                error_p05=p05, error_p50=p50, error_p95=p95, codes=np.unique(codes).size,
                overload_fraction=np.mean(abs(x)>1), clip_mse=np.mean((x-clipped)**2),
                inrange_coding_mse=np.mean((clipped-y)**2))


def write_csv(path, records):
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(records[0]))
        w.writeheader()
        w.writerows(records)


def export_mixed(dest):
    segments = mixed_signal()
    x = np.concatenate([part for _, part in segments])
    names = np.repeat([name for name, _ in segments], N)
    linear = encode(x, "linear")
    mulaw = encode(x, "mulaw")
    # Save original double samples and both 8-bit streams legibly, without a third-party format.
    with (dest/"mixed-samples.csv.gz").open("wb") as raw:
        with gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as z:
            with io.TextIOWrapper(z, encoding="utf-8", newline="") as tf:
                writer = csv.writer(tf, lineterminator="\n")
                writer.writerow(["index", "segment", "input_fs", "linear_code", "mulaw_code"])
                writer.writerows(zip(range(x.size), names, x, linear, mulaw))
    metrics = []
    for name, block in [*segments, ("entire", x)]:
        for method in METHODS:
            metrics.append(dict(segment=name, method=method, **measure(block, method)))
    write_csv(dest/"mixed-metrics.csv", metrics)
    for name, data in [("original", x), ("linear", decode(linear,"linear")), ("mulaw",decode(mulaw,"mulaw"))]:
        with wave.open(str(dest/f"listen-{name}.wav"), "wb") as w:
            w.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
            w.writeframes(np.rint(data * (32767 / 2)).astype("<i2").tobytes())


def run(dest):
    dest.mkdir(parents=True, exist_ok=True)
    records = []
    summary = []
    for db in LEVELS:
        paired = {method: [] for method in METHODS}
        for phase in range(PHASES):
            x = test_tone(db, phase)
            for method in METHODS:
                metrics = measure(x, method)
                records.append(dict(peak_dbfs=db, phase_index=phase, method=method, **metrics))
                paired[method].append(metrics)
        row = dict(peak_dbfs=db)
        for method, replicates in paired.items():
            sqnrs = [r["sqnr_db"] for r in replicates]
            row[method+"_sqnr"] = 10*math.log10(
                sum(r["signal_power"] for r in replicates) / sum(r["mse"] for r in replicates))
            row[method+"_phase_min"] = min(sqnrs)
            row[method+"_phase_max"] = max(sqnrs)
        row["mulaw_minus_linear_db"] = row["mulaw_sqnr"] - row["linear_sqnr"]
        row["overload_fraction"] = np.mean([r["overload_fraction"] for r in paired["linear"]])
        summary.append(row)
    write_csv(dest/"sweep.csv", records)
    write_csv(dest/"levels.csv", summary)
    export_mixed(dest)
    from figure import plot
    plot(summary, dest/"sweep.png")
    import matplotlib
    source_files = ["experiment.py", "figure.py", "check.py", "spike.py", "verify.sh", "phase_limits.py"]
    sources = {name: hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in source_files}
    info = dict(version="1.0", python=platform.python_version(), numpy=np.__version__,
                matplotlib=matplotlib.__version__, sample_rate_hz=RATE, tone_hz=FREQUENCY,
                samples_per_record=N, phase_offsets=PHASES, rows=len(records), sources=sources)
    (dest/"run.json").write_text(json.dumps(info, indent=2)+"\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="output directory")
    args = parser.parse_args()
    rows = run(args.out)
    for row in rows:
        if row["peak_dbfs"] in (-72, -60, -36, -18, 0, 3, 6):
            print(f"{row['peak_dbfs']:+3d} dBFS  linear {row['linear_sqnr']:7.2f} dB"
                  f"  µ-law {row['mulaw_sqnr']:7.2f} dB  Δ {row['mulaw_minus_linear_db']:+7.2f} dB")
