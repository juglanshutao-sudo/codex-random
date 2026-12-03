"""Substitute the storage law into a single mass balance, using exact fractions."""
import csv
import sys
from fractions import Fraction


def solve(previous_in, current_in, previous_out, dt, k, x):
    previous_store = k * (x * previous_in + (1 - x) * previous_out)
    # S_new + dt * O_new / 2 is already known from the trapezoid.
    known = previous_store + dt * (previous_in + current_in - previous_out) / 2
    return (known - k * x * current_in) / (k * (1 - x) + dt / 2)


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["dt_h", "step", "in_m3_s", "out_m3_s", "balance_m3"])
    k, x = Fraction(4), Fraction(1, 4)
    for interval in [1, 2, 4, 6, 8]:
        dt = Fraction(interval)
        inlet = previous_out = Fraction(0)
        for step, current in enumerate([1, 0, 0, 0], 1):
            out = solve(inlet, current, previous_out, dt, k, x)
            change = k * (x * (current - inlet) + (1 - x) * (out - previous_out))
            net = dt * (inlet + current - previous_out - out) / 2
            writer.writerow([dt, step, current, out, (change - net) * 3600])
            inlet, previous_out = current, out
