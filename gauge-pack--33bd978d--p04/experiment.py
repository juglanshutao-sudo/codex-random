"""Reproduce the frozen synthetic suite and the stored two-gauge observation."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import random
import statistics
import struct

from gaugepack import check_sample, decode, encode

HERE = Path(__file__).resolve().parent
SEEDS = range(4100, 4116)
LENGTH = 4099


def synthetic(seed, dwell=128, amplitude="high", kind="mixed"):
    rng = random.Random(seed)
    walk = bool(rng.randrange(2))
    values = [100_000]
    while len(values) < LENGTH:
        span = rng.randint(3 * dwell // 4, 5 * dwell // 4)
        slope = rng.choice((-1, 1)) * rng.randint(96, 192)
        for _ in range(min(span, LENGTH - len(values))):
            if kind == "flat":
                step = 0
            elif (kind == "mixed" and walk) or kind == "walk":
                step = rng.choice((-1, 1)) * rng.randint(50, 62)
            else:
                step = slope + rng.randint(-3, 3)
            if amplitude == "low":
                step = (1 if step >= 0 else -1) * (abs(step) // 8)
            values.append(values[-1] + step)
        walk = not walk
    return values


def trace_digest(values):
    return hashlib.sha256(b"".join(struct.pack("<i", v) for v in values)).hexdigest()


def checked(values, mode, block):
    data, costs = encode(values, mode, block)
    if decode(data) != values or len(data) != costs.size:
        raise RuntimeError(f"reconstruction or accounting failed for {mode}, B={block}")
    return costs


def measure(values, name, seed, dwell, amplitude, blocks):
    digest = trace_digest(values)
    first = checked(values, "delta", 32)
    second = checked(values, "second", 32)
    best = min(first.size, second.size)
    for block in blocks:
        adaptive = checked(values, "adaptive", block)
        packed = checked(values, "packed", block)
        if packed.residuals != adaptive.residuals:
            raise RuntimeError("changing selector layout altered the chosen residual bytes")
        yield dict(trace=name, seed=seed, dwell=dwell, amplitude=amplitude, block=block,
                   count=len(values), sha256_int32le=digest, fixed_header=first.header,
                   warmup=first.warmup, delta_payload=first.residuals,
                   second_payload=second.residuals, delta_bytes=first.size,
                   second_bytes=second.size, fixed_best_bytes=best,
                   adaptive_header=adaptive.header, selectors=adaptive.selectors,
                   adaptive_payload=adaptive.residuals, adaptive_bytes=adaptive.size,
                   first_blocks=adaptive.first_blocks, second_blocks=adaptive.second_blocks,
                   saved_bytes=best - adaptive.size, packed_selectors=packed.selectors,
                   packed_bytes=packed.size, packed_saved_bytes=best - packed.size)


def summary(rows):
    groups = {}
    for row in rows:
        group = tuple(row[k] for k in ("trace", "dwell", "amplitude", "block"))
        groups.setdefault(group, []).append(row)
    output = []
    for (name, dwell, amplitude, block), group in groups.items():
        best = sum(r["fixed_best_bytes"] for r in group)
        adaptive = sum(r["adaptive_bytes"] for r in group)
        packed = sum(r["packed_bytes"] for r in group)
        samples = sum(r["count"] for r in group)
        savings = [100 * r["saved_bytes"] / r["fixed_best_bytes"] for r in group]
        output.append(dict(trace=name, dwell=dwell, amplitude=amplitude, block=block,
                           n=len(group), samples=samples, fixed_best_bytes=best,
                           adaptive_bytes=adaptive, saved_bytes=best - adaptive,
                           pct_saved=round(100 * (best - adaptive) / best, 5),
                           bits_per_sample=round(8 * adaptive / samples, 5),
                           trace_min_pct=round(min(savings), 5),
                           trace_median_pct=round(statistics.median(savings), 5),
                           trace_max_pct=round(max(savings), 5), packed_bytes=packed,
                           packed_pct_saved=round(100 * (best - packed) / best, 5)))
    return output


def write_table(path, rows):
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read_observed(path):
    columns = ("MemAvailable_kib", "Dirty_kib")
    observed = {name: [] for name in columns}
    previous = -1
    with path.open(newline="") as handle:
        reader = csv.DictReader(handle)
        if not {"elapsed_us", *columns} <= set(reader.fieldnames or ()):
            raise ValueError("missing observed CSV column")
        for index, row in enumerate(reader, start=2):
            try:
                elapsed = int(row["elapsed_us"])
                if elapsed <= previous:
                    raise ValueError("elapsed_us must be nonnegative and strictly increasing")
                previous = elapsed
                for name in columns:
                    value = int(row[name])
                    check_sample(value)
                    observed[name].append(value)
            except (TypeError, ValueError) as error:
                raise ValueError(f"observed CSV line {index}: {error}") from error
    if len(observed[columns[0]]) < 3:
        raise ValueError("observed panel requires at least three samples")
    return observed


def run(directory, observed):
    observed_values = read_observed(observed)
    directory.mkdir(parents=True, exist_ok=True)
    primary_inputs = directory / "primary"
    primary_inputs.mkdir(exist_ok=True)
    rows = []
    for seed in SEEDS:
        for dwell in (8, 32, 128, 512):
            for amplitude in ("high", "low"):
                values = synthetic(seed, dwell, amplitude)
                if dwell == 128 and amplitude == "high":
                    path = primary_inputs / f"{seed}.txt"
                    path.write_text("".join(f"{v}\n" for v in values))
                rows.extend(measure(values, "mixed", seed, dwell, amplitude, (8, 32, 128)))
        for kind in ("flat", "ramp", "walk"):
            rows.extend(measure(synthetic(seed, kind=kind), kind, seed, 128, "high", (32,)))
    for name, values in observed_values.items():
        rows.extend(measure(values, name, "", "", "observed", (8, 32, 128)))
    write_table(directory / "traces.csv", rows)
    groups = summary(rows)
    write_table(directory / "conditions.csv", groups)
    primary = next(g for g in groups if (g["trace"], g["dwell"], g["amplitude"], g["block"])
                   == ("mixed", 128, "high", 32))
    # Use exact integer arithmetic for the registered 5% decision.
    result = dict(primary=primary, supported=100 * primary["saved_bytes"] >=
                  5 * primary["fixed_best_bytes"], trace_conditions=len(rows),
                  all_checked_frames_roundtrip=True)
    (directory / "decision.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="writable results directory")
    parser.add_argument("--observed", type=Path, default=HERE / "evidence/kernel_snapshot.csv")
    args = parser.parse_args()
    try:
        run(args.out, args.observed)
    except (OSError, ValueError) as error:
        parser.exit(2, f"experiment: {error}\n")
