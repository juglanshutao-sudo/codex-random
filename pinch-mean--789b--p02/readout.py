"""Infer an interval for UA*LMTD from four quantized terminal temperature readings."""
import argparse
import math

from lmtd import logmean


def bounds(hot_left, cold_left, hot_right, cold_right, step, ua):
    readings = (hot_left, cold_left, hot_right, cold_right, step, ua)
    if not all(map(math.isfinite, readings)) or step <= 0 or ua < 0:
        raise ValueError("finite readings, positive resolution and nonnegative UA required")
    gaps = (hot_left - cold_left, hot_right - cold_right)
    lower = [max(0., x-step) for x in gaps]
    upper = [x+step for x in gaps]
    if min(upper) < 0:
        raise ValueError("readings exclude nonnegative terminal gaps")
    # Given nonnegative gaps, the logarithmic mean is monotone in both;
    # its one-sided limit is zero when either gap tends to zero.
    def power(pair):
        return 0. if min(pair) == 0. else ua*logmean(*pair)
    return power(lower), power(upper), min(lower) == 0.


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("temperatures", nargs=4, type=float, metavar="T",
                     help="hot-left cold-left hot-right cold-right in Celsius")
    cli.add_argument("--step", type=float, required=True, help="readout increment in K")
    cli.add_argument("--ua", type=float, required=True, help="conductance in W/K")
    a = cli.parse_args()
    try:
        lo, hi, unresolved = bounds(*a.temperatures, a.step, a.ua)
    except ValueError as exc:
        cli.error(str(exc))
    print(f"Duty conditional on nonnegative gaps: [{lo:.9g}, {hi:.9g}] W")
    print("Pinch unresolved:", unresolved)
