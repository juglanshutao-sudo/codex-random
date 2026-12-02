"""Exhaustive, discrete V0 oracle. No analytic shortcut for enumerated bounds."""
from itertools import product


def oracle():
    cases = 0
    mismatches = 0
    early = 0
    for steps in range(2, 6):
        for cap in range(1, 4):
            histories = list(product(range(cap + 1), repeat=steps))
            for q in range(1, steps * cap + 1):
                feasible = [x for x in histories if sum(x) == q]
                for left in range(steps):
                    for right in range(left + 1, steps + 1):
                        u = right - left
                        values = [sum(x[left:right]) for x in feasible]
                        strict = [sum(x[left:right]) for x in feasible if x[-1] > 0]
                        pair = min(values), max(values)
                        formula = max(0, q-cap*(steps-u)), min(q, cap*u)
                        cases += 1
                        mismatches += pair != formula
                        early += pair != (min(strict), max(strict))
    print(f"closure cases = {cases}; analytic mismatches = {mismatches}")
    print(f"integer-grid cases changed by positive terminal cell = {early}")
    assert not mismatches and early > 0
    # Between 0 and 120 s a single 0.2 mm bucket tips. With cap 12 mm/h,
    # putting all 0.2 in the first minute would trigger a tip at 60 s.
    from fractions import Fraction as F
    for k in [2, 10, 100, 1000]:
        e = F(1,k)
        first = (1-e)*F(1,5) + e*F(1,10)
        second = F(1,5) - first
        assert 0 < first < F(1,5) and second > 0
        print(f"uniform mix = {e}; first minute = {first}; final minute = {second}; tip = 120 s")


if __name__ == "__main__":
    oracle()
