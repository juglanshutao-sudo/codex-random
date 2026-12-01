"""Probe two assumptions made by a naive nearest-FP8 converter."""
from fractions import Fraction

mid = Fraction(9, 8)
s = "1.125000000000000000000000000000000001"
print("E5M2 magnitude candidates beside 1:", Fraction(1), Fraction(5, 4))
print("exact offset above midpoint:", Fraction(s) - mid)
print("binary64 offset above midpoint:", Fraction(float(s)) - mid)
print("negative zero collapses in rational arithmetic:", Fraction("-0") == Fraction("0"))
print("top finite, virtual successor, midpoint:", 57344, 65536, (57344+65536)//2)
