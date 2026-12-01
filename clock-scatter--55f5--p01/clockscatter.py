"""Allan variance for an evenly sampled scalar fractional-frequency trace."""
import argparse
import csv
import math
import sys
from dataclasses import dataclass
from pathlib import Path


METHODS = ("overlap", "aligned")


@dataclass(frozen=True)
class Estimate:
    avar: float | None
    valid: int
    candidates: int


class Trace:
    """Keep missing positions explicit and reuse gap counts across scales."""

    def __init__(self, samples):
        self.samples = tuple(samples)
        self.missing = [0]
        for value in self.samples:
            if value is not None and not math.isfinite(value):
                raise ValueError("samples must be finite numbers or None for gaps")
            self.missing.append(self.missing[-1] + (value is None))

    def estimate(self, m, method="overlap"):
        if type(m) is not int or m <= 0:
            raise ValueError("m must be a positive integer")
        if method not in METHODS:
            raise ValueError(f"method must be one of {METHODS}")
        stride = 1 if method == "overlap" else m
        starts = range(0, len(self.samples)-2*m+1, stride)
        terms = []
        for start in starts:
            if self.missing[start+2*m] != self.missing[start]:
                continue
            # Difference first so a large constant frequency offset cancels.
            delta = math.fsum((self.samples[k+m]-self.samples[k])/m
                              for k in range(start,start+m))
            terms.append((0.5*delta)*delta)
        if not terms:
            return Estimate(None,0,len(starts))
        value = math.fsum(x/len(terms) for x in terms)
        if not math.isfinite(value):
            raise ValueError("variance exceeds the numeric range; rescale the trace")
        return Estimate(value,len(terms),len(starts))


def estimate(samples, m, method="overlap"):
    """Average half-squared adjacent m-block mean differences on one grid."""
    return Trace(samples).estimate(m,method)


def read_trace(stream):
    rows = csv.reader(stream,strict=True)
    if next(rows,None) != ["index","y"]:
        raise ValueError("CSV header must be index,y")
    data = []
    for row in rows:
        if len(row) != 2:
            raise ValueError(f"line {rows.line_num}: expected two columns")
        if row[0].strip() != str(len(data)):
            raise ValueError(f"line {rows.line_num}: expected index {len(data)}; represent gaps with NA")
        token = row[1].strip()
        if token in ("","NA"):
            data.append(None)
            continue
        try:
            value = float(token)
        except ValueError as exc:
            raise ValueError(f"line {rows.line_num}: invalid fractional frequency") from exc
        if not math.isfinite(value):
            raise ValueError(f"line {rows.line_num}: expected a finite value or NA")
        data.append(value)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command",required=True)
    analyze = sub.add_parser("analyze",help="estimate the stability of one indexed CSV trace")
    analyze.add_argument("trace",type=Path,help="CSV file with columns index,y")
    analyze.add_argument("--m",nargs="+",type=int,default=[1,2,4,8],help="samples per block")
    analyze.add_argument("--period",type=float,default=1,help="seconds between samples")
    bench = sub.add_parser("experiment",help="reproduce the preregistered paired-trace study")
    bench.add_argument("output",type=Path,help="new or empty output directory")
    args = parser.parse_args()
    try:
        if args.command == "experiment":
            from experiment import reproduce
            reproduce(args.output)
            return
        if not math.isfinite(args.period) or args.period <= 0:
            raise ValueError("period must be finite and positive")
        if any(m < 1 or not math.isfinite(m*args.period) for m in args.m):
            raise ValueError("m must be positive and tau must be finite")
        with args.trace.open(newline="",encoding="utf-8-sig") as stream:
            trace = Trace(read_trace(stream))
        writer = csv.writer(sys.stdout,lineterminator="\n")
        writer.writerow(("method","m","tau_seconds","avar","adev","valid","candidates"))
        for m in args.m:
            for method in METHODS:
                result = trace.estimate(m,method)
                adev = None if result.avar is None else math.sqrt(result.avar)
                writer.writerow((method,m,args.period*m,result.avar,adev,result.valid,result.candidates))
    except (OSError,ValueError,OverflowError,csv.Error) as exc:
        parser.exit(2,f"clockscatter: {exc}\n")


if __name__ == "__main__":
    main()
