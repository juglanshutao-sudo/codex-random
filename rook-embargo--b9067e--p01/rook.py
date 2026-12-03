"""Exact counts for square forbidden-position boards. Uses Python integers throughout."""
import argparse
import json
from fractions import Fraction
from math import comb, factorial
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


def move_effect(before, after):
    """Resolve a transfer of one ban into its gained and lost schedules."""
    if len(before) != len(after):
        raise ValueError("--move requires two boards of the same size")
    n = len(before)
    released = []
    barred = []
    for row, (old, new) in enumerate(zip(before, after)):
        for col in range(n):
            bit = 1 << col
            if (old & ~new) & bit:
                released.append((row, col))
            if (new & ~old) & bit:
                barred.append((row, col))
    if len(released) != 1 or len(barred) != 1:
        raise ValueError("--move requires removing exactly one ban and adding exactly one ban")
    common = tuple(old & new for old, new in zip(before, after))
    source, target = released[0], barred[0]
    full = (1 << n) - 1

    def usage(cells):
        # Requiring two distinct columns in a single row is impossible.
        if len({r for r, c in cells}) != len(cells):
            return 0
        constrained = list(common)
        for r, c in cells:
            constrained[r] |= full ^ (1 << c)
        return allowed_assignments(constrained)

    used_source = usage([source])
    used_target = usage([target])
    both = usage([source, target])
    return dict(released_cell=[source[0]+1, source[1]+1],
                newly_forbidden_cell=[target[0]+1, target[1]+1],
                background_legal=allowed_assignments(common),
                using_released=used_source, using_newly_forbidden=used_target,
                using_both=both, gained=used_source-both, lost=used_target-both,
                delta=used_source-used_target)


def analyze(rows, *, include_hits=False):
    n = len(rows)
    coeff = rook_numbers(rows)
    terms = [(-1) ** k * count * factorial(n-k) for k, count in enumerate(coeff)]
    count = sum(terms)
    direct = allowed_assignments(rows)
    if count != direct:
        raise ArithmeticError(f"inclusion-exclusion {count} disagrees with allowed DP {direct}")
    rd, cd = margins(rows)
    result = dict(n=n, forbidden_cells=sum(rd), row_degrees=rd, column_degrees=cd,
                  rook_numbers=coeff, signed_terms=terms, legal=count,
                  allowed_dp=direct, total=factorial(n),
                  legal_share=str(Fraction(count, factorial(n))))
    if include_hits:
        # Coefficients of sum_k r_k (n-k)! (x-1)^k, grouped by power of x.
        hits = [(-1)**j * sum(comb(k, j)*terms[k] for k in range(j,n+1))
                for j in range(n+1)]
        result["hit_counts"] = hits
        result["minimum_violations"] = next(j for j, value in enumerate(hits) if value > 0)
    return result


def main():
    parser = argparse.ArgumentParser(description="Compare exact one-to-one schedules on equally sized and equally dense boards.")
    parser.add_argument("board", type=Path, nargs="+", help="square UTF-8 text, # forbidden, . allowed")
    parser.add_argument("--json", action="store_true", help="write machine-readable results")
    parser.add_argument("--move", action="store_true", help="explain one ban moved between two boards")
    parser.add_argument("--hits", action="store_true", help="report assignments with exactly 0, 1, …, n violations")
    args = parser.parse_args()
    if args.move and len(args.board) != 2:
        parser.error("--move needs a before and an after board")
    try:
        family = []
        boards = []
        signature = None
        for path in args.board:
            rows = parse_board(path)
            key = (len(rows), sum(row.bit_count() for row in rows))
            if signature is not None and key != signature:
                raise ValueError(f"{path}: expected n={signature[0]} and {signature[1]} forbidden cells")
            signature = key
            boards.append(rows)
            family.append(dict(board=str(path), **analyze(rows, include_hits=args.hits)))
        for report in family:
            report["delta_from_first"] = report["legal"] - family[0]["legal"]
        if args.move:
            effect = move_effect(*boards)
            if effect["delta"] != family[1]["delta_from_first"]:
                raise ArithmeticError("move usage counts disagree with the board totals")
            family[1]["move_from_first"] = effect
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
            if "hit_counts" in r:
                print("  assignments by exact number of violations (j = 0…n)", *r["hit_counts"])
                print(f"  minimum violations {r['minimum_violations']}")
            if "move_from_first" in r:
                move = r["move_from_first"]
                print(f"  moved ban {move['released_cell']} → {move['newly_forbidden_cell']} (row, column; 1-based)")
                print(f"  common background: {move['background_legal']} schedules; using old cell {move['using_released']}, new cell {move['using_newly_forbidden']}, both {move['using_both']}")
                print(f"  gained {move['gained']} − lost {move['lost']} = {move['delta']:+d}")


if __name__ == "__main__":
    main()
