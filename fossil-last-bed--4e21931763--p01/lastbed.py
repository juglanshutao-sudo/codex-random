"""Continuous single-section upper confidence bound, conditional on n."""
import argparse
import csv
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, localcontext
from functools import lru_cache
import json
from pathlib import Path
import sys


def finite(value, name):
    try:
        x = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError(f"{name} must be a number") from exc
    if not x.is_finite():
        raise ValueError(f"{name} must be finite")
    return x


def precision_span(values):
    nonzero = [v for v in values if v]
    if not nonzero:
        return 0
    return max(v.adjusted() for v in nonzero) - min(v.as_tuple().exponent for v in nonzero)


def interval(status, left, right):
    return {"status": status, "from_m": float(left), "to_m": float(right) if right is not None else None}


@dataclass(frozen=True)
class Profile:
    beds: tuple

    def __post_init__(self):
        if not self.beds:
            raise ValueError("profile is empty")
        beds = tuple(tuple(finite(v, "bed") for v in row) for row in self.beds)
        object.__setattr__(self, "beds", beds)
        previous = self.base
        for lo, hi, rate in beds:
            if lo != previous or hi <= lo or rate < 0:
                raise ValueError("beds must be consecutive, increasing, with nonnegative effort")
            previous = hi
        if not any(rate for _, _, rate in beds):
            raise ValueError("profile must have positive total effort")
        geometry = precision_span([z for lo, hi, _ in beds for z in (lo, hi)])
        density = precision_span([rate for _, _, rate in beds])
        # Keep low-density contributions when added to earlier, much larger beds.
        object.__setattr__(self, "precision", 48 + geometry + density + len(str(len(beds))))

    @property
    def base(self):
        return self.beds[0][0]

    @property
    def top(self):
        return self.beds[-1][1]

    def mass(self, height):
        return sum(rate * max(0, min(hi, height) - lo) for lo, hi, rate in self.beds)

    def inverse(self, target):
        """Invert an effort level, including an entire genuinely flat segment."""
        with localcontext() as ctx:
            ctx.prec = max(ctx.prec, self.precision)
            before = Decimal(0)
            target = finite(target, "target")
            spans = []
            for lo, hi, rate in self.beds:
                after = before + (hi - lo) * rate
                if before <= target <= after:
                    if rate:
                        z = lo + (target - before) / rate
                        spans.append((z, z))
                    else:
                        spans.append((lo, hi))
                before = after
            if target > before:
                return interval("beyond", self.top, None)
            if not spans:
                raise ValueError("target effort must be nonnegative")
            left, right = spans[0][0], spans[-1][1]
            return interval("plateau" if right > left else "finite", left, right)


@lru_cache(maxsize=128)
def quantile(alpha, n, precision):
    with localcontext() as ctx:
        if n == 1:
            return alpha
        # Round only after computing the reciprocal exponent with guard digits.
        ctx.prec = precision + 24
        root = alpha ** (Decimal(1) / n)
        ctx.prec = precision
        return +root


def bounds(profile, n, highest, alpha=0.05):
    highest = finite(highest, "highest")
    alpha = finite(alpha, "alpha")
    with localcontext() as ctx:
        ctx.prec = max(len(highest.as_tuple().digits) + profile.precision,
                       len(alpha.as_tuple().digits) + 48)
        q = quantile(alpha, n, ctx.prec)
        height = profile.base + (highest - profile.base) / q
        metre = (interval("beyond", profile.top, None) if height > profile.top
                 else interval("finite", height, height))
        return {"metres": metre, "effort": profile.inverse(profile.mass(highest) / q)}


def analyze(profile, fossils, alpha=0.05):
    alpha = finite(alpha, "alpha")
    if not 0 < alpha < 1:
        raise ValueError("alpha must lie strictly between 0 and 1")
    fossils = [finite(z, "fossil") for z in fossils]
    if len(fossils) != len(set(fossils)):
        raise ValueError("repeated horizon: supply distinct independent fossil heights")
    for z in fossils:
        if not profile.base <= z <= profile.top:
            raise ValueError("fossil lies outside measured profile or is nonfinite")
        if not any(lo <= z <= hi and rate > 0 for lo, hi, rate in profile.beds):
            raise ValueError("fossil lies inside a zero-effort bed")
    highest = max(fossils, default=None)
    return {"confidence": float(1-alpha), "n": len(fossils), "section_m": [float(profile.base), float(profile.top)],
            "highest_m": float(highest) if highest is not None else None, "status": "estimated" if fossils else "empty",
            "upper": bounds(profile, len(fossils), highest, alpha) if fossils else None}


def read_rows(path, columns):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        if tuple(next(reader, [])) != columns:
            raise ValueError(f"{path}: expected header {','.join(columns)}")
        rows = []
        for line, row in enumerate(reader, 2):
            if len(row) != len(columns):
                raise ValueError(f"{path}:{line}: invalid column count")
            rows.append(tuple(finite(v, f"{path}:{line}") for v in row))
        return rows


def read_inputs(beds, fossils):
    profile = Profile(tuple(read_rows(beds, ("lower_m", "upper_m", "effort_per_m"))))
    findings = [z for (z,) in read_rows(fossils, ("height_m",))]
    return profile, findings


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("effort")
    p.add_argument("fossils")
    p.add_argument("--alpha", default=".05")
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    try:
        result = analyze(*read_inputs(args.effort, args.fossils), args.alpha)
        output = json.dumps(result, indent=2, allow_nan=False) + "\n"
        if args.out:
            args.out.write_text(output, encoding="utf-8")
        else:
            sys.stdout.write(output)
    except (ValueError, OSError, csv.Error) as error:
        p.exit(2, f"lastbed: {error}\n")


if __name__ == "__main__":
    main()
