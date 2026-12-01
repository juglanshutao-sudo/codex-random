"""Exhaustively validate matched schedules and their finite-grid calibrations."""
from collections import Counter
import csv
from fractions import Fraction
from io import StringIO
from itertools import accumulate, product
from pathlib import Path

from paired import COLUMNS, compare, dates, scores, sweep, boundary_risk
from quorum import Design


def check_oracle(d, looks):
    # Build empirical masses from actual complete strings, with no binomial coefficient.
    paths = list(product((0, 1), repeat=d.n))
    traces = [(sum(path), tuple(accumulate(path))) for path in paths]
    size = Counter(k for k, _ in traces)
    frequency = Counter((k, t, trace[t-1]) for k, trace in traces for t in looks)
    b = d.n // 2
    expected = {}
    for stat in ("tail", "inverse_lr"):
        by_state = {}
        for t in looks:
            for s in range(t + 1):
                num = frequency[b, t, s]
                denom = frequency[d.alt, t, s]
                if stat == "tail":
                    score = Fraction(sum(frequency[b, t, j] for j in range(s, t + 1)), size[b])
                elif s > b:
                    score = 0
                elif num > 0 and denom > 0:
                    score = Fraction(num * size[d.alt], denom * size[b])
                else:
                    score = 2  # above every candidate cutoff
                by_state[t, s] = score
        candidates = sorted({0, 1, *(v for v in by_state.values() if v <= 1)})
        minima = [min(by_state[t, trace[t-1]] for t in looks) for k, trace in traces if k == b]
        risks = {v: Fraction(sum(m <= v for m in minima), size[b]) for v in candidates}
        calibrated = max(v for v in candidates if risks[v] <= d.alpha)
        next_cut = next((v for v in candidates if v > calibrated), None)
        for mode, cutoff in (("nominal", d.alpha), ("calibrated", calibrated)):
            early = Counter()
            work = Counter()
            for k, trace in traces:
                first = next((t for t in looks if by_state[t, trace[t-1]] <= cutoff), d.n)
                work[k] += first
                early[k] += first < d.n
            bound = max(Fraction(early[k], size[k]) for k in range(b + 1))
            for k in range(d.n + 1):
                expected[k, stat, mode] = (cutoff, bound, Fraction(early[k], size[k]),
                    Fraction(work[k], size[k]), next_cut if mode == "calibrated" else None,
                    risks[next_cut] if mode == "calibrated" and next_cut is not None else None)
    for k in range(d.n + 1):
        for row in compare(d, k, looks, "oracle"):
            fields = ("score_cutoff", "max_null_risk", "early_confirm", "mean_draws",
                      "next_cutoff", "next_boundary_risk")
            actual = tuple(row[v] for v in fields)
            assert actual == expected[k, row["statistic"], row["cutoff_mode"]], (d, k, row)
    print(f"Matched schedule N={d.n}, K1={d.alt}, looks={looks}: "
          f"{len(paths)} complete paths; all four policies and every K agreed")


def check_v3():
    for d, spec in [(Design(6, 6, Fraction(1, 1000), 1, 3), "1,4,5"),
                    (Design(8, 6, Fraction(1, 10), 1, 4), "4"),
                    (Design(9, 5, Fraction(2, 7), 1, 4), "2,5,8"),
                    (Design(10, 7, Fraction(1, 5), 1, 5), "every")]:
        check_oracle(d, dates(spec, d.n))
    for bad in ["", "0", "24", "3,3", "12,8", "2.5"]:
        try:
            dates(bad, 24)
        except ValueError:
            continue
        raise AssertionError(bad)

    rows = list(sweep())
    stream = StringIO(newline="")
    writer = csv.DictWriter(stream, COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    assert stream.getvalue().encode() == (Path(__file__).parent / "evidence/matched-v3.csv").read_bytes()
    assert len(rows) == 108
    d = Design(24, 16, Fraction(1, 20), 1, 12)
    cutoff = next(row["score_cutoff"] for row in rows if row["schedule"] == "12"
                  and row["statistic"] == "tail" and row["cutoff_mode"] == "calibrated")
    every = scores(d, dates("every", d.n), "tail")
    invalid_risk = boundary_risk(d.n, {state for state, score in every.items() if score <= cutoff})
    assert invalid_risk == Fraction(180679, 2704156) > d.alpha
    print(f"Transferring the one-look tail cutoff to every draw yields {invalid_risk} "
          f"({float(invalid_risk):.4%}).")
    print("matched-v3.csv: 108 records reproduced byte for byte.")
