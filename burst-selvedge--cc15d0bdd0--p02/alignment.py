"""Condition paired burst outcomes on the start's position modulo a period."""
import argparse
import csv
from fractions import Fraction
from pathlib import Path

from report import BAD, read_run


def phase_study(before, after, period, masses=None):
    """Assume uniform starts within each phase, then mix phases by their mass."""
    if len(before) != len(after) or not 1 <= period <= len(before):
        raise ValueError("period must be between 1 and the paired number of valid starts")
    rows = []
    for phase in range(period):
        a, b = before[phase::period], after[phase::period]
        rows.append((len(a), sum(x in BAD for x in a), sum(x in BAD for x in b)))
    if masses is None:
        masses = [n for n, _, _ in rows]
    if len(masses) != period or min(masses) < 0 or not sum(masses):
        raise ValueError("supply one nonnegative mass per phase and a positive total")
    total = sum(masses)
    shallow = sum(Fraction(m*a, total*n) for m, (n, a, _) in zip(masses, rows))
    deep = sum(Fraction(m*b, total*n) for m, (n, _, b) in zip(masses, rows))
    return rows, masses, shallow, deep


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--depths", type=int, nargs=2, required=True, metavar=("FROM", "TO"))
    parser.add_argument("--width", type=int, required=True)
    parser.add_argument("--period", type=int, required=True, help="alignment period in wire bits")
    parser.add_argument("--mass", type=int, nargs="+",
                        help="integer phase weights; default weights all valid starts equally")
    args = parser.parse_args()
    try:
        manifest, _, maps = read_run(args.directory)
        small, large = args.depths
        if small == large or not {small, large}.issubset(manifest["depths"]):
            raise ValueError("choose two different depths present in the archive")
        if not 1 <= args.width <= 8*len(manifest["payload"]):
            raise ValueError("width outside archive range")
        rows, masses, shallow, deep = phase_study(
            maps[small, args.width], maps[large, args.width], args.period, args.mass)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    print(f"width={args.width} depth={small}->{large} period={args.period}")
    print("phase  starts  mass  bad_before  bad_after  change_in_fraction")
    for phase, ((n, a, b), m) in enumerate(zip(rows, masses)):
        print(f"{phase:5} {n:7} {m:5}  {a}/{n:<5}      {b}/{n:<5}    {Fraction(b-a, n)}")
    print(f"Weighted bad delivery: {shallow} -> {deep}; change={deep-shallow}")


if __name__ == "__main__":
    main()
