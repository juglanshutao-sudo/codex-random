"""Exact counts for square forbidden-position boards. Uses Python integers throughout."""
import argparse
import json
from fractions import Fraction
from math import factorial
from pathlib import Path

LIMIT = 18


def parse_board(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    n = len(lines)
    if not 1 <= n <= LIMIT:
        raise ValueError(f"{path}: expected 1 to {LIMIT} rows, found {n}")
    for i, row in enumerate(lines, 1):
        if len(row) != n or set(row) - {"#", "."}:
            raise ValueError(f"{path}, row {i}: expected {n} cells, each # or .")
    return tuple(sum(1 << c for c, cell in enumerate(row) if cell == "#")
                 for row in lines)


def rook_numbers(rows):
    """After each row, dp[S] counts partial placements using exactly columns S."""
    dp = {0: 1}
    for row in rows:
        updated = dp.copy()  # No rook placed in this row.
        for used, ways in dp.items():
            remaining = row & ~used
            while remaining:
                bit = remaining & -remaining
                mask = used | bit
                updated[mask] = updated.get(mask, 0) + ways
                remaining ^= bit
        dp = updated
    coefficients = [0] * (len(rows) + 1)
    for occupied, ways in dp.items():
        coefficients[occupied.bit_count()] += ways
    return coefficients


def allowed_assignments(rows):
    """Place one rook per row on the complement, with all columns distinct."""
    n = len(rows)
    full = (1 << n) - 1
    counts = [0] * (1 << n)
    counts[0] = 1
    for used in range(full):
        if counts[used]:
            available = full & ~(used | rows[used.bit_count()])
            while available:
                bit = available & -available
                counts[used | bit] += counts[used]
                available ^= bit
    return counts[full]


def margins(rows):
    n = len(rows)
    return (tuple(row.bit_count() for row in rows),
            tuple(sum((row >> j) & 1 for row in rows) for j in range(n)))


def analyze(rows):
    n = len(rows)
    coeff = rook_numbers(rows)
    terms = [(-1) ** k * count * factorial(n-k) for k, count in enumerate(coeff)]
    count = sum(terms)
    direct = allowed_assignments(rows)
    if count != direct:
        raise ArithmeticError(f"inclusion-exclusion {count} disagrees with allowed DP {direct}")
    rd, cd = margins(rows)
    return dict(n=n, forbidden_cells=sum(rd), row_degrees=rd, column_degrees=cd,
                rook_numbers=coeff, signed_terms=terms, legal=count,
                allowed_dp=direct, total=factorial(n),
                legal_share=str(Fraction(count, factorial(n))))


def main():
    parser = argparse.ArgumentParser(description="Compare exact one-to-one schedules on equally sized and equally dense boards.")
    parser.add_argument("board", type=Path, nargs="+", help="square UTF-8 text, # forbidden, . allowed")
    parser.add_argument("--json", action="store_true", help="write machine-readable results")
    args = parser.parse_args()
    try:
        family = []
        signature = None
        for path in args.board:
            rows = parse_board(path)
            key = (len(rows), sum(row.bit_count() for row in rows))
            if signature is not None and key != signature:
                raise ValueError(f"{path}: expected n={signature[0]} and {signature[1]} forbidden cells")
            signature = key
            family.append(dict(board=str(path), **analyze(rows)))
        for report in family:
            report["delta_from_first"] = report["legal"] - family[0]["legal"]
    except (OSError, UnicodeError, ValueError) as err:
        parser.error(str(err))
    if args.json:
        print(json.dumps(family, ensure_ascii=False, indent=2))
    else:
        for r in family:
            print(f"{r['board']}  {r['n']}×{r['n']}  forbidden={r['forbidden_cells']}")
            print("  rook numbers (k = 0…n)", *r["rook_numbers"])
            print("  signed terms", *r["signed_terms"])
            print(f"  legal {r['legal']} / {r['total']} = {r['legal_share']}   change {r['delta_from_first']:+d}")


if __name__ == "__main__":
    main()
