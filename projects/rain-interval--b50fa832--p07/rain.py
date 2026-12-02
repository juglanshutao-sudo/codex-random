"""Exact, retrospective single-bin tipping-bucket audit. Rates in mm/s internally."""
import argparse
from bisect import bisect_right
import csv
from dataclasses import dataclass
from fractions import Fraction as F
import sys


@dataclass(frozen=True)
class Gauge:
    tips: tuple
    bucket: F
    cap: F

    def __post_init__(self):
        if len(self.tips) < 2:
            raise ValueError("at least two tips required (the first establishes a reset)")
        if self.bucket <= 0 or self.cap <= 0:
            raise ValueError("bucket depth and rate cap must be positive")
        for i, (a, b) in enumerate(zip(self.tips, self.tips[1:])):
            if b <= a:
                raise ValueError(f"tip {i+2} must be later than tip {i+1}")
            if self.cap * (b-a) < self.bucket:
                required = self.bucket * 3600 / (b-a)
                raise ValueError(f"interval ({a}, {b}] requires at least {required} mm/h")

    def contributions(self, a, b):
        """(tip interval index, duration, overlap), for positive overlaps."""
        i = bisect_right(self.tips, a) - 1
        while i < len(self.tips)-1 and self.tips[i] < b:
            s, t = self.tips[i:i+2]
            yield i, t-s, min(b,t)-max(a,s)
            i += 1

    def bounds(self, a, b):
        self.check_target(a, b)
        lo = hi = uniform = terminal = F(0)
        for i, d, u in self.contributions(a, b):
            lo += max(0, self.bucket-self.cap*(d-u))
            hi += min(self.bucket, self.cap*u)
            uniform += self.bucket*u/d
            if self.tips[i+1] <= b:
                terminal += self.bucket
        return lo, hi, (lo+hi)/2, uniform, terminal

    def check_target(self, a, b):
        if not self.tips[0] <= a < b <= self.tips[-1]:
            raise ValueError("target must have positive duration within first-to-last tip support")

    def grid(self, width, origin):
        if width <= 0:
            raise ValueError("bin width must be positive")
        edge = origin + ((self.tips[0]-origin)//width)*width
        while edge < self.tips[-1]:
            a, b = max(edge, self.tips[0]), min(edge+width, self.tips[-1])
            yield (edge, edge+width, a, b, *self.bounds(a,b))
            edge += width

    def attainability(self, a, b):
        """Whether each marginal endpoint is realized with no earlier tip."""
        self.check_target(a,b)
        low_ok = high_ok = True
        for i, duration, overlap in self.contributions(a,b):
            low = max(0, self.bucket - self.cap * (duration-overlap))
            high = min(self.bucket, self.cap * overlap)
            # The final positive-length piece ends inside the target exactly
            # when the interval's right endpoint lies in (a,b].
            if self.tips[i+1] <= b:
                low_ok &= low > 0
                high_ok &= high > 0
            else:
                low_ok &= self.bucket-low > 0
                high_ok &= self.bucket-high > 0
        return bool(low_ok), bool(high_ok)

    def witness(self, a, b, mix, exact_if_attainable=False):
        """Emit complete traces for each marginal limit, using a positive mixture."""
        self.check_target(a,b)
        if not 0 < mix <= 1:
            raise ValueError("mix must be in (0, 1]")
        attainable = self.attainability(a,b) if exact_if_attainable else (False,False)
        for name, exact in zip(("low", "high"), attainable):
            weight = F(0) if exact else mix
            for s, t in zip(self.tips, self.tips[1:]):
                d = t-s
                cuts = sorted({s, t, max(s,min(t,a)), max(s,min(t,b))})
                u = max(0,min(t,b)-max(s,a))
                inside = (max(0,self.bucket-self.cap*(d-u)) if name == "low"
                          else min(self.bucket,self.cap*u))
                for x, y in zip(cuts,cuts[1:]):
                    in_bin = a <= x and y <= b
                    mass, span = (inside,u) if in_bin else (self.bucket-inside,d-u)
                    rate = (1-weight)*mass/span + weight*self.bucket/d
                    yield name,x,y,rate*3600,rate*(y-x)


GRID_HEADER = ("bin_start_s","bin_end_s","observed_start_s","observed_end_s",
               "inf_mm","sup_mm","mid_mm","uniform_mm","terminal_mm")
TRACE_HEADER = ("trace","start_s","end_s","rate_mm_h","segment_mm")


def reported_bounds(gauge, bin_s, origin_s):
    """Keep the numerical grid API stable while flagging infeasible tip counts."""
    for row in gauge.grid(bin_s, origin_s):
        low, high, _, _, terminal = row[4:]
        attainable = gauge.attainability(row[2], row[3])
        yield (*row, *("yes" if ok else "no" for ok in attainable),
               "yes" if low <= terminal <= high else "no")


def read_tips(path):
    with open(path, newline="", encoding="utf-8-sig") as handle:
        rows = csv.reader(handle)
        if next(rows,None) != ["tip_s"]:
            raise ValueError("CSV requires one column headed tip_s")
        tips = []
        for i,row in enumerate(rows,2):
            if len(row) != 1:
                raise ValueError(f"expected one timestamp at CSV line {i}")
            tips.append(F(row[0]))
        return tuple(tips)


def numeric(s):
    try:
        return F(s)
    except (ValueError, ZeroDivisionError) as err:
        raise argparse.ArgumentTypeError("expected a finite decimal or fraction") from err


def main():
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="action", required=True)
    for command in ("bounds","witness"):
        sub = subs.add_parser(command)
        sub.add_argument("tips", help="CSV with tip_s column, strictly increasing elapsed seconds")
        sub.add_argument("--bucket-mm", type=numeric, required=True)
        sub.add_argument("--cap-mm-h", type=numeric, required=True)
        if command == "bounds":
            sub.add_argument("--bin-s", type=numeric, required=True)
            sub.add_argument("--origin-s", type=numeric, default=F(0))
        else:
            sub.add_argument("--start-s",type=numeric,required=True)
            sub.add_argument("--end-s",type=numeric,required=True)
            sub.add_argument("--exact-if-attainable", action="store_true",
                             help="return exact extremal histories wherever the limit can be attained")
            sub.add_argument("--mix",type=numeric,default=F(1,100))
    args = p.parse_args()
    try:
        gauge=Gauge(read_tips(args.tips), args.bucket_mm, args.cap_mm_h/3600)
        if args.action == "bounds":
            rows=reported_bounds(gauge,args.bin_s,args.origin_s)
            header=(*GRID_HEADER, "inf_attained", "sup_attained", "terminal_within_bounds")
        else:
            rows=gauge.witness(args.start_s,args.end_s,args.mix,args.exact_if_attainable)
            header=TRACE_HEADER
        # Validate before writing the CSV header, preserving a clean failure path.
        first=next(rows)
        writer=csv.writer(sys.stdout,lineterminator="\n")
        writer.writerow(header)
        writer.writerow(first)
        writer.writerows(rows)
    except (ValueError, ZeroDivisionError, OSError, csv.Error) as err:
        p.exit(2,f"rain: {err}\n")


if __name__ == "__main__":
    main()
