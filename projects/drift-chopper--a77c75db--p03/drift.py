#!/usr/bin/env python3
"""Four-read polarity reversal analysis. Voltages are in µV, time in seconds."""
import argparse
import csv
import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path

ABAB = (1, -1, 1, -1)
ABBA = (1, -1, -1, 1)


def four_finite(values, name):
    values = tuple(float(value) for value in values)
    if len(values) != 4 or not all(map(math.isfinite, values)):
        raise ValueError(f"{name} requires four finite numbers")
    return values


def dot(left, right):
    return math.fsum(a*b for a, b in zip(left, right, strict=True))


@dataclass(frozen=True)
class Certificate:
    weights: tuple
    gain: float
    offset: float
    linear: float
    quadratic: float
    noise_factor: float

    def estimate(self, readings):
        return dot(self.weights, four_finite(readings, "readings"))


def certificate(times, signs, adjusted):
    times = four_finite(times, "times")
    if any(b <= a for a, b in zip(times, times[1:])):
        raise ValueError("time_s must increase strictly")
    signs = tuple(signs)
    if signs not in (ABAB, ABBA):
        raise ValueError("expected ABAB (+-+-) or ABBA (+--+) polarities")
    # The polynomial drift and displayed moments use the first reading as time zero.
    elapsed = [value - times[0] for value in times]
    if not all(math.isfinite(x*x) for x in elapsed):
        raise ValueError("observation span is too large to compute a second moment")
    if adjusted:
        unit_time = [x/elapsed[-1] for x in elapsed]
        average = math.fsum(unit_time)/4
        centered = [x - average for x in unit_time]
        slope = dot(signs, centered) / dot(centered, centered)
        residual = [s - slope*x for s, x in zip(signs, centered)]
        scale = dot(residual, residual)
        weights = tuple(x / scale for x in residual)
    else:
        weights = tuple(s/4 for s in signs)
    return Certificate(weights, dot(weights, signs), math.fsum(weights),
                       dot(weights, elapsed), dot(weights, [x*x for x in elapsed]),
                       dot(weights, weights))


def read_cycle(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        fields = {"time_s", "sign", "reading_uv"}
        if not fields.issubset(reader.fieldnames or []):
            raise ValueError("CSV requires the columns time_s,sign,reading_uv")
        rows = list(reader)
    if len(rows) != 4:
        raise ValueError("CSV must contain exactly four readings from one cycle")
    try:
        times = four_finite([r["time_s"] for r in rows], "times")
        signs = tuple(int(r["sign"]) for r in rows)
        readings = four_finite([r["reading_uv"] for r in rows], "readings")
    except (TypeError, ValueError) as exc:
        raise ValueError(f"invalid CSV value: {exc}") from exc
    certificate(times, signs, False)
    return times, signs, readings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    analysis = commands.add_parser("analyze", help="analyze one four-reading CSV")
    analysis.add_argument("csv", type=Path)
    analysis.add_argument("--sigma", type=float, help="known per-reading white-noise SD (µV)")
    experiment = commands.add_parser("experiment", help="reproduce the preregistered simulation")
    experiment.add_argument("--out", type=Path, required=True, help="output directory")
    args = parser.parse_args()
    try:
        if args.command == "experiment":
            from study import run
            success = run(args.out)
            raise SystemExit(0 if success else 1)
        if args.sigma is not None and (not math.isfinite(args.sigma) or args.sigma < 0):
            raise ValueError("--sigma must be finite and nonnegative")
        times, signs, readings = read_cycle(args.csv)
        report = {"time_origin_s": times[0], "span_s": times[-1] - times[0],
                  "sequence": "".join("A" if s == 1 else "B" for s in signs)}
        for name, adjusted in [("equal", False), ("linear_corrected", True)]:
            cert = certificate(times, signs, adjusted)
            report[name] = {**asdict(cert), "estimate_uv": cert.estimate(readings)}
            if args.sigma is not None:
                report[name]["standard_uncertainty_uv"] = args.sigma*math.sqrt(cert.noise_factor)
        print(json.dumps(report, indent=2, allow_nan=False))
    except (ValueError, OSError, OverflowError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
