"""Potential follow-up on an integer clock; Python 3.10+, standard library."""
import argparse
import csv
import json
import sys
from collections import Counter
from dataclasses import asdict, dataclass
from fractions import Fraction as F
from pathlib import Path


@dataclass(frozen=True)
class Step:
    time: int
    risk: int
    events: int
    censored: int
    censor_risk: int
    event_survival: F
    corrected: F
    flipped: F
    observed_tail: F


def steps(counts):
    """The keys are (integer time, E/C) with positive subject counts."""
    n = sum(counts.values())
    if not n:
        raise ValueError("the observation table is empty")
    risk = n
    event_survival = corrected = flipped = F(1)
    rows = []
    for t in sorted({time for time, _ in counts}):
        events, censored = counts[t, "E"], counts[t, "C"]
        censor_risk = risk - events
        remaining = censor_risk - censored
        event_survival *= F(censor_risk, risk)
        if censored:
            corrected *= F(remaining, censor_risk)
            flipped *= F(risk - censored, risk)
        rows.append(Step(t, risk, events, censored, censor_risk, event_survival,
                         corrected, flipped, F(remaining, n)))
        risk = remaining
    return rows


def crossing(rows, field):
    return next((row.time for row in rows if getattr(row, field) <= F(1, 2)), None)


def lower_median(values):
    ordered = sorted(values)
    return ordered[(len(ordered)-1)//2]


def midpoint(values):
    ordered = sorted(values)
    n = len(ordered)
    total = ordered[(n-1)//2] + ordered[n//2]
    return total//2 if total % 2 == 0 else F(total, 2)


def midpoint_token(value):
    """Exact JSON number token for a nonnegative integer or half integer."""
    if isinstance(value, F):
        return f"{value.numerator//2}.5"
    return str(value)


def analysis_json(result):
    # The standard JSON encoder supports integer tokens but routes decimals
    # through binary floats. Emit the exact midpoint as a numeric token too.
    fields = []
    for key, value in result.items():
        token = (midpoint_token(value) if key == "observed_median_midpoint"
                 else json.dumps(value, default=str, indent=2))
        fields.append(f"  {json.dumps(key)}: {token}")
    return "{\n" + ",\n".join(fields) + "\n}"


def read_observations(path):
    observations = []
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.reader(source, strict=True)
        if next(reader, None) != ["time", "status"]:
            raise ValueError("expected exactly the header time,status")
        for line, fields in enumerate(reader, 2):
            if len(fields) != 2:
                raise ValueError(f"line {line}: expected two columns")
            value, status = (s.strip() for s in fields)
            if not value.isascii() or not value.isdecimal() or status not in {"E", "C"}:
                raise ValueError(f"line {line}: expected a nonnegative integer time and E or C")
            observations.append((int(value), status))
    if not observations:
        raise ValueError("the observation table is empty")
    return observations


def summarize(observations):
    rows = steps(Counter(observations))
    return {
        "n": len(observations),
        "observed_median_midpoint": midpoint(t for t, _ in observations),
        "observed_lower": lower_median(t for t, _ in observations),
        "corrected_median": crossing(rows, "corrected"),
        "flipped_median": crossing(rows, "flipped"),
        "rows": [asdict(row) for row in rows],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    examine = subs.add_parser("analyze", help="inspect a time,status CSV with original E/C labels")
    examine.add_argument("csv", type=Path)
    examine.add_argument("--json", action="store_true", help="exact fractions as strings; null = not reached")
    from study import add_study, run_study
    add_study(subs)
    from bounds import add_bounds, run_bounds
    add_bounds(subs)
    args = parser.parse_args()
    try:
        if args.command == "study":
            run_study(args)
            return
        if args.command == "bounds":
            run_bounds(args)
            return
        result = summarize(read_observations(args.csv))
        if args.json:
            print(analysis_json(result))
            return
        print("Original E before C at each tick. NR = median not reached.")
        for key, value in result.items():
            if key != "rows":
                if key == "observed_median_midpoint":
                    value = midpoint_token(value)
                print(f"{key}: {value if value is not None else 'NR'}")
        writer = csv.DictWriter(sys.stdout, fieldnames=Step.__annotations__, lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["rows"])
    except (ValueError, OSError, csv.Error) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
