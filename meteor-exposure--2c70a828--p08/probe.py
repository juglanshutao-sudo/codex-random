"""V0 probe; closed-form zero limit and exposure conservation."""
import math
from scipy.special import gammainccinv


def exposure(hours, lm, r, altitude, blocked):
    return hours * r ** (lm - 6.5) * math.sin(math.radians(altitude)) * (1 - blocked)


ideal = exposure(1, 6.5, 2, 90, 0)
handbook = exposure(0.5, 6, 2, 30, 0)
post = exposure(2.23, 6.30, 2.05, 50, 0)
print('ideal 20 meteors, one hour:', 20 / ideal)
print('plus an empty hour:', 20 / (ideal + ideal))
print('section 7.3.6 example, classical rate:', 5 / handbook)
print('table 7.14 post A, classical rate:', 302 / post)
print('95% central zero-count upper at E=1:', gammainccinv(1, .025))
assert math.isclose(handbook, 2 * exposure(.25, 6, 2, 30, 0))
assert math.isclose(gammainccinv(1, .025), -math.log(.025))
assert abs(302 / post - 204) < 1
