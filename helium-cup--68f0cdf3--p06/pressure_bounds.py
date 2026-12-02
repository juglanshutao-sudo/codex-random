"""Deterministic bounds on an isothermal inversion with bounded pressure readings."""
from fractions import Fraction
from itertools import product
import math


def outward(interval):
    """Serialize exact rational endpoints with enclosing binary64 values."""
    result = []
    for i, rational in enumerate(interval):
        value = float(rational)
        if (i == 0 and value > rational) or (i == 1 and value < rational):
            value = math.nextafter(value, -math.inf if i == 0 else math.inf)
        if not math.isfinite(value):
            raise ValueError("误差范围超出可表示数值")
        result.append(value)
    return result


def mean_interval(intervals):
    return tuple(sum(values) / len(intervals) for values in zip(*intervals))


def pressure_assessment(ledger, direction, standard, mass, check, bound):
    result = {"status": "not_assessed", "reading_error_bound": bound}
    if bound is None:
        result["reason"] = "未声明压力读数误差界。"
        return result
    # Operate exactly on the parsed measurements, including nearly equal pressures.
    error = Fraction(bound)
    standard, mass = Fraction(standard), Fraction(mass)
    intervals = {}
    for row in ledger:
        base, high, eq = (Fraction(row[k]) for k in ("base", "high", "equilibrium"))
        rise, drop = eq - base, high - eq
        swing = 2 * error
        if min(rise, drop) <= swing:
            result.update(status="indeterminate", reason="pressure_order", cycle=row["id"])
            return result
        if direction == "reference":
            rise, drop = drop, rise
        intervals[row["id"]] = ((rise - swing) / (drop + swing),
                                (rise + swing) / (drop - swing))

    def grouped(kind):
        return [intervals[row["id"]] for row in ledger if row["kind"] == kind]

    blank = mean_interval(grouped("blank"))
    calibrated = mean_interval(grouped("standard"))
    gap = (blank[0] - calibrated[1], blank[1] - calibrated[0])
    result["calibration_gap_range"] = outward(gap)
    if gap[0] <= 0:
        result.update(status="indeterminate", reason="calibration_gap_includes_zero")
        return result

    result["reference_cm3_range"] = outward((standard / gap[1], standard / gap[0]))
    cell = [standard * b / (b - s) for b, s in product(blank, calibrated)]
    result["empty_sample_cell_cm3_range"] = outward((min(cell), max(cell)))

    def displaced(ratio):
        # The same b appears in numerator and denominator. The extremum of this
        # linear-fractional function occurs at a vertex of the positive-denominator box.
        volumes = [standard * (b - r) / (b - s)
                   for b, s, r in product(blank, calibrated, ratio)]
        return min(volumes), max(volumes)

    result.update(status="bounded", cycles={})
    for row in ledger:
        if row["kind"] not in ("sample", "check"):
            continue
        volume = displaced(intervals[row["id"]])
        entry = {"displaced_cm3_range": outward(volume)}
        result["cycles"][row["id"]] = entry
        if volume[0] <= 0:
            result.update(status="indeterminate", reason="displacement_includes_zero")
            entry["status"] = "indeterminate"
        elif row["kind"] == "sample":
            entry["density_g_cm3_range"] = outward((mass / volume[1], mass / volume[0]))
        else:
            known = Fraction(check)
            entry["check_error_cm3_range"] = outward((volume[0] - known, volume[1] - known))

    # Averaging the sample ratios first retains the shared calibration.
    volume = displaced(mean_interval(grouped("sample")))
    result["mean_sample_cm3_range"] = outward(volume)
    if volume[0] > 0:
        result["mass_over_mean_volume_g_cm3_range"] = outward((mass / volume[1], mass / volume[0]))
    if check is not None:
        observed = displaced(mean_interval(grouped("check")))
        known = Fraction(check)
        result["check_mean_error_cm3_range"] = outward((observed[0] - known, observed[1] - known))
        result["check_comparison"] = ("within_reading_bound" if observed[0] <= known <= observed[1]
                                      else "outside_reading_bound")
    return result
