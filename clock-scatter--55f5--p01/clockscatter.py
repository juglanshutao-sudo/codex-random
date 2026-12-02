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
    """Indexed binary64 frequency samples with exact dyadic prefix sums."""

    def __init__(self, samples):
        ratios = []
        self.missing = [0]
        self.samples = tuple(samples)
        for value in self.samples:
            if value is None:
                ratios.append((0, 1))
            elif isinstance(value, int):
                ratios.append((value, 1))
            else:
                value = float(value)
                if not math.isfinite(value):
                    raise ValueError("samples must be finite numbers or None for gaps")
                ratios.append(value.as_integer_ratio())
            self.missing.append(self.missing[-1] + (value is None))
        # All binary64 denominators are powers of two. A common scale keeps the
        # prefix sums and even cancelling, extreme-valued differences exact.
        self.scale = max((denominator for _, denominator in ratios), default=1)
        self.prefix = [0]
        for numerator, denominator in ratios:
            scaled = numerator * (self.scale // denominator)
            self.prefix.append(self.prefix[-1] + scaled)

    def starts(self, m, method):
        if type(m) is not int or m <= 0:
            raise ValueError("m must be a positive integer")
        if method not in METHODS:
            raise ValueError(f"method must be one of {METHODS}")
        stride = 1 if method == "overlap" else m
        return range(0, len(self.prefix) - 2*m, stride)

    def valid_starts(self, m, starts):
        return (i for i in starts if self.missing[i+2*m] == self.missing[i])

    def estimate(self, m, method="overlap"):
        starts = self.starts(m, method)
        sum_squares = 0
        count = 0
        for i in self.valid_starts(m, starts):
            contrast = self.prefix[i+2*m] - 2*self.prefix[i+m] + self.prefix[i]
            sum_squares += contrast * contrast
            count += 1
        if count == 0:
            return Estimate(None, 0, len(starts))
        denominator = 2 * count * (m * self.scale)**2
        try:
            value = sum_squares / denominator
        except OverflowError as exc:
            raise ValueError("variance exceeds the numeric range; rescale the trace") from exc
        return Estimate(value, count, len(starts))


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
    theory = sub.add_parser("theory",help="Gaussian model moments for the trace length and observation mask")
    theory.add_argument("--model",choices=("white","walk"),default="white",
                        help="unit Gaussian frequency samples or unit Gaussian frequency increments")
    for command in (analyze, theory):
        command.add_argument("trace",type=Path,help="CSV file with columns index,y")
        command.add_argument("--m",nargs="+",type=int,default=[1,2,4,8],help="samples per block")
        command.add_argument("--period",type=float,default=1,help="seconds between samples")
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
        if args.command == "theory":
            from theory import gaussian_moments
            writer.writerow(("model","method","m","tau_seconds","valid","candidates",
                             "unit_mean_avar","unit_estimator_variance","effective_df"))
            for m in args.m:
                for method in METHODS:
                    moments = gaussian_moments(trace, m, method, args.model)
                    fields = (moments.mean, moments.estimator_variance, moments.effective_df)
                    writer.writerow((args.model, method, m, args.period*m, moments.valid, moments.candidates,
                                     *(float(x) if x is not None else None for x in fields)))
            return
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
