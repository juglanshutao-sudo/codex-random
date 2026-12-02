"""Compare sample variance algorithms against the exact stored-input reference."""
import argparse
from fractions import Fraction
import json
import re
import sys
from pathlib import Path

from moments import analyze, source_sample

# Keep file tokens in decimal scientific notation so their source meaning is unambiguous.
DECIMAL = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE]([+-]?\d+))?\Z")


def decimal(text):
    m = DECIMAL.fullmatch(text)
    if not m or len(text) > 256 or (m[1] and abs(int(m[1])) > 1000):
        raise ValueError("expected a finite decimal of ≤256 characters and exponent magnitude ≤1000")
    return Fraction(text)


def file_samples(lines, offset):
    source = []
    for n, line in enumerate(lines, 1):
        for token in line.partition("#")[0].split():
            try:
                source.append(decimal(token) + offset)
            except ValueError as e:
                raise ValueError(f"line {n}, token {token[:48]!r}: {e}") from e
    return source


def format_error(record, metric):
    q = record[metric + "_exact"]
    if q is None:
        return "undefined"
    approx = record[metric]
    if approx is None or (approx == 0 and q != "0"):
        return q
    return f"{approx:.7g}"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, help="whitespace-separated decimal samples; use - for stdin")
    p.add_argument("--count", type=int, help="synthetic sample count (default 257)")
    p.add_argument("--seed", type=int, default=0, help="data and shuffle seed (default 0)")
    p.add_argument("--offset", default="0", help="decimal shift applied before storage (default 0)")
    p.add_argument("--order", choices=["given", "sorted", "shuffled"], default="given")
    p.add_argument("--chunk", type=int, default=16, help="positive contiguous leaf size (default 16)")
    p.add_argument("--trace", action="store_true", help="include both trees' indexed merge records")
    p.add_argument("--json", action="store_true", help="emit JSON with exact fractional errors")
    p.add_argument("--shifted", action="store_true", help="include translated, corrected two-pass estimate")
    a = p.parse_args()
    try:
        if a.chunk < 1:
            raise ValueError("chunk size must be positive")
        shift = decimal(a.offset)
        if a.input is not None:
            if a.count is not None:
                raise ValueError("--count applies only to generated samples")
            if str(a.input) == "-":
                samples = file_samples(sys.stdin, shift)
            else:
                with a.input.open(encoding="utf-8") as lines:
                    samples = file_samples(lines, shift)
        else:
            count = 257 if a.count is None else a.count
            if count < 2:
                raise ValueError("sample variance requires at least two samples")
            samples = source_sample(a.seed, count, shift)
        report = analyze(samples, a.order, a.seed, a.chunk, a.trace, a.shifted)
    except (OSError, UnicodeError, ValueError, OverflowError) as e:
        p.error(str(e))

    if a.json:
        print(json.dumps(report, indent=2, allow_nan=False))
        return
    print(f"n={report['n']}  distinct stored={report['distinct_stored']}  "
          f"order={a.order}  chunk={a.chunk}")
    print(f"Stored-input sample variance (exact): {report['reference_exact']}")
    print(f"Storage change in sample variance (stored − source): {report['storage_variance_delta_exact']}")
    print(f"{'method':<12} {'sample variance':>19} {'absolute error':>19} {'relative error':>19}")
    for k, v in report["methods"].items():
        if v["status"] == "ok":
            print(f"{k:<12} {v['value']:>19.11g} {format_error(v, 'absolute'):>19} "
                  f"{format_error(v, 'relative'):>19}")
        else:
            print(f"{k:<12} {v['status']}")
    if a.trace:
        print(json.dumps(report["trace"], indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
