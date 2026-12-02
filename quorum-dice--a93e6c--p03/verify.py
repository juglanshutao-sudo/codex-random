"""Independent complete-order oracle. Uses frequencies, not hypergeometric formulas."""
from collections import Counter
from fractions import Fraction
from itertools import combinations
from pathlib import Path
import csv
import io
import sys
from tempfile import TemporaryDirectory

from quorum import Design, METHODS, distributions


def paths(n, k):
    for blues in combinations(range(n), k):
        members = set(blues)
        s = 0
        trace = []
        for i in range(n):
            s += i in members
            trace.append(s)
        yield trace


def marginal(n, k):
    count = [Counter() for _ in range(n)]
    total = 0
    for trace in paths(n, k):
        total += 1
        for t, s in enumerate(trace):
            count[t][s] += 1
    return [{s: Fraction(v, total) for s, v in row.items()} for row in count]


def verify_small(d):
    null = marginal(d.n, d.n // 2)
    alt = marginal(d.n, d.alt)
    states = 0
    for method in METHODS:
        dp = distributions(d, method)
        for k, expected in enumerate(dp):
            hist = [0] * (d.n + 1)
            for trace in paths(d.n, k):
                stop = d.n
                for t, s in enumerate(trace[:-1], start=1):
                    if (method == "fixed" and t != d.look) or (method != "fixed" and t % d.step):
                        continue
                    row = null[t - 1]
                    if method == "lr":
                        prob0 = row.get(s, 0)
                        hit = (s > max(row) or
                               (prob0 > 0 and alt[t - 1].get(s, 0) / prob0 >= 1 / d.alpha))
                    else:
                        hit = sum(value for j, value in row.items() if j >= s) <= d.alpha
                    if hit:
                        stop = t
                        break
                hist[stop] += 1
            assert tuple(hist) == expected, (d, k, method, hist, expected)
            states += sum(hist)
    return states


def verify_exports():
    import study

    with TemporaryDirectory() as folder:
        folder = Path(folder)
        study.write_tables(folder)
        for file in sorted(folder.glob("*.csv")):
            snapshot = Path(__file__).parent / "evidence" / file.name
            assert file.read_bytes() == snapshot.read_bytes(), file.name
            rows = list(csv.DictReader(io.StringIO(file.read_text())))
            print(f"{file.name}: {len(rows)} records reproduced byte for byte")


def run():
    checks = [
        Design(2, 2, Fraction(1, 2), 1, 1),
        Design(9, 5, Fraction(1, 5), 1, 4),
        Design(10, 10, Fraction(1, 3), 3, 7),
        Design(12, 8, Fraction(1, 20), 1, 6),
        Design(13, 9, Fraction(1, 10), 4, 5),
    ]
    for d in checks:
        print(f"N={d.n}, K1={d.alt}, alpha={d.alpha}, step={d.step}, "
              f"look={d.look}: {verify_small(d)} path/method checks")
    d = Design(24, 16, Fraction(1, 20), 1, 12)
    for method, want in zip(METHODS, ["52901/2704156", "31541/193154", "1783/79534"]):
        hist = distributions(d, method)[12]
        assert Fraction(sum(hist[:-1]), sum(hist)) == Fraction(want)
    print("Three V0 tie risks matched exactly.")
    verify_exports()
    from verify_paired import check_v3
    check_v3()


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run with Python assertions enabled.")
    run()
