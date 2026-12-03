"""Integer-lattice models of precision changes within [1, 2]."""
from bisect import bisect_left
from collections import defaultdict
from fractions import Fraction

from geometry import midpoint_geometry

MODES = ("nearest", "odd")


def round_tick(tick, spacing, mode):
    """All arguments are in source-grid units; 2 is a valid rounded result."""
    index, remainder = divmod(tick, spacing)
    if remainder == 0:
        return tick
    if mode == "odd":
        return (index | 1) * spacing
    if mode != "nearest":
        raise ValueError(f"unknown rounding mode {mode}")
    go_up = 2 * remainder > spacing or (2 * remainder == spacing and index % 2)
    return (index + int(go_up)) * spacing


class NeighborOracle:
    """Independently list the legal outputs, then compare neighboring candidates."""
    def __init__(self, denominator, precision):
        first = 1 << (precision - 1)
        self.points = [(n * denominator) // first for n in range(first, 2 * first + 1)]

    def choose(self, tick, mode):
        right = bisect_left(self.points, tick)
        if self.points[right] == tick:
            return tick
        # Lower endpoint 1 has an even significand for all supported precisions,
        # so list index and significand have identical parity.
        candidates = (right - 1, right)
        if mode == "odd":
            chosen = next(index for index in candidates if index % 2)
        else:
            chosen = min(candidates, key=lambda i: (abs(tick - self.points[i]), i % 2))
        return self.points[chosen]


def validate(grid_bits, q, p, maximum=18):
    if not 1 <= grid_bits <= maximum:
        raise ValueError(f"格点小数位数须为 1…{maximum}")
    if not 2 <= p < q <= grid_bits + 1:
        raise ValueError("精度须满足 2 ≤ p < q ≤ grid_bits + 1")


def read_tick(value, denominator):
    if value.startswith(("0b", "0B")):
        whole, dot, tail = value[2:].partition(".")
        if not whole or not all(c in "01" for c in whole + tail) or (dot and not tail):
            raise ValueError("二进制输入示例为 0b1.001001")
        source = Fraction(int(whole + tail, 2), 1 << len(tail))
    else:
        source = Fraction(value)
    if not 1 <= source < 2:
        raise ValueError("输入须在 1 ≤ x < 2 内")
    ticks = source * denominator
    if ticks.denominator != 1:
        raise ValueError("输入必须恰好落在所选二进格点")
    return ticks.numerator


def spelling(tick, grid_bits, digits):
    denominator = 1 << grid_bits
    integer, remainder = divmod(tick, denominator)
    tail = remainder >> (grid_bits - digits)
    return f"{integer:b}." + format(tail, f"0{digits}b")


def rounding_step(tick, precision, grid_bits, mode):
    denominator = 1 << grid_bits
    spacing = denominator >> (precision - 1)
    lower, remainder = divmod(tick, spacing)
    low = lower * spacing
    high = low + spacing if remainder else low
    chosen = round_tick(tick, spacing, mode)

    def point(index):
        return {"value": str(Fraction(index, denominator)),
                "binary": spelling(index, grid_bits, precision - 1)}

    step = {"input": str(Fraction(tick, denominator)), "precision": precision, "mode": mode,
            "lower": point(low), "upper": point(high),
            "midpoint": str(Fraction(low + high, 2 * denominator)) if remainder else None,
            "exact": not remainder, "result": point(chosen)}
    return chosen, step


def trace(tick, grid_bits, q, p, via_modes, final_mode):
    denominator = 1 << grid_bits
    direct_result, direct = rounding_step(tick, p, grid_bits, final_mode)
    result = {"grid_bits": grid_bits, "q": q, "p": p,
              "x": str(Fraction(tick, denominator)), "tick": tick,
              "binary": spelling(tick, grid_bits, grid_bits), "direct": direct, "chains": {}}
    for mode in via_modes:
        middle, first = rounding_step(tick, q, grid_bits, mode)
        final, second = rounding_step(middle, p, grid_bits, final_mode)
        result["chains"][mode] = {"first": first, "second": second,
                                  "signed_ulp": (final - direct_result) // (denominator >> (p - 1))}
    return result


def scan(grid_bits, q, p, check=False, with_strata=False, with_runs=False):
    """Enumerate all source ticks. Runs use inclusive endpoints and one mode each."""
    denominator = 1 << grid_bits
    q_spacing = denominator >> (q - 1)
    p_spacing = denominator >> (p - 1)
    if check:
        ref_q = NeighborOracle(denominator, q)
        ref_p = NeighborOracle(denominator, p)
    totals = {mode: {"count": 0, "least_tick": None, "shortest_tick": None,
                     "max_abs_ulp": 0} for mode in MODES}
    # Each stratum counts eligible ticks as well as hits, permitting conditional rates.
    strata = defaultdict(lambda: [0, 0, 0])
    runs = []
    active = {}
    for tick in range(denominator, 2 * denominator):
        direct = round_tick(tick, p_spacing, "nearest")
        if check and direct != ref_p.choose(tick, "nearest"):
            raise ArithmeticError(f"direct oracle disagreement at {tick}")
        if with_strata:
            low, offset = divmod(tick, p_spacing)
            bucket = strata[(low % 2, offset - p_spacing // 2)]
            bucket[0] += 1
        for k, mode in enumerate(MODES, 1):
            middle = round_tick(tick, q_spacing, mode)
            final = round_tick(middle, p_spacing, "nearest")
            if check and (middle != ref_q.choose(tick, mode) or final != ref_p.choose(middle, "nearest")):
                raise ArithmeticError(f"{mode} oracle disagreement at {tick}")
            delta = (final - direct) // p_spacing
            if with_runs:
                previous = active.get(mode)
                if previous and previous[2] != delta:
                    runs.append((mode, previous[0], tick - 1, previous[2]))
                    del active[mode]
                if delta and mode not in active:
                    active[mode] = (tick, mode, delta)
            if not delta:
                continue
            stats = totals[mode]
            stats["count"] += 1
            stats["max_abs_ulp"] = max(stats["max_abs_ulp"], abs(delta))
            if stats["least_tick"] is None:
                stats["least_tick"] = tick
            # Increasing ticks break length ties. More trailing zero bits produce
            # a smaller denominator after reducing the binary rational.
            old = stats["shortest_tick"]
            if old is None or (tick & -tick) > (old & -old):
                stats["shortest_tick"] = tick
            if with_strata:
                bucket[k] += 1
    for mode, (start, _, delta) in active.items():
        runs.append((mode, start, 2 * denominator - 1, delta))
    geometry = midpoint_geometry(grid_bits, q, p)
    for mode, stats in totals.items():
        predicted = geometry["midpoints"] * geometry["width_per_midpoint"][mode]
        stats["predicted_count"] = predicted
        stats["count_minus_predicted"] = stats["count"] - predicted
        if check and stats["count_minus_predicted"]:
            raise ArithmeticError(f"{mode} analytic count disagreement")
        stats["rate"] = str(Fraction(stats["count"], denominator))
        for key in ("least", "shortest"):
            tick = stats[f"{key}_tick"]
            stats[key] = str(Fraction(tick, denominator)) if tick is not None else None
    return totals, strata, runs
