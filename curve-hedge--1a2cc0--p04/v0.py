"""Exact, zero-rate two-date asset baseline; independent of the final solver."""
import json
from fractions import Fraction
from math import exp, log2

left, liability, right = 1, 4, 9
q_right = Fraction(liability-left, right-left)
q_left = 1-q_right
first = q_left*left+q_right*right-liability
second = q_left*left**2+q_right*right**2-liability**2


def surplus(h):
    return float(q_left)*exp(-h*left)+float(q_right)*exp(-h*right)-exp(-h*liability)


if __name__ == "__main__":
    h = 0.001
    ratio = log2(abs(surplus(h)/surplus(h/2)))
    assert first == 0 and second == 15 and 1.98 < ratio < 2.02
    print(json.dumps(dict(asset_terms=[left,right], liability=liability,
                          pv_weights=[str(q_left),str(q_right)], first=str(first),
                          second=str(second), shock_bp=10, surplus=surplus(h),
                          halving_order=ratio), indent=2))
