"""Continuous single-section upper confidence bound, conditional on n."""
import argparse
import csv
from dataclasses import dataclass
import json
import math
from pathlib import Path
import sys


def finite(value, name):
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f"{name} must be finite")
    return value


@dataclass(frozen=True)
class Profile:
    beds: tuple

    def __post_init__(self):
        if not self.beds:
            raise ValueError("profile is empty")
        previous = self.beds[0][0]
        for lo, hi, rate in self.beds:
            if not all(map(math.isfinite, (lo, hi, rate))):
                raise ValueError("nonfinite bed")
            if lo != previous or hi <= lo or rate < 0:
                raise ValueError("beds must be consecutive, increasing, with nonnegative effort")
            previous = hi
        if not math.isfinite(self.mass(previous)) or self.mass(previous) <= 0:
            raise ValueError("profile must have finite positive total effort")

    @property
    def base(self):
        return self.beds[0][0]

    @property
    def top(self):
        return self.beds[-1][1]

    def mass(self, height):
        return sum(rate * max(0, min(hi, height) - lo) for lo, hi, rate in self.beds)

    def inverse(self, target):
        """Return the complete level set between base and top, or open beyond survey."""
        total = self.mass(self.top)
        if target > total and not math.isclose(target, total, rel_tol=1e-14):
            return {"status": "beyond", "from_m": self.top, "to_m": None}
        target = min(target, total)
        spans = []
        before = 0.0
        for lo, hi, rate in self.beds:
            after = before + (hi - lo) * rate
            at_left = math.isclose(target, before, rel_tol=1e-14)
            at_right = math.isclose(target, after, rel_tol=1e-14)
            if rate == 0 and at_left:
                spans.append((lo, hi))
            elif rate and (before <= target <= after or at_left or at_right):
                z = lo if at_left else hi if at_right else lo + (target - before) / rate
                spans.append((z, z))
            before = after
        left, right = spans[0][0], spans[-1][1]
        return {"status": "plateau" if right > left else "finite", "from_m": left, "to_m": right}


def bounds(profile, n, highest, alpha=0.05):
    q = alpha ** (1 / n)
    height = profile.base + (highest - profile.base) / q
    metre = ({"status": "beyond", "from_m": profile.top, "to_m": None} if height > profile.top
             else {"status": "finite", "from_m": height, "to_m": height})
    return {"metres": metre, "effort": profile.inverse(profile.mass(highest) / q)}


def analyze(profile, fossils, alpha=0.05):
    if not math.isfinite(alpha) or not 0 < alpha < 1:
        raise ValueError("alpha must lie strictly between 0 and 1")
    if len(fossils) != len(set(fossils)):
        raise ValueError("repeated horizon: supply distinct independent fossil heights")
    for z in fossils:
        if not math.isfinite(z) or not profile.base <= z <= profile.top:
            raise ValueError("fossil lies outside measured profile or is nonfinite")
        if not any(lo <= z <= hi and rate > 0 for lo, hi, rate in profile.beds):
            raise ValueError("fossil lies inside a zero-effort bed")
    highest = max(fossils, default=None)
    return {"confidence": 1-alpha, "n": len(fossils), "section_m": [profile.base, profile.top],
            "highest_m": highest, "status": "estimated" if fossils else "empty",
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
    p.add_argument("--alpha", type=float, default=.05)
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
