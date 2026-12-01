"""V0: closed two-by-two fixed-voltage calibration, independent of the graph solver."""
from fractions import Fraction as F


def fixed_voltage_bridge():
    # With Vs=1 V, Vt=0, conservation gives 3a-b=1 and -a+5b/2=1.
    determinant = 3 * F(5, 2) - 1
    a, b = (F(5, 2) + 1) / determinant, F(4) / determinant
    supply = 2 - a - b
    reff = 1 / supply
    cross = (a - b) / supply
    unit_currents = [(1-a)/supply, a/supply, (1-b)/supply, b/(2*supply), cross]
    watts = sum(r*i*i for r, i in zip((1, 1, 1, 2, 1), unit_currents))
    assert (reff, cross, watts) == (F(13, 11), -F(1, 11), F(13, 11))
    return a, b, supply, reff, cross, watts


if __name__ == "__main__":
    for label, value in zip(("top_V_at_1V", "bottom_V_at_1V", "supply_A_at_1V",
                             "equivalent_ohm", "cross_A_at_1A", "total_W_at_1A"),
                            fixed_voltage_bridge()):
        print(label, value)
