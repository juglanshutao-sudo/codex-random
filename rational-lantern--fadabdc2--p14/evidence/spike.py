"""V0: challenge the excluded-endpoint jump and the Farey denominator bound."""
from fractions import Fraction as F


def run():
    n = 10**100
    # (0,1/n): from 1/1 exactly n-1 left steps reach the excluded 1/n.
    k = n - 1
    left, right = F(0), F(1, 1 + k)
    assert right == F(1, n)
    answer = F(1, n + 1)
    assert left < answer < right and answer.denominator == left.denominator + right.denominator
    print(f"(0,1/10^100): one run of {len(str(k))} digits, answer 1/(10^100+1)")
    checks = 0
    for b in range(1, 14):
        for d in range(1, 14):
            for a in range(-b, b):
                if (1 + a*d) % b:
                    continue
                c = (1 + a*d) // b
                low, high = F(a, b), F(c, d)
                if low.denominator != b or high.denominator != d:
                    continue
                mediant = F(a + c, b + d)
                assert low < mediant < high and mediant.denominator == b + d
                for q in range(1, b + d):
                    smallest_p = (low.numerator*q)//low.denominator + 1
                    assert F(smallest_p, q) >= high
                checks += 1
    print(f"{checks} signed adjacent brackets: no smaller denominator by enumeration")


if __name__ == '__main__':
    run()
