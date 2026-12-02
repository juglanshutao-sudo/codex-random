"""Two sorted interval streams are intersected in exact year-fraction coordinates."""
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction as F

from calendar_axis import first, segments


@dataclass(frozen=True)
class Intersection:
    source_index: int
    year: int
    left_phase: F
    right_phase: F
    target_days: F
    source_cell_fraction: F


def remap(src_cal, src, values, method, dst_cal, dst, *, trace=None):
    target_parts = list(segments(dst_cal, dst))
    coverage = [F(0) for _ in dst]
    integrals = coverage.copy()
    counts = [0] * len(dst)
    last_source = [-1] * len(dst)
    budgets = defaultdict(lambda: dict.fromkeys(("input", "outside", "allocated", "absolute_input"), F(0)))
    j = 0
    for year, left, right, i in segments(src_cal, src):
        budget = budgets[year]
        value = values[i]
        if value is None and not trace:
            continue
        src_days = first(src_cal, year+1) - first(src_cal, year)
        dst_days = first(dst_cal, year+1) - first(dst_cal, year)
        source_width = src[i][1] - src[i][0]
        if value is not None:
            density = F(value) * (F(src_days, source_width) if method == "sum" else dst_days)
            whole = density * (right-left)
            budget["input"] += whole
            budget["absolute_input"] += abs(whole)
        covered = F(0)
        while j < len(target_parts) and (target_parts[j][0], target_parts[j][2]) <= (year, left):
            j += 1
        k = j
        while k < len(target_parts):
            ty, tl, tr, n = target_parts[k]
            if ty != year or tl >= right:
                break
            start, stop = max(left, tl), min(right, tr)
            overlap = stop-start
            if overlap > 0:
                if trace is not None and n in trace:
                    trace[n].append(Intersection(i, year, start, stop, overlap * dst_days,
                                                 overlap * src_days / source_width))
                if value is not None:
                    coverage[n] += overlap * dst_days
                    integrals[n] += density * overlap
                    budget["allocated"] += density * overlap
                    covered += overlap
                    if last_source[n] != i:
                        counts[n] += 1
                        last_source[n] = i
            k += 1
        if value is not None:
            budget["outside"] += density * (right-left-covered)
    for year, *_ in target_parts:
        budgets[year]
    rows = []
    for (left, right), observed, total, count in zip(dst, coverage, integrals, counts):
        value = (total / observed if method == "mean" else total) if observed else None
        fraction = F(observed, right-left)
        rows.append((value if fraction == 1 else None, value, fraction, count))
    return rows, budgets
